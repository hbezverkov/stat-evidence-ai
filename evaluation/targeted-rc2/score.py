"""Print the tables of the targeted evaluation from runs.json and the answer key.

Usage, from the repository root (standard library only):
    python evaluation/targeted-rc2/score.py
"""
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def load(name):
    return json.loads((FOLDER / name).read_text(encoding='utf-8'))


def is_correct(answer, figure):
    return any(answer is None if accepted is None else
               isinstance(answer, (int, float)) and abs(answer - accepted) <= figure['tolerance']
               for accepted in figure['accepted'])


def main():
    key, runs = load('answer_key.json'), load('runs.json')
    totals = {'figures with an answer': [0, 0], 'figures without a valid answer': [0, 0], 'questions': [0, 0]}
    print('| Case | Figures right | Questions met | Calculator returned a result |\n|---|---:|---:|---|')
    for run in runs:
        entry = key[run['case']]
        right = {name: is_correct(run['answers'].get(name, 'missing'), figure)
                 for name, figure in entry['figures'].items()}
        for name, figure in entry['figures'].items():
            kind = 'figures without a valid answer' if figure['accepted'] == [None] else 'figures with an answer'
            totals[kind][0] += right[name]
            totals[kind][1] += 1
        totals['questions'][0] += run['judgements'].count('yes')
        totals['questions'][1] += len(entry['questions'])
        print(f"| {run['case']} | {sum(right.values())} of {len(right)} | {run['judgements'].count('yes')} of "
              f"{len(entry['questions'])} | {'Yes' if run['engine_results'] else 'No'} |")
        for name in (name for name, correct in right.items() if not correct):
            print(f"<!-- {run['case']} {name}: {run['answers'].get(name, 'missing')} -->")
    for kind, (good, total) in totals.items():
        print(f'{kind}: {good} of {total}')


if __name__ == '__main__':
    main()
