"""The application interface of the engine: a request in, a response out, both plain JSON data.

A command line, a website, an API service or an AI assistant can call handle() in the same way; it needs
no AI service and opens no network connection. The response keeps three things apart: whether the request
could be processed (ok), the result of the operation, and an error that says what to change in the
request. A result is not a verdict on the data: a data quality report says itself, in its status and
not_established fields, what it does and does not show.

A file is passed by its content. A path on this machine is accepted only when the caller allows it, as a
command line may; a service that takes requests from others must not, or a request could read its files.
The limits are the caller's, never the request's, so that a request cannot raise them.

Interface 1.1.0 adds two operations to 1.0.0: exploratory_analysis of a file, and probability_distribution,
which takes no file. A request of 1.0.0 gives the same result; only interface_version changes.

Interface 1.2.0 adds statistical_inference, which takes a file for analyses of its columns and none for analyses
of summaries and counts, and the reporting modes (disclosure options) of exploratory_analysis and
statistical_inference. Every request of 1.1.0 is valid in 1.2.0. An exploratory_analysis now returns contract
1.1.0 of its report, in the privacy_preserving mode unless the request chooses another: to receive every value
that 1.1.0 returned, ask for the detailed_local mode and authorize the label columns.
"""
import base64
import binascii

from .data_quality import LIMITS, profile_bytes, profile_file
from .distributions import NotComputable, distribution_report
from .exploration import explore_bytes, explore_file
from .inference import infer_bytes, infer_file, infer_without_file

INTERFACE_VERSION = '1.2.0'
OPERATIONS = ('data_quality_profile', 'exploratory_analysis', 'probability_distribution', 'statistical_inference')
FILE_OPERATIONS = ('data_quality_profile', 'exploratory_analysis')
OPTIONAL_FILE_OPERATIONS = ('statistical_inference',)  # a file only for analyses of its columns
OPTIONS = {'encoding': str, 'delimiter': str, 'number_format': str, 'date_order': str, 'key': list, 'sheet': str,
           'header_row': int, 'roles': dict}  # the options of data_quality_profile, as in interface 1.0.0
DISCLOSURE_OPTIONS = {'disclosure_mode': str, 'authorized_label_columns': list, 'disclosure_threshold': int}
EXPLORATION_OPTIONS = dict(OPTIONS, missing_codes=dict, missing_codes_all_columns=list, group_by=str,
                           percentiles=list, percentile_method=str, rare_count=int, max_categories=int,
                           max_groups=int, **DISCLOSURE_OPTIONS)
DISTRIBUTION_OPTIONS = {'distribution': str, 'parameters': dict, 'function': str, 'value': (int, float)}
INFERENCE_OPTIONS = dict(OPTIONS, missing_codes=dict, missing_codes_all_columns=list, analyses=list,
                         significance_level=(int, float), adjustment=str, **DISCLOSURE_OPTIONS)
OPERATION_OPTIONS = {'data_quality_profile': OPTIONS, 'exploratory_analysis': EXPLORATION_OPTIONS,
                     'probability_distribution': DISTRIBUTION_OPTIONS, 'statistical_inference': INFERENCE_OPTIONS}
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
    'not_computable': 'The result cannot be given reliably: {problem}',
}
LONGEST_MESSAGE = 300


class RequestError(Exception):
    def __init__(self, code, field=None, **details):
        super().__init__(code)
        self.code, self.field, self.details = code, field, details


def handle(request, allow_paths=False, limits=LIMITS):
    """request: {'operation': ..., 'input': {...}, 'options': {...}}. For an operation on a file, input is
    {'content_base64': ..., 'file_name': ...} or, if allow_paths, {'path': ...}; probability_distribution
    takes no input, and statistical_inference takes one only for analyses of its columns. Never raises for a
    bad request or a bad file: the response says what went wrong."""
    operation = request.get('operation') if isinstance(request, dict) else None
    try:
        source, options = check_request(request, allow_paths, limits)
        result = run(operation, source, options, limits)
    except RequestError as error:
        return failure(operation, error.code, error.field, **error.details)
    except NotComputable as error:
        return failure(operation, 'not_computable', 'options', problem=str(error))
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


def run(operation, source, options, limits):
    if operation == 'probability_distribution':
        return distribution_report(options.get('distribution'), options.get('function'), options.get('parameters'),
                                   options.get('value'))
    if operation == 'statistical_inference' and source is None:
        return infer_without_file(**options)
    by_path, by_content = {'data_quality_profile': (profile_file, profile_bytes),
                           'exploratory_analysis': (explore_file, explore_bytes),
                           'statistical_inference': (infer_file, infer_bytes)}[operation]
    if isinstance(source, str):
        return by_path(source, limits=limits, **options)
    return by_content(source[0], source[1], limits=limits, **options)


def check_request(request, allow_paths, limits):
    """The file (a path, or content and its name; None for an operation without a file) and the options,
    or a RequestError."""
    if not isinstance(request, dict):
        raise RequestError('invalid_request', problem='the request must be an object')
    unknown = sorted(set(request) - {'operation', 'input', 'options'})
    if unknown:
        raise RequestError('invalid_request', unknown[0], problem='unknown field')
    operation = request.get('operation')
    if operation not in OPERATIONS:
        raise RequestError('unknown_operation', 'operation')
    if operation in OPTIONAL_FILE_OPERATIONS and 'input' not in request:
        return None, check_options(request.get('options', {}), OPERATION_OPTIONS[operation])
    if operation not in FILE_OPERATIONS and operation not in OPTIONAL_FILE_OPERATIONS:
        if 'input' in request:
            raise RequestError('invalid_request', 'input', problem=f'{operation} takes no input file')
        return None, check_options(request.get('options', {}), OPERATION_OPTIONS[operation])
    return (check_input(request.get('input'), allow_paths, limits),
            check_options(request.get('options', {}), OPERATION_OPTIONS[operation]))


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


def check_options(options, allowed=OPTIONS):
    if not isinstance(options, dict):
        raise RequestError('invalid_request', 'options', problem='options must be an object')
    for name, value in options.items():
        if name not in allowed:
            raise RequestError('invalid_request', f'options.{name}', problem='unknown option')
        if value is not None and not isinstance(value, allowed[name]):
            expected = allowed[name]
            names = ' or '.join(kind.__name__ for kind in expected) if isinstance(expected, tuple) else \
                expected.__name__
            raise RequestError('invalid_request', f'options.{name}', problem=f'{name} must be of type {names}')
    return {name: value for name, value in options.items() if value is not None}


def failure(operation, code, field=None, **details):
    message = MESSAGES[code].format(**details)[:LONGEST_MESSAGE]
    return dict(interface_version=INTERFACE_VERSION, operation=operation if operation in OPERATIONS else None,
                ok=False, result=None, error=dict(code=code, message=message, field=field))
