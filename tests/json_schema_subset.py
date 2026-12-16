"""A validator for the part of JSON Schema (draft 2020-12) that the engine's contracts use, in the standard library.

It refuses any keyword it does not implement, so a schema cannot rely on a rule that is silently skipped.
$ref may point into the same schema (#/$defs/name) or name a schema file in the same folder.
"""
import json
import re

ANNOTATIONS = {'$schema', '$id', 'title', 'description', '$comment', '$defs'}
TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool, 'null': type(None)}


class SchemaError(Exception):
    """The schema uses a keyword this validator does not implement."""


def load(folder, name):
    return json.loads((folder / name).read_text(encoding='utf-8'))


def errors(instance, schema, folder, root=None, path='$'):
    """Every place where instance does not match schema, as 'path: problem'."""
    root = root or schema
    unknown = set(schema) - ANNOTATIONS - set(CHECKS)
    if unknown:
        raise SchemaError(f'{path}: unsupported keywords {sorted(unknown)}')
    found = []
    for keyword, expected in schema.items():
        if keyword in CHECKS:
            found += CHECKS[keyword](instance, expected, schema, folder, root, path)
    return found


def is_type(instance, name):
    if name == 'integer':
        return isinstance(instance, int) and not isinstance(instance, bool)
    if name == 'number':
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    return isinstance(instance, TYPES[name])


def check_type(instance, expected, *_, path):
    names = expected if isinstance(expected, list) else [expected]
    return [] if any(is_type(instance, name) for name in names) else [f'{path}: not of type {expected}']


def check_properties(instance, expected, schema, folder, root, path):
    if not isinstance(instance, dict):
        return []
    found = []
    for name, value in instance.items():
        if name in expected:
            found += errors(value, expected[name], folder, root, f'{path}.{name}')
    return found


def check_additional(instance, expected, schema, folder, root, path):
    if not isinstance(instance, dict):
        return []
    extra = [name for name in instance if name not in schema.get('properties', {})]
    if expected is False:
        return [f'{path}: unexpected field {name}' for name in extra]
    if expected is True:
        return []
    return [problem for name in extra for problem in errors(instance[name], expected, folder, root, f'{path}.{name}')]


def check_required(instance, expected, *_, path):
    if not isinstance(instance, dict):
        return []
    return [f'{path}: missing field {name}' for name in expected if name not in instance]


def check_items(instance, expected, schema, folder, root, path):
    if not isinstance(instance, list):
        return []
    return [problem for index, item in enumerate(instance)
            for problem in errors(item, expected, folder, root, f'{path}[{index}]')]


def same(a, b):
    """JSON equality: True is not 1."""
    return type(a) is type(b) and a == b if isinstance(a, bool) or isinstance(b, bool) else a == b


def check_enum(instance, expected, *_, path):
    return [] if any(same(instance, value) for value in expected) else [f'{path}: {instance!r} not in enum']


def check_const(instance, expected, *_, path):
    return [] if same(instance, expected) else [f'{path}: {instance!r} is not {expected!r}']


def check_minimum(instance, expected, *_, path):
    return [f'{path}: below {expected}'] if is_type(instance, 'number') and instance < expected else []


def check_min_length(instance, expected, *_, path):
    return [f'{path}: shorter than {expected}'] if isinstance(instance, str) and len(instance) < expected else []


def check_pattern(instance, expected, *_, path):
    return [f'{path}: does not match {expected}'] if isinstance(instance, str) and not re.search(expected, instance) \
        else []


def check_ref(instance, expected, schema, folder, root, path):
    document, _, pointer = expected.partition('#')
    target = load(folder, document) if document else root
    new_root = target
    for part in filter(None, pointer.split('/')):
        target = target[part]
    return errors(instance, target, folder, new_root, path)


def check_any_of(instance, expected, schema, folder, root, path):
    results = [errors(instance, option, folder, root, path) for option in expected]
    return [] if any(not result for result in results) else [f'{path}: matches no option'] + min(results, key=len)


def check_one_of(instance, expected, schema, folder, root, path):
    results = [errors(instance, option, folder, root, path) for option in expected]
    matched = sum(not result for result in results)
    if matched == 1:
        return []
    return [f'{path}: matches {matched} options'] + (min(results, key=len) if not matched else [])


def keyword(check):
    """Adapt checks that use only the instance and the expected value."""
    return lambda instance, expected, schema, folder, root, path: check(instance, expected, path=path)


CHECKS = {'type': keyword(check_type), 'properties': check_properties, 'additionalProperties': check_additional,
          'required': keyword(check_required), 'items': check_items, 'enum': keyword(check_enum),
          'const': keyword(check_const), 'minimum': keyword(check_minimum), 'minLength': keyword(check_min_length),
          'pattern': keyword(check_pattern), '$ref': check_ref, 'anyOf': check_any_of, 'oneOf': check_one_of}
