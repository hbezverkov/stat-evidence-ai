"""Look inside a ZIP-based file, such as an Excel workbook, without opening any of its parts.

Only the archive's list of parts is read. Nothing is decompressed, so a file built to expand to a
huge size cannot exhaust memory here. Macros, links and embedded objects are reported, never run.
"""
import io
import re
import zipfile

from .input_file import FileProblem

WORKSHEET = re.compile(r'xl/worksheets/sheet\d+\.xml')
RATIO_CHECKED_FROM_BYTES = 1024 * 1024  # small parts may compress well without being a risk


def inspect_archive(data, max_entries, max_bytes, max_ratio):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            parts = archive.infolist()
    except (zipfile.BadZipFile, ValueError, OSError, EOFError):
        raise FileProblem('damaged_archive') from None
    check_size(parts, max_entries, max_bytes, max_ratio)
    names = {part.filename for part in parts}
    return dict(format=archive_format(names), entries=len(parts),
                uncompressed_bytes=sum(part.file_size for part in parts),
                worksheets=sum(bool(WORKSHEET.fullmatch(name)) for name in names),
                macros='xl/vbaProject.bin' in names or any(name.startswith('xl/macrosheets/') for name in names),
                external_links=any(name.startswith('xl/externalLinks/') for name in names),
                data_connections='xl/connections.xml' in names,
                embedded_objects=any(name.startswith('xl/embeddings/') for name in names))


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
    if 'xl/workbook.xml' in names or 'xl/workbook.bin' in names:
        return 'excel_workbook'
    if 'mimetype' in names and 'content.xml' in names:
        return 'opendocument'
    return 'zip_archive'
