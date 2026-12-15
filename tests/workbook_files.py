"""Build .xlsx files from hand-written XML, without openpyxl.

The tests of the Excel reader compare its results with values set here, so that the library that reads
a workbook is never the source of the values it is checked against. Each function returns XML text; the
tests combine them into a file with workbook().
"""
import io
import zipfile
from xml.sax.saxutils import escape, quoteattr

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RELATIONSHIPS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PACKAGE_RELATIONSHIPS = 'http://schemas.openxmlformats.org/package/2006/relationships'
WORKBOOK_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'
MACRO_WORKBOOK_TYPE = 'application/vnd.ms-excel.sheet.macroEnabled.main+xml'
WORKSHEET_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'
STYLES_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml'
STRINGS_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml'
OFFICE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

# Styles by position in cellXfs, with the number format each one applies.
GENERAL, DATE, PERCENT, ZIP_CODE, DATE_TIME, TIME, DURATION, TEXT_FORMAT, TWO_DECIMALS = range(9)
STYLES = f'''<styleSheet xmlns="{MAIN}">
<numFmts count="3"><numFmt numFmtId="164" formatCode="00000"/><numFmt numFmtId="165" formatCode="yyyy-mm-dd hh:mm"/>
<numFmt numFmtId="166" formatCode="[h]:mm"/></numFmts>
<fonts count="1"><font/></fonts><fills count="1"><fill><patternFill patternType="none"/></fill></fills><borders count="1"><border/></borders>
<cellStyleXfs count="1"><xf numFmtId="0"/></cellStyleXfs>
<cellXfs count="9"><xf numFmtId="0"/><xf numFmtId="14" applyNumberFormat="1"/><xf numFmtId="9" applyNumberFormat="1"/>
<xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="165" applyNumberFormat="1"/>
<xf numFmtId="21" applyNumberFormat="1"/><xf numFmtId="166" applyNumberFormat="1"/>
<xf numFmtId="49" applyNumberFormat="1"/><xf numFmtId="2" applyNumberFormat="1"/></cellXfs>
</styleSheet>'''


def text(reference, value, style=None):
    """A cell with inline text; spaces before and after the text are kept."""
    return f'<c r="{reference}"{style_attribute(style)} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'


def shared(reference, index, style=None):
    return f'<c r="{reference}"{style_attribute(style)} t="s"><v>{index}</v></c>'


def number(reference, value, style=None):
    """value is written as given, so '1.10' and '1e-5' stay as they are in the file."""
    return f'<c r="{reference}"{style_attribute(style)}><v>{value}</v></c>'


def boolean(reference, value):
    return f'<c r="{reference}" t="b"><v>{int(value)}</v></c>'


def error(reference, value):
    return f'<c r="{reference}" t="e"><v>{escape(value)}</v></c>'


def formula(reference, expression, saved_result=None, kind=None, style=None):
    """A formula with the result the spreadsheet saved, or none."""
    type_attribute = f' t="{kind}"' if kind else ''
    result = '' if saved_result is None else f'<v>{saved_result}</v>'
    return f'<c r="{reference}"{style_attribute(style)}{type_attribute}><f>{escape(expression)}</f>{result}</c>'


def empty(reference, style=GENERAL):
    """A cell that has a style but no value, as spreadsheets write for formatted empty cells."""
    return f'<c r="{reference}" s="{style}"/>'


def style_attribute(style):
    return '' if style is None else f' s="{style}"'


def row(number_, *cells, hidden=False):
    hidden_attribute = ' hidden="1"' if hidden else ''
    return f'<row r="{number_}"{hidden_attribute}>{"".join(cells)}</row>'


def sheet(*rows, columns='', after=''):
    """columns: <cols> content; after: elements that follow sheetData, such as <mergeCells>."""
    cols = f'<cols>{columns}</cols>' if columns else ''
    return f'<worksheet xmlns="{MAIN}">{cols}<sheetData>{"".join(rows)}</sheetData>{after}</worksheet>'


def merged(*ranges):
    return f'<mergeCells count="{len(ranges)}">' + ''.join(f'<mergeCell ref="{r}"/>' for r in ranges) + '</mergeCells>'


def shared_strings(*values):
    items = ''.join(f'<si><t xml:space="preserve">{escape(value)}</t></si>' for value in values)
    return f'<sst xmlns="{MAIN}" count="{len(values)}" uniqueCount="{len(values)}">{items}</sst>'


def workbook(*sheets, strings=None, date_1904=False, macro=False, extra=(), states=None, prolog=''):
    """sheets: (name, worksheet XML) pairs. extra: further (part name, bytes or text) pairs.
    prolog: text placed before the root element of every XML part, such as a DOCTYPE."""
    states = states or {}
    names = [name for name, _ in sheets]
    entries = ''.join(f'<sheet name={quoteattr(name)} sheetId="{i}" r:id="rId{i}"'
                      f'{" state=" + quoteattr(states[name]) if name in states else ""}/>'
                      for i, name in enumerate(names, 1))
    properties = '<workbookPr date1904="1"/>' if date_1904 else ''
    parts = {
        '[Content_Types].xml': content_types(len(names), strings is not None, macro),
        '_rels/.rels': f'<Relationships xmlns="{PACKAGE_RELATIONSHIPS}"><Relationship Id="rId1" '
                       f'Type="{OFFICE}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': f'<workbook xmlns="{MAIN}" xmlns:r="{RELATIONSHIPS}">{properties}<sheets>{entries}'
                           f'</sheets></workbook>',
        'xl/_rels/workbook.xml.rels': workbook_relationships(len(names), strings is not None),
        'xl/styles.xml': STYLES,
    }
    for i, (_, xml) in enumerate(sheets, 1):
        parts[f'xl/worksheets/sheet{i}.xml'] = xml
    if strings is not None:
        parts['xl/sharedStrings.xml'] = strings
    parts.update(extra)
    return package({name: (prolog + content if prolog and isinstance(content, str) else content)
                    for name, content in parts.items()})


def content_types(sheet_count, has_strings, macro):
    overrides = [('/xl/workbook.xml', MACRO_WORKBOOK_TYPE if macro else WORKBOOK_TYPE),
                 ('/xl/styles.xml', STYLES_TYPE)]
    overrides += [(f'/xl/worksheets/sheet{i}.xml', WORKSHEET_TYPE) for i in range(1, sheet_count + 1)]
    if has_strings:
        overrides.append(('/xl/sharedStrings.xml', STRINGS_TYPE))
    return ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + ''.join(f'<Override PartName="{name}" ContentType="{kind}"/>' for name, kind in overrides) + '</Types>')


def workbook_relationships(sheet_count, has_strings):
    links = [f'<Relationship Id="rId{i}" Type="{OFFICE}/worksheet" Target="worksheets/sheet{i}.xml"/>'
             for i in range(1, sheet_count + 1)]
    links.append(f'<Relationship Id="rIdStyles" Type="{OFFICE}/styles" Target="styles.xml"/>')
    if has_strings:
        links.append(f'<Relationship Id="rIdStrings" Type="{OFFICE}/sharedStrings" Target="sharedStrings.xml"/>')
    return f'<Relationships xmlns="{PACKAGE_RELATIONSHIPS}">{"".join(links)}</Relationships>'


def package(parts, compression=zipfile.ZIP_DEFLATED):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression) as archive:
        for name, content in parts.items():
            archive.writestr(name, content.encode('utf-8') if isinstance(content, str) else content)
    return buffer.getvalue()


def table(*records, start=1, style_of=None):
    """A worksheet of inline text and numbers: str values become text cells, int and float values numbers,
    None an absent cell. Row numbers start at start."""
    style_of = style_of or {}
    rows = []
    for offset, values in enumerate(records):
        number_ = start + offset
        cells = []
        for position, value in enumerate(values):
            reference = column_letters(position + 1) + str(number_)
            style = style_of.get(reference)
            if value is None:
                continue
            cells.append(text(reference, value, style) if isinstance(value, str) else number(reference, value, style))
        rows.append(row(number_, *cells))
    return sheet(*rows)


def column_letters(position):
    letters = ''
    while position:
        position, remainder = divmod(position - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters
