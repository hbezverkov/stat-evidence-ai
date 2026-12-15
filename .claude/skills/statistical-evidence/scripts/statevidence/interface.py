"""The application interface of the engine: a request in, a response out, both plain JSON data.

A command line, a website, an API service or an AI assistant can call handle() in the same way; it needs
no AI service and opens no network connection. The response keeps three things apart: whether the request
could be processed (ok), the result of the operation, and an error that says what to change in the
request. A result is not a verdict on the data: a data quality report says itself, in its status and
not_established fields, what it does and does not show.

A file is passed by its content. A path on this machine is accepted only when the caller allows it, as a
command line may; a service that takes requests from others must not, or a request could read its files.
The limits are the caller's, never the request's, so that a request cannot raise them.
"""
import base64
import binascii

from .data_quality import LIMITS, profile_bytes, profile_file

INTERFACE_VERSION = '1.0.0'
OPERATIONS = ('data_quality_profile',)
OPTIONS = {'encoding': str, 'delimiter': str, 'number_format': str, 'date_order': str, 'key': list, 'sheet': str,
           'header_row': int, 'roles': dict}
MESSAGES = {
    'invalid_request': 'The request does not have the expected form: {problem}.',
    'unknown_operation': 'Unknown operation; use one of: ' + ', '.join(OPERATIONS) + '.',
    'invalid_option': '{problem}',
    'paths_not_allowed': 'This service does not read files by path; pass the content as content_base64.',
    'input_too_large': 'The content is larger than the limit of {limit_bytes} bytes.',
    'file_not_found': 'The file was not found.',
    'file_not_readable': 'The file could not be opened.',
    'insufficient_memory': 'There was not enough memory to process the file. Try a smaller file.',
    'internal_error': 'The engine failed unexpectedly. The request was not processed.',
}
LONGEST_MESSAGE = 300


class RequestError(Exception):
    def __init__(self, code, field=None, **details):
        super().__init__(code)
        self.code, self.field, self.details = code, field, details


def handle(request, allow_paths=False, limits=LIMITS):
    """request: {'operation': 'data_quality_profile', 'input': {...}, 'options': {...}}, where input is
    {'content_base64': ..., 'file_name': ...} or, if allow_paths, {'path': ...}. Never raises for a bad
    request or a bad file: the response says what went wrong."""
    operation = request.get('operation') if isinstance(request, dict) else None
    try:
        source, options = check_request(request, allow_paths, limits)
        result = profile_file(source, limits=limits, **options) if isinstance(source, str) else \
            profile_bytes(source[0], source[1], limits=limits, **options)
    except RequestError as error:
        return failure(operation, error.code, error.field, **error.details)
    except ValueError as error:
        return failure(operation, 'invalid_option', 'options', problem=str(error))
    except FileNotFoundError:
        return failure(operation, 'file_not_found', 'input.path')
    except OSError:
        return failure(operation, 'file_not_readable', 'input.path')
    except MemoryError:
        return failure(operation, 'insufficient_memory')
    except Exception:  # an engine fault; its text could contain data, so it is not returned
        return failure(operation, 'internal_error')
    return dict(interface_version=INTERFACE_VERSION, operation=operation, ok=True, result=result, error=None)


def check_request(request, allow_paths, limits):
    """The file (a path, or content and its name) and the options, or a RequestError."""
    if not isinstance(request, dict):
        raise RequestError('invalid_request', problem='the request must be an object')
    unknown = sorted(set(request) - {'operation', 'input', 'options'})
    if unknown:
        raise RequestError('invalid_request', unknown[0], problem='unknown field')
    if request.get('operation') not in OPERATIONS:
        raise RequestError('unknown_operation', 'operation')
    return check_input(request.get('input'), allow_paths, limits), check_options(request.get('options', {}))


def check_input(given, allow_paths, limits):
    if not isinstance(given, dict) or set(given) not in ({'path'}, {'content_base64', 'file_name'}):
        raise RequestError('invalid_request', 'input', problem='input must hold path, or content_base64 and '
                                                               'file_name')
    if 'path' in given:
        if not allow_paths:
            raise RequestError('paths_not_allowed', 'input.path')
        return text_field(given, 'path')
    content, file_name = text_field(given, 'content_base64'), text_field(given, 'file_name')
    if len(content) > 4 * -(-limits.max_bytes // 3):  # checked before decoding, which would need the memory
        raise RequestError('input_too_large', 'input.content_base64', limit_bytes=limits.max_bytes)
    try:
        return base64.b64decode(content, validate=True), file_name
    except (binascii.Error, ValueError):
        raise RequestError('invalid_request', 'input.content_base64', problem='content_base64 is not base64') from None


def text_field(given, name):
    if not isinstance(given[name], str) or not given[name]:
        raise RequestError('invalid_request', f'input.{name}', problem=f'{name} must be a non-empty string')
    return given[name]


def check_options(options):
    if not isinstance(options, dict):
        raise RequestError('invalid_request', 'options', problem='options must be an object')
    for name, value in options.items():
        if name not in OPTIONS:
            raise RequestError('invalid_request', f'options.{name}', problem='unknown option')
        if value is not None and not isinstance(value, OPTIONS[name]):
            raise RequestError('invalid_request', f'options.{name}',
                               problem=f'{name} must be of type {OPTIONS[name].__name__}')
    return {name: value for name, value in options.items() if value is not None}


def failure(operation, code, field=None, **details):
    message = MESSAGES[code].format(**details)[:LONGEST_MESSAGE]
    return dict(interface_version=INTERFACE_VERSION, operation=operation if operation in OPERATIONS else None,
                ok=False, result=None, error=dict(code=code, message=message, field=field))
