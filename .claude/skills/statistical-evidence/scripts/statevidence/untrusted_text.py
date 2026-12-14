"""Show text from a data file safely: on one line, shortened, and flagged with its location.

This limits how much unexpected text reaches the reader of a report. It does not
detect instructions: a short, ordinary-looking label is not flagged.
"""
DISPLAY_LENGTH = 60
LISTED_FLAGS = 10


def reason_to_flag(text):
    if len(text.splitlines()) > 1:
        return 'line_break'
    return 'long' if len(text) > DISPLAY_LENGTH else None


def display(text):
    one_line = ' '.join(text.splitlines())
    return one_line if len(one_line) <= DISPLAY_LENGTH else one_line[:DISPLAY_LENGTH] + '…'


def display_column(position, name):
    """Number a flagged column name, so that two names shortened to the same text stay distinct."""
    return f'column {position}: {display(name)}' if reason_to_flag(name) else name


def flag_text(columns, rows, label_columns):
    """Locate flagged column names (record 1 is the header) and flagged cells of the label columns."""
    flags = [dict(record=1, column=f'column {position}', reason=reason)
             for position, name in enumerate(columns, 1) if (reason := reason_to_flag(name))]
    flags += [dict(record=number, column=column, reason=reason)
              for number, row in enumerate(rows, 2) for column in label_columns
              if (reason := reason_to_flag(row[column]))]
    return dict(count=len(flags), first=flags[:LISTED_FLAGS])
