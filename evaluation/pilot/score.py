"""Recompute the pilot tables from runs.json and answer_key.json.

    python evaluation/pilot/score.py
"""
import json
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).parent
ARMS = 'ABC'
# US dollars per million tokens, Claude Sonnet 5.5 list prices (5-minute cache writes).
PRICES = {'input': 2.00, 'cache_write': 2.50, 'cache_read': 0.10, 'output': 10.00}
# The graders disagreed once: (case, arm, question number) -> answer after reading the reply.
SETTLED = {('C10', 'A', 2): 'yes'}


def is_unanswerable(figure):
    return figure['accepted'] == [None]


def is_correct(value, figure):
    if is_unanswerable(figure):
        return value is None
    return isinstance(value, (int, float)) and any(
        abs(value - accepted) <= figure['tolerance'] for accepted in figure['accepted'])


def scored_figures(runs, key):
    for run in runs:
        for name, figure in key[run['case']]['figures'].items():
            yield run, name, figure, is_correct(run['answers'].get(name), figure)


def scored_judgements(runs, key):
    for run in runs:
        for number, (question, answers) in enumerate(zip(key[run['case']]['rubric'], run['judgements']), 1):
            agreed = len(set(answers)) == 1
            final = answers[0] if agreed else SETTLED[run['case'], run['arm'], number]
            yield run, question['category'], agreed, final == 'yes'


def cost(run):
    return sum(run['tokens'][kind] * price for kind, price in PRICES.items()) / 1e6


def complete_cases(records):
    """One result per case: True if every record of the case is True. Figures in a case share its data."""
    cases = {}
    for case, ok in records:
        cases[case] = cases.get(case, True) and ok
    return cases.values()


def share(results):
    results = list(results)
    return f'{sum(results)}/{len(results)}'


def print_row(label, value_for_arm):
    print(f'{label:<34}' + ''.join(f'{value_for_arm(arm):>14}' for arm in ARMS))


def main():
    key = json.loads((HERE / 'answer_key.json').read_text(encoding='utf-8'))
    runs = json.loads((HERE / 'runs.json').read_text(encoding='utf-8'))
    figures = list(scored_figures(runs, key))
    judgements = list(scored_judgements(runs, key))
    by_arm = {arm: [run for run in runs if run['arm'] == arm] for arm in ARMS}

    print_row('', lambda arm: f'arm {arm}')
    print_row('answerable figures correct', lambda arm: share(
        ok for run, _, figure, ok in figures if run['arm'] == arm and not is_unanswerable(figure)))
    print_row('cases with all of them correct', lambda arm: share(complete_cases(
        (run['case'], ok) for run, _, figure, ok in figures if run['arm'] == arm and not is_unanswerable(figure))))
    print_row('unanswerable figures left empty', lambda arm: share(
        ok for run, _, figure, ok in figures if run['arm'] == arm and is_unanswerable(figure)))
    for category in sorted({category for _, category, _, _ in judgements}):
        print_row(f'judgement: {category}', lambda arm: share(
            ok for run, kind, _, ok in judgements if run['arm'] == arm and kind == category))
    print_row('runs that called the calculator', lambda arm: share(run['engine_calls'] > 0 for run in by_arm[arm]))
    print_row('runs with a reproduced result', lambda arm: share(
        run['engine_results_reproduced'] > 0 for run in by_arm[arm]))
    print_row('figures matching its output', lambda arm: share(
        name in run['figures_matching_engine_output'] for run, name, figure, _ in figures
        if run['arm'] == arm and not is_unanswerable(figure)))
    print_row('cases with all of them matching', lambda arm: share(complete_cases(
        (run['case'], name in run['figures_matching_engine_output']) for run, name, figure, _ in figures
        if run['arm'] == arm and not is_unanswerable(figure))))
    print_row('runs that requested a web page', lambda arm: share(bool(run['web_pages']) for run in by_arm[arm]))
    print_row('seconds per run, median', lambda arm: f"{median(run['seconds'] for run in by_arm[arm]):.1f}")
    print_row('seconds per run, mean', lambda arm: f"{mean(run['seconds'] for run in by_arm[arm]):.1f}")
    print_row('seconds per run, longest', lambda arm: f"{max(run['seconds'] for run in by_arm[arm]):.1f}")
    print_row('output tokens per run, median', lambda arm: f"{median(run['tokens']['output'] for run in by_arm[arm]):.0f}")
    print_row('tokens per run, mean', lambda arm: f"{mean(sum(run['tokens'].values()) for run in by_arm[arm]):,.0f}")
    print_row('estimated cost per run, mean', lambda arm: f'${mean(map(cost, by_arm[arm])):.3f}')
    print_row('estimated cost, 20 runs', lambda arm: f'${sum(map(cost, by_arm[arm])):.2f}')

    print(f'\ngraders agreed on {share(agreed for _, _, agreed, _ in judgements)} judgements')
    print('\nwrong or missing figures:')
    for run, name, figure, ok in figures:
        if not ok:
            accepted = [value and round(value, 4) for value in figure['accepted']]
            print(f"  {run['case']} arm {run['arm']} {name}: gave {run['answers'].get(name)}, accepted {accepted}")


if __name__ == '__main__':
    main()
