"""Dependency-free campaign audit, binary experiment calculator, data quality report, exploratory analysis,
probability distributions and statistical inference for means and proportions."""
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
from statevidence.descriptive import PERCENTILE_METHODS
from statevidence.disclosure import MODES as DISCLOSURE_MODES
from statevidence.distributions import DISTRIBUTIONS, FUNCTIONS, distribution_report
from statevidence.exploration import explore_file
from statevidence.inference import ADJUSTMENTS, MAX_ANALYSES, infer_file, infer_without_file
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
    add_table_options(commands.add_parser('profile', help='data quality report for a CSV file or an .xlsx '
                                                          'worksheet; it estimates nothing'))
    exploration = commands.add_parser('explore', help='exploratory analysis of a CSV file or an .xlsx worksheet: '
                                                      'summaries by declared role; it estimates and tests nothing')
    add_table_options(exploration)
    add_missing_code_options(exploration)
    exploration.add_argument('--group-by', metavar='COLUMN',
                             help='summarise each group of a category, outcome or identifier column')
    exploration.add_argument('--percentiles', metavar='P,P,...', help='percentiles to report, between 0 and 100')
    exploration.add_argument('--percentile-method', choices=PERCENTILE_METHODS,
                             help='hyndman_fan_6 (the NIST default) or hyndman_fan_7 (Excel PERCENTILE.INC)')
    exploration.add_argument('--rare-count', type=int, metavar='N', help='a category with fewer records is rare')
    exploration.add_argument('--max-categories', type=int, metavar='N', help='the most categories listed')
    exploration.add_argument('--max-groups', type=int, metavar='N', help='the most groups summarised')
    add_disclosure_options(exploration)
    inference = commands.add_parser('infer', help='confidence intervals and tests for means and proportions, of '
                                                  'the columns of a CSV file or an .xlsx worksheet, or of summaries '
                                                  'and counts without a file')
    inference.add_argument('path', nargs='?', help='the file; leave it out when every analysis gives summaries or '
                                                   'counts')
    add_reading_options(inference)
    add_missing_code_options(inference)
    inference.add_argument('--analysis', action='append', default=[], metavar='JSON',
                           help=f'one analysis as a JSON object, such as {{"method": "one_mean", "column": "amount", '
                                f'"null_value": 10, "independence_confirmed": true}}; repeat for each, at most '
                                f'{MAX_ANALYSES}. The methods and their fields are in references/methods.md')
    inference.add_argument('--significance-level', type=float, metavar='ALPHA',
                           help='from 0.001 to 0.5; 0.05 if left out')
    inference.add_argument('--adjustment', choices=ADJUSTMENTS,
                           help='bonferroni divides the significance level among the analyses; none if left out')
    add_disclosure_options(inference)
    distribution = commands.add_parser('distribution', help='a probability or quantile of a normal, t, chi-square, '
                                                            'F or binomial distribution')
    distribution.add_argument('name', choices=DISTRIBUTIONS)
    distribution.add_argument('function', choices=FUNCTIONS)
    distribution.add_argument('value', type=float, help='x, k or a probability p, as the function needs')
    distribution.add_argument('--parameter', action='append', default=[], metavar='NAME=VALUE',
                              help='a parameter of the distribution, such as degrees_of_freedom=10; repeat for each')
    return parser


def add_table_options(table):
    table.add_argument('path')
    add_reading_options(table)


def add_reading_options(table):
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


def add_missing_code_options(table):
    table.add_argument('--missing-code', action='append', default=[], metavar='COLUMN=CODE',
                       help='user-declared text that marks a missing value in a column; repeat for each code')
    table.add_argument('--missing-code-all', action='append', default=[], metavar='CODE',
                       help='user-declared text that marks a missing value in every column')


def add_disclosure_options(report):
    report.add_argument('--disclosure-mode', choices=DISCLOSURE_MODES,
                        help='what the report may show; privacy_preserving if left out')
    report.add_argument('--authorize-labels', action='append', default=[], metavar='COLUMN',
                        help='a category or outcome column whose labels the report may show, in the '
                             'standard_analytical or detailed_local mode; repeat for each column')
    report.add_argument('--disclosure-threshold', type=int, metavar='K',
                        help='the fewest records a shown count or summary may describe; 10 or more, 10 if left out')


def run(options):
    if options.command == 'profile':
        return profile_file(options.path, options.encoding, options.delimiter, options.number_format,
                            options.date_order, options.key, LIMITS, options.sheet, options.header_row,
                            parse_roles(options.role))
    if options.command == 'explore':
        return explore_file(options.path, LIMITS, **exploration_options(options))
    if options.command == 'infer':
        if options.path is None:
            return infer_without_file(**inference_options(options))
        return infer_file(options.path, LIMITS, **inference_options(options))
    if options.command == 'distribution':
        return distribution_report(options.name, options.function, parse_parameters(options.parameter),
                                   options.value)
    if options.command == 'audit':
        outcome_map = None if options.outcome_map is None else parse_outcome_map(options.outcome_map)
        distinct_ids = () if options.distinct_ids is None else parse_distinct_ids(options.distinct_ids)
        return audit(options.csv_path, outcome_map, options.number_format, distinct_ids)
    return compare(options.a_success, options.a_total, options.b_success, options.b_total,
                   options.independent_units)


def exploration_options(options):
    """The user's decisions as explore_file takes them; an option left out keeps the engine's default."""
    chosen = dict(encoding=options.encoding, delimiter=options.delimiter, number_format=options.number_format,
                  date_order=options.date_order, key=options.key, sheet=options.sheet, header_row=options.header_row,
                  roles=parse_roles(options.role), missing_codes=parse_missing_codes(options.missing_code),
                  missing_codes_all_columns=options.missing_code_all, group_by=options.group_by,
                  percentile_method=options.percentile_method, rare_count=options.rare_count,
                  max_categories=options.max_categories, max_groups=options.max_groups, **disclosure_options(options))
    if options.percentiles is not None:
        chosen['percentiles'] = [parse_number(text, 'A percentile') for text in options.percentiles.split(',')]
    return {name: value for name, value in chosen.items() if value is not None}


def inference_options(options):
    """The user's decisions as infer_file and infer_without_file take them. An option left out keeps the engine's
    default; so does one given empty, because the options that read a table are refused without a file."""
    chosen = dict(encoding=options.encoding, delimiter=options.delimiter, number_format=options.number_format,
                  date_order=options.date_order, key=options.key, sheet=options.sheet, header_row=options.header_row,
                  roles=parse_roles(options.role), missing_codes=parse_missing_codes(options.missing_code),
                  missing_codes_all_columns=options.missing_code_all,
                  analyses=[parse_analysis(text, number) for number, text in enumerate(options.analysis, start=1)],
                  significance_level=options.significance_level, adjustment=options.adjustment,
                  **disclosure_options(options))
    return {name: value for name, value in chosen.items() if value not in (None, [], {})}


def disclosure_options(options):
    return dict(disclosure_mode=options.disclosure_mode, authorized_label_columns=options.authorize_labels or None,
                disclosure_threshold=options.disclosure_threshold)


def parse_analysis(text, number):
    """One --analysis as the object it writes. Strict JSON: a key written twice, NaN and Infinity are refused,
    not read as one of the values or as a number."""
    def unique(pairs):
        names = [name for name, _ in pairs]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f'Analysis {number} names {repeated[0]!r} more than once')
        return dict(pairs)

    def refuse(constant):
        raise ValueError(f'Analysis {number}: {constant} is not a JSON number')

    try:
        return json.loads(text, object_pairs_hook=unique, parse_constant=refuse)
    except json.JSONDecodeError as error:
        raise ValueError(f'Analysis {number} is not valid JSON: {error.msg}') from None


def parse_missing_codes(declarations):
    """['COLUMN=CODE', ...] as {column: [code, ...]}. A column name may contain '='; a code cannot."""
    codes = {}
    for declaration in declarations:
        column, separator, code = declaration.rpartition('=')
        if not separator or not code.strip():
            raise ValueError(f'Declare a missing code as COLUMN=CODE, not {declaration!r}')
        codes.setdefault(column, []).append(code)
    return codes


def parse_parameters(declarations):
    """['NAME=VALUE', ...] as {name: number}; a whole number stays an integer, as trials must be."""
    parameters = {}
    for declaration in declarations:
        name, separator, value = declaration.partition('=')
        if not separator:
            raise ValueError(f'Give a parameter as NAME=VALUE, not {declaration!r}')
        parameters[name.strip()] = parse_number(value, f'Parameter {name.strip()}')
    return parameters


def parse_number(text, what):
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        raise ValueError(f'{what} must be a number, not {text!r}') from None


def main():
    parser = build_parser()
    options = parser.parse_args()
    try:
        print(json.dumps(run(options), indent=2, allow_nan=False))
    except (ValueError, ArithmeticError, OSError, csv.Error) as error:
        parser.exit(2, f'Error: {error}\n')


if __name__ == '__main__':
    main()
