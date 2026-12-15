"""Evaluate a fixed list of calls with the distributions module found under SCRIPTS; write the results as JSON.

Usage: python assess_surviving_mutants_worker.py SCRIPTS CALLS_JSON OUT_JSON
Run by assess_surviving_mutants.py, once for the unchanged engine and once for each mutant.
Each call is [kind, ...]: ["evaluate", name, function, parameters, x], ["beta", a, b, x] or ["gamma", a, x].
A result is a float, an int, or "error: Type" when the call raised.
"""
import json
import sys
import time

scripts, calls_path, out_path = sys.argv[1:4]
sys.path.insert(0, scripts)
from statevidence import distributions  # noqa: E402

calls = json.load(open(calls_path, encoding='utf-8'))
results, started = [], time.perf_counter()
for call in calls:
    try:
        if call[0] == 'evaluate':
            value = distributions.evaluate(call[1], call[2], call[3], call[4])
            value = value['result'] if 'result' in value else f"error: {value.get('error', value)}"
        elif call[0] == 'beta':
            a, b, x = call[1:]
            value = list(distributions.incomplete_beta(a, b, x, 1 - x))
        else:
            value = list(distributions.incomplete_gamma(call[1], call[2]))
    except Exception as raised:  # a mutant may raise anything; record it
        value = f'error: {type(raised).__name__}'
    results.append(value)
json.dump(dict(seconds=time.perf_counter() - started, results=results), open(out_path, 'w', encoding='utf-8'))
