"""Check a ZIP-based file, such as an Excel workbook, before any part of it is read as a table.

First the archive's list of parts is read, with the sizes it declares; nothing is decompressed, so a
file built to expand to a huge size is refused before it can exhaust memory. Python's zipfile never
delivers more bytes than a part declares. Then each part is read up to its first XML element, to refuse
any document type declaration (DTD): entity expansion and external entities need one, and workbooks never
do. Macros, links, data connections and embedded objects are refused, never run or opened (D-90). They are
found here by their usual part names in any letter case, and by the form of their parts: embedded objects,
packages and the binary data of ActiveX controls are OLE compound files or ZIP archives, whatever they are
called. workbook_archive finds them by what declares them. What the reader of the workbook holds in memory is
limited part by part as it reads them (see workbook_archive).
"""
import io
import re
import zipfile
from xml.parsers import expat

from .input_file import FileProblem
from .untrusted_text import display

WORKSHEET = re.compile(r'xl/worksheets/sheet\d+\.xml')
RATIO_CHECKED_FROM_BYTES = 1024 * 1024  # small parts may compress well without being a risk
PROLOG_CHUNK = 4096
LONGEST_PROLOG = 1024 * 1024  # XML parts start their first element within a few hundred bytes
# The first bytes of an OLE compound file (MS-CFB 2.2) and of a ZIP archive, from a local file header or, when it
# is empty, the end of its central directory (APPNOTE 4.3.7 and 4.3.16).
CONTAINERS = (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', b'PK\x03\x04', b'PK\x05\x06')
SIGNATURE_BYTES = max(map(len, CONTAINERS))


def open_archive(data):
    try:
        return zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, ValueError, OSError, EOFError):
        raise FileProblem('damaged_archive', reason='not_a_zip_archive') from None


def inspect_archive(data, max_entries, max_bytes, max_ratio):
    with open_archive(data) as archive:
        parts = archive.infolist()
    check_size(parts, max_entries, max_bytes, max_ratio)
    names = [part.filename for part in parts]
    usual = [name.lower() for name in names]  # part names of a package do not depend on letter case
    if len(set(names)) != len(names):
        raise FileProblem('damaged_archive', reason='repeated_part_name')
    if any(part.flag_bits & 1 for part in parts):
        raise FileProblem('damaged_archive', reason='encrypted_part')
    return dict(format=archive_format(set(names)), entries=len(parts),
                uncompressed_bytes=sum(part.file_size for part in parts),
                worksheets=sum(bool(WORKSHEET.fullmatch(name)) for name in names),
                macros='xl/vbaproject.bin' in usual or any(name.startswith('xl/macrosheets/') for name in usual),
                external_links=any(name.startswith('xl/externallinks/') for name in usual),
                data_connections='xl/connections.xml' in usual or any(name.startswith('xl/querytables/')
                                                                     for name in usual),
                embedded_objects=any(name.startswith(('xl/embeddings/', 'xl/activex/')) for name in usual))


def check_size(parts, max_entries, max_bytes, max_ratio):
    """The sizes are those the archive declares; nothing is decompressed to check them."""
    if len(parts) > max_entries:
        raise FileProblem('archive_exceeds_limits', reason='entries', entries=len(parts), limit=max_entries)
    if sum(part.file_size for part in parts) > max_bytes:
        raise FileProblem('archive_exceeds_limits', reason='uncompressed_bytes', limit=max_bytes)
    if any(part.file_size > RATIO_CHECKED_FROM_BYTES and part.file_size > max_ratio * max(part.compress_size, 1)
           for part in parts):
        raise FileProblem('archive_exceeds_limits', reason='compression_ratio', limit=max_ratio)


def archive_format(names):
    if 'xl/workbook.xml' in names:
        return 'excel_workbook'
    if 'xl/workbook.bin' in names:
        return 'excel_binary_workbook'
    if 'mimetype' in names and 'content.xml' in names:
        return 'opendocument'
    return 'zip_archive'


def refuse_document_types(data):
    """Every part, whatever its name, since a workbook can say that a part of any name is XML."""
    with open_archive(data) as archive:
        for part in archive.infolist():
            if declares_document_type(archive, part):
                raise FileProblem('unsafe_workbook_xml', part=display(part.filename))


def holds_containers(data):
    """Whether a part, whatever its name and whatever declares it, is an OLE compound file or a ZIP archive."""
    with open_archive(data) as archive:
        return any(starts_as_container(archive, part) for part in archive.infolist())


def starts_as_container(archive, part):
    try:
        with archive.open(part) as stream:
            return stream.read(SIGNATURE_BYTES).startswith(CONTAINERS)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, ValueError):
        raise FileProblem('damaged_archive', reason='unreadable_part') from None


class Prolog(Exception):
    """Raised by the parser at the first element (False) or at a document type declaration (True)."""


def declares_document_type(archive, part):
    """Read the part until its first element. A part that is not XML has no DTD that a parser could use.
    The parse is always finished: expat 2.6 and later hold back a large token, such as a long comment,
    until more data comes, and a declaration after it would otherwise never be seen. A part with no
    element in its first MiB is refused, since a parser would hold that much text in memory."""
    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = lambda *_: stop(True)
    parser.StartElementHandler = lambda *_: stop(False)
    read = 0
    try:
        with archive.open(part) as stream:
            while chunk := stream.read(PROLOG_CHUNK):
                read += len(chunk)
                if read > LONGEST_PROLOG:
                    raise FileProblem('damaged_workbook', reason='no_element_in_first_mib')
                parser.Parse(chunk, False)
        parser.Parse(b'', True)
    except Prolog as end:
        return end.args[0]
    except expat.ExpatError:
        return False
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, ValueError):
        raise FileProblem('damaged_archive', reason='unreadable_part') from None
    return False


def stop(document_type):
    raise Prolog(document_type)
