"""The workbook as its reader, openpyxl, sees it: each part is measured before the reader parses it.

openpyxl turns each XML element of the parts it reads into Python objects of several hundred bytes, so a
file of a few kilobytes can describe millions of elements and exhaust memory; the limits on the file and
on the archive do not see this. So each part is measured with the standard library's expat parser, which
keeps only counters, when the reader asks for it:

- a part the reader reads whole, such as the styles or a list of relationships, is limited to
  max_part_bytes, and its elements count towards max_workbook_elements for the whole workbook;
- the shared strings, which the reader keeps as a list, are limited to max_part_bytes and to as many
  strings as max_cells;
- a worksheet, which the reader reads as a stream, is scanned first (see workbook_sheet), whatever its
  size; its elements outside the rows count towards max_workbook_elements.

The checks sit where the reader opens parts, so they cover every part it reads, found by whatever path.
"""
import contextlib
import io
import zipfile
from xml.parsers import expat

from .input_file import FileProblem
from .untrusted_text import display
from .workbook_sheet import MAIN, scan_worksheet

WHOLE, STRINGS, STREAM = 'whole', 'strings', 'stream'
STRING_TAG = f'{MAIN} si'
CHUNK = 64 * 1024


class CheckedArchive(zipfile.ZipFile):
    def __init__(self, data, limits):
        super().__init__(io.BytesIO(data))
        self.limits = limits
        self.elements = 0  # towards max_workbook_elements
        self.role = STREAM  # how the reader is going to use the part it opens
        self.scans = {}  # the facts of each worksheet, by part name

    @contextlib.contextmanager
    def reading(self, role):
        saved, self.role = self.role, role
        try:
            yield
        finally:
            self.role = saved

    def read(self, name, pwd=None):
        with self.reading(WHOLE):
            return super().read(name, pwd)

    def open(self, name, mode='r', pwd=None, *, force_zip64=False):
        if mode == 'r':
            self.check(self.getinfo(name) if isinstance(name, str) else name)
        return super().open(name, mode, pwd, force_zip64=force_zip64)

    def check(self, part):
        if self.role == STREAM:
            self.worksheet_facts(part.filename)
            return
        if part.file_size > self.limits.max_part_bytes:
            raise FileProblem('workbook_exceeds_limits', reason='part_bytes', part=display(part.filename),
                              limit=self.limits.max_part_bytes)
        if self.role == STRINGS:
            count_elements(self.raw(part), part.filename, 'shared_strings', self.limits.max_cells, STRING_TAG)
        else:
            self.elements = count_elements(self.raw(part), part.filename, 'elements',
                                           self.limits.max_workbook_elements, start=self.elements)

    def worksheet_facts(self, name):
        if name not in self.scans:
            with self.raw(self.getinfo(name)) as stream:
                facts = scan_worksheet(stream)
            self.elements = add_elements(self.elements, facts.elements_outside_rows, name,
                                         self.limits.max_workbook_elements)
            self.scans[name] = facts
        return self.scans[name]

    def raw(self, part):
        """The part as a stream, without the checks of open."""
        return super().open(part)


def count_elements(stream, name, reason, limit, tag=None, start=0):
    """Count the elements of the part, or those of one tag, from start; stop as soon as they exceed limit.
    A part that is not XML has no elements that a reader could make objects of."""
    count = start

    def element(found, _attributes):
        nonlocal count
        if tag is None or found == tag:
            count = add_elements(count, 1, name, limit, reason)

    parser = expat.ParserCreate(namespace_separator=' ')
    parser.StartElementHandler = element
    parser.StartDoctypeDeclHandler = lambda *_: refuse_document_type(name)
    with stream:
        try:
            while chunk := stream.read(CHUNK):
                parser.Parse(chunk, False)
            parser.Parse(b'', True)
        except expat.ExpatError:
            pass
    return count


def add_elements(count, more, name, limit, reason='elements'):
    if count + more > limit:
        raise FileProblem('workbook_exceeds_limits', reason=reason, part=display(name), limit=limit)
    return count + more


def refuse_document_type(name):
    raise FileProblem('unsafe_workbook_xml', part=display(name))
