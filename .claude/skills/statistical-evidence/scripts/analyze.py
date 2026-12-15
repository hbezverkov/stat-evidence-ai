"""Dependency-free campaign audit, binary experiment calculator and data quality report."""
import argparse
import csv
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

# These names were importable from this file in v0.1.0 and stay available here.
from statevidence import __version__
from statevidence.amounts import NUMBER_FORMATS
from statevidence.campaign_audit import GROUPS, audit
from statevidence.campaign_file import REQUIRED
from statevidence.cell_values import DATE_ORDERS
from statevidence.column_roles import ROLES, parse_roles
from statevidence.comparison import compare
from statevidence.customer_ids import CONFIRMABLE_DIFFERENCES, parse_distinct_ids
from statevidence.data_quality import LIMITS, profile_file
from statevidence.delimited_table import DELIMITERS
from statevidence.input_file import DECLARABLE_ENCODINGS
from statevidence.outcomes import classify_outcome as outcome, parse_outcome_map, rate_summary
from statevidence.proportions import fisher, validate_counts, wilson


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version=f'StatEvidence AI {__version__}')
    commands = parser.add_subparsers(dest='command', required=True)
    campaign = commands.add_parser('audit')
    campaign.add_argument('csv_path')
    campaign.add_argument('--outcome-map', metavar='CODE=MEANING,...',
                          help='user-confirmed meaning of other outcome codes, for example Y=yes,N=no')
    campaign.add_argument('--number-format', choices=NUMBER_FORMATS,
                          help='user-confirmed way the file writes amounts: 1234.56, 1234,56 or both')
    campaign.add_argument('--distinct-ids', metavar='DIFFERENCE,...',
                          help='user-confirmed: IDs that differ only in this way are different customers; '
                               + ', '.join(CONFIRMABLE_DIFFERENCES))
    experiment = commands.add_parser('ab')
    for count in ('a-success', 'a-total', 'b-success', 'b-total'):
        experiment.add_argument('--' + count, type=int, required=True)
    experiment.add_argument('--independent-units', action='store_true')
    table = commands.add_parser('profile', help='data quality report for a CSV file or an .xlsx worksheet; '
                                                'it estimates nothing')
    table.add_argument('path')
    table.add_argument('--encoding', choices=DECLARABLE_ENCODINGS, help='user-confirmed encoding of the file')
    table.add_argument('--delimiter', choices=DELIMITERS, help='user-confirmed delimiter of the file')
    table.add_argument('--number-format', choices=NUMBER_FORMATS,
                       help='user-confirmed way the file writes numbers: 1234.56, 1234,56 or both')
    table.add_argument('--date-order', choices=DATE_ORDERS,
                       help='user-confirmed order of day and month in dates such as 05/03/2024')
    table.add_argument('--key', action='append', default=[], metavar='COLUMN',
                       help='a column that identifies a record; repeat for a key of several columns')
    table.add_argument('--sheet', metavar='NAME', help='user-chosen worksheet of a workbook, by its exact name')
    table.add_argument('--header-row', type=int, metavar='ROW',
                       help='user-confirmed row of a worksheet that holds the column names, from 1')
    table.add_argument('--role', action='append', default=[], metavar='COLUMN=ROLE',
                       help='user-declared role of a column: ' + ', '.join(ROLES) + '; repeat for each column')
    return parser


def run(options):
    if options.command == 'profile':
        return profile_file(options.path, options.encoding, options.delimiter, options.number_format,
                            options.date_order, options.key, LIMITS, options.sheet, options.header_row,
                            parse_roles(options.role))
    if options.command == 'audit':
        outcome_map = None if options.outcome_map is None else parse_outcome_map(options.outcome_map)
        distinct_ids = () if options.distinct_ids is None else parse_distinct_ids(options.distinct_ids)
        return audit(options.csv_path, outcome_map, options.number_format, distinct_ids)
    return compare(options.a_success, options.a_total, options.b_success, options.b_total,
                   options.independent_units)


def main():
    parser = build_parser()
    options = parser.parse_args()
    try:
        print(json.dumps(run(options), indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f'Error: {error}\n')


if __name__ == '__main__':
    main()
