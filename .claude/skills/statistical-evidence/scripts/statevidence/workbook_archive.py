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

The same parse refuses macros, links to other files, data connections and embedded objects by what declares
them: the workbook's list of external references, a relationship or a content type. workbook_check refuses them
by their usual part names before any part is read, but a workbook can give its parts other names. So before the
reader starts, declared_parts reads every list of declarations, the content types and each list of
relationships, whatever the reader would read, and finds each of these kinds of part by what it is (K-40). Every
kind is refused (D-90).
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
PACKAGE = 'http://schemas.openxmlformats.org/package/2006'
DECLARATIONS = {f'{PACKAGE}/relationships Relationship': 'Type',  # elements that say what a part is, and where
                f'{PACKAGE}/content-types Override': 'ContentType', f'{PACKAGE}/content-types Default': 'ContentType'}
LINK_TAG = f'{MAIN} externalReference'
OVERRIDE, DEFAULT = f'{PACKAGE}/content-types Override', f'{PACKAGE}/content-types Default'
CONTENT_TYPES = '[content_types].xml'
RELATIONSHIPS_TYPE = 'application/vnd.openxmlformats-package.relationships+xml'
KINDS = ('macros', 'external_links', 'data_connections', 'embedded_objects')
# The refusal of each kind; when several are found, the first in this order is named (D-90).
REFUSALS = dict(zip(KINDS, ('macro_enabled_workbook', 'workbook_with_external_links', 'workbook_with_data_connections',
                            'workbook_with_embedded_objects')))
# Kinds of part, in lower case: content types are compared without regard to case, and so is everything here.
# A relationship type is matched by its last segment, so that the Transitional, Strict and Microsoft prefixes
# all count. Checked against Microsoft's Open XML SDK (data/parts, commit 431ab05) and LibreOffice (oox).
RELATIONSHIP_KINDS = {'externallink': 'external_links', 'externallinkpath': 'external_links',
                      'xlpathmissing': 'external_links', 'xlstartup': 'external_links',
                      'vbaproject': 'macros', 'xlmacrosheet': 'macros', 'xlintlmacrosheet': 'macros',
                      'connections': 'data_connections', 'querytable': 'data_connections',
                      'oleobject': 'embedded_objects', 'package': 'embedded_objects', 'control': 'embedded_objects',
                      'activexcontrolbinary': 'embedded_objects'}
# Embedded objects, packages and controls have no fixed content type; their relationships declare them.
CONTENT_TYPE_KINDS = {
    'application/vnd.openxmlformats-officedocument.spreadsheetml.externallink+xml': 'external_links',
    'application/vnd.ms-office.vbaproject': 'macros', 'application/vnd.ms-excel.macrosheet+xml': 'macros',
    'application/vnd.ms-excel.intlmacrosheet+xml': 'macros',
    'application/vnd.ms-excel.sheet.macroenabled.main+xml': 'macros',
    'application/vnd.ms-excel.template.macroenabled.main+xml': 'macros',
    'application/vnd.ms-excel.addin.macroenabled.main+xml': 'macros',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.connections+xml': 'data_connections',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.querytable+xml': 'data_connections',
    'application/vnd.ms-office.activex+xml': 'embedded_objects'}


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

    def element(found, attributes):
        nonlocal count
        refuse_declared(found, attributes)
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


def refuse_declared(tag, attributes):
    """Refuse an element that declares a macro, a link to another file, a data connection or an embedded object."""
    kind = declared_kind(tag, attributes)
    if kind:
        raise FileProblem(REFUSALS[kind])


def declared_kind(tag, attributes):
    """The kind of part that an element declares, one of KINDS, or None."""
    if tag == LINK_TAG:
        return 'external_links'
    attribute = DECLARATIONS.get(tag)
    declared = attribute and attributes.get(attribute, '').strip().lower()
    if not declared:
        return None
    if attribute == 'Type':
        return RELATIONSHIP_KINDS.get(declared.rstrip('/').rpartition('/')[2])
    return CONTENT_TYPE_KINDS.get(declared)


def declared_parts(data, limits):
    """{kind: whether the workbook declares a part of that kind} for each of KINDS, whatever the part names.
    Read: the content types, and every list of relationships, which is a part whose name ends in .rels, as the
    Open Packaging Conventions name them, or a part the content types call one. Part names are compared without
    regard to letter case, as in a package. Each list is limited like a part read whole and must be well formed:
    a list that cannot be read could hide a declaration."""
    found = dict.fromkeys(KINDS, False)
    names, extensions = set(), set()  # of parts the content types call lists of relationships

    def note_relationship_lists(tag, attributes):
        if attributes.get('ContentType', '').strip().lower() == RELATIONSHIPS_TYPE:
            if tag == OVERRIDE:
                names.add(attributes.get('PartName', '').lower().lstrip('/'))
            elif tag == DEFAULT:
                extensions.add(attributes.get('Extension', '').lower())

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        parts = archive.infolist()
        elements = 0
        for part in parts:
            if part.filename.lower() == CONTENT_TYPES:
                elements = read_declarations(archive, part, limits, elements, found, note_relationship_lists)
        for part in parts:
            name = part.filename.lower()
            if name.endswith('.rels') or name in names or name.rpartition('.')[2] in extensions - {''}:
                elements = read_declarations(archive, part, limits, elements, found)
    return found


def read_declarations(archive, part, limits, elements, found, note=None):
    """Mark in found the kinds of part that the list declares; return the count of elements read so far."""
    if part.file_size > limits.max_part_bytes:
        raise FileProblem('workbook_exceeds_limits', reason='part_bytes', part=display(part.filename),
                          limit=limits.max_part_bytes)

    def element(tag, attributes):
        nonlocal elements
        elements = add_elements(elements, 1, part.filename, limits.max_workbook_elements)
        kind = declared_kind(tag, attributes)
        if kind:
            found[kind] = True
        if note:
            note(tag, attributes)

    parser = expat.ParserCreate(namespace_separator=' ')
    parser.StartElementHandler = element
    parser.StartDoctypeDeclHandler = lambda *_: refuse_document_type(part.filename)
    try:
        with archive.open(part) as stream:
            while chunk := stream.read(CHUNK):
                parser.Parse(chunk, False)
        parser.Parse(b'', True)
    except expat.ExpatError:
        raise FileProblem('damaged_workbook', reason='declarations_not_well_formed',
                          part=display(part.filename)) from None
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, ValueError):
        raise FileProblem('damaged_archive', reason='unreadable_part') from None
    return elements


def add_elements(count, more, name, limit, reason='elements'):
    if count + more > limit:
        raise FileProblem('workbook_exceeds_limits', reason=reason, part=display(name), limit=limit)
    return count + more


def refuse_document_type(name):
    raise FileProblem('unsafe_workbook_xml', part=display(name))
