"""Roles that the user declares for the columns an analysis uses. A role is never guessed from the data.

identifier: names a unit, such as a customer; compared as text and never calculated with.
measurement: a quantity, such as an amount; its values must be numbers or percentages.
category: a label that puts records into groups, such as a channel.
outcome: what an analysis compares or explains, such as a response.
time: when something happened; its values must be dates, dates with times, or times.
"""
from .cell_values import PROBLEM_KINDS
from .duplicate_records import key_position

ROLES = ('identifier', 'measurement', 'category', 'outcome', 'time')
FITTING_KINDS = {'measurement': ('number', 'percent'), 'time': ('date', 'datetime', 'time')}


def check_roles(roles):
    """roles: {column name: role}, as the user declared them."""
    for column, role in roles.items():
        if not isinstance(column, str) or not column.strip():
            raise ValueError('A role must name a column')
        if role not in ROLES:
            raise ValueError(f'Unknown role {role!r}; use {", ".join(ROLES)}')


def parse_roles(declarations):
    """['COLUMN=ROLE', ...] from the command line. A column name may contain '='; a role cannot."""
    roles = {}
    for declaration in declarations:
        column, separator, role = declaration.rpartition('=')
        if not separator:
            raise ValueError(f'Declare a role as COLUMN=ROLE, not {declaration!r}')
        if column in roles:
            raise ValueError(f'Column {column!r} has more than one role')
        roles[column] = role
    return roles


def assign_roles(roles, header, columns):
    """The role of each column position, and (column, count) for values that do not fit their role."""
    assigned = {}
    for column, role in roles.items():
        position = key_position(header, column, 'role')
        if position in assigned:
            raise ValueError(f'Column {column!r} has more than one role')
        assigned[position] = role
    misfits = [(columns[position].display_name, unfitting_values(columns[position], FITTING_KINDS[role]))
               for position, role in sorted(assigned.items()) if role in FITTING_KINDS]
    return assigned, [(name, count) for name, count in misfits if count]


def unfitting_values(column, fitting):
    return sum(count for kind, count in column.value_kinds().items() if PROBLEM_KINDS.get(kind, kind) not in fitting)
