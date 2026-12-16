"""Read a data file's bytes within a size limit, recognise its format and decode it without guessing.

The encoding comes from a byte order mark, from the user, or from the bytes being valid UTF-8.
Any other encoding is a decision for the user, because the same bytes mean different letters
in different encodings.
"""
import stat
from pathlib import Path

# Encodings a user may declare. Python can read more, but some of its codecs are not text encodings.
DECLARABLE_ENCODINGS = ('utf-8', 'utf-16-le', 'utf-16-be', 'cp1252', 'iso-8859-1', 'iso-8859-15', 'cp1250',
                        'shift_jis', 'gb18030')
# (mark, codec that removes it, declared encodings that agree with it). UTF-32 marks come first,
# because the UTF-32 little-endian mark begins with the UTF-16 one.
BYTE_ORDER_MARKS = ((b'\xff\xfe\x00\x00', 'utf-32', ()), (b'\x00\x00\xfe\xff', 'utf-32', ()),
                    (b'\xef\xbb\xbf', 'utf-8-sig', ('utf-8',)), (b'\xff\xfe', 'utf-16', ('utf-16-le',)),
                    (b'\xfe\xff', 'utf-16', ('utf-16-be',)))
# Only signatures with bytes that never start a text file, so that a CSV header is not mistaken for one.
SIGNATURES = ((b'PK\x03\x04', 'zip'), (b'PK\x05\x06', 'zip'), (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', 'ole2'),
              (b'%PDF-', 'pdf'), (b'\x1f\x8b', 'gzip'), (b'\x89PNG', 'png'), (b'\xff\xd8\xff', 'jpeg'),
              (b'SQLite format 3\x00', 'sqlite'), (b"7z\xbc\xaf'\x1c", '7z'))


class FileProblem(Exception):
    """The file cannot be read as a table, or not without a decision by the user. Details hold no file content."""

    def __init__(self, code, **details):
        super().__init__(code)
        self.code = code
        self.details = details


def read_file(path, max_bytes):
    """Return the file's bytes. The size is checked before anything is read. Only a regular file is read:
    a folder, a device or a pipe is not data, and reading a pipe could wait forever."""
    status = Path(path).stat()
    if not stat.S_ISREG(status.st_mode):
        raise OSError(f'Not a regular file: {Path(path).name}')
    check_size(status.st_size, max_bytes)
    with Path(path).open('rb') as handle:
        data = handle.read(max_bytes + 1)
    return checked(data, max_bytes)  # the file may have changed after the first check


def checked(data, max_bytes):
    check_size(len(data), max_bytes)
    return data


def check_size(size, max_bytes):
    if size > max_bytes:
        raise FileProblem('file_too_large', bytes=size, limit_bytes=max_bytes)
    if size == 0:
        raise FileProblem('empty_file', bytes=0)


def identify_format(data):
    return next((name for signature, name in SIGNATURES if data.startswith(signature)), 'text')


def decode_text(data, declared=None):
    """Return (text, how the encoding was found)."""
    if declared is not None and declared not in DECLARABLE_ENCODINGS:
        raise ValueError(f'Unknown encoding {declared!r}; use {", ".join(DECLARABLE_ENCODINGS)}')
    mark = next((entry for entry in BYTE_ORDER_MARKS if data.startswith(entry[0])), None)
    if mark is not None:
        _, codec, agreeing = mark
        if declared is not None and declared not in agreeing:
            raise FileProblem('encoding_conflicts_with_byte_order_mark', declared=declared, byte_order_mark=codec)
        return (check_text(decode(data, codec, 'not_in_byte_order_mark_encoding')),
                dict(value=codec, source='byte_order_mark'))
    if declared is not None:
        return check_text(decode(data, declared, 'not_in_declared_encoding')), dict(value=declared, source='declared')
    if b'\x00' in data:
        raise FileProblem('binary_content')
    try:
        return check_text(data.decode('utf-8')), dict(value='utf-8', source='valid_utf8')
    except UnicodeDecodeError as error:
        raise FileProblem('encoding_unknown', first_invalid_byte=error.start) from None


def decode(data, codec, problem):
    try:
        return data.decode(codec)
    except UnicodeDecodeError as error:
        raise FileProblem(problem, encoding=codec, first_invalid_byte=error.start) from None


def check_text(text):
    if '\x00' in text:
        raise FileProblem('nul_character')
    return text
