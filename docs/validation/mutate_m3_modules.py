"""Run every Cosmic Ray mutant of the modules M3 added or changed, with the functions of run_mutation_tests.py:
the same configuration, test command and 30-second limit, and the same summary.

Local evidence only: the authoritative run is the sharded CI run over the whole engine (D-112). Used in the M3
risk-based round (D-126); its summaries are kept in mutation-results/m3-modules-*.json.

Usage, from the repository root, with requirements/mutation.txt installed:
    python docs/validation/mutate_m3_modules.py REPOSITORY WORKERS OUTPUT
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / 'docs/validation'))
import run_mutation_tests as runner  # noqa: E402

MODULES = ('statevidence/inference_methods.py', 'statevidence/inference.py', 'statevidence/disclosure.py',
           'statevidence/exploration.py', 'statevidence/interface.py')

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as workspace:
        inventory = runner.list_mutants(workspace)
        chosen = [identifier for identifier in inventory if identifier.split('|')[0].endswith(MODULES)]
        runner.log(f'{len(inventory)} mutants in the engine; {len(chosen)} in the new modules')
        mutants, measured = runner.run_mutants(workspace, chosen, int(sys.argv[2]))
    explained = json.loads(runner.EQUIVALENT_MUTANTS.read_text(encoding='utf-8'))
    summary = runner.summarize(mutants, explained)
    Path(sys.argv[3]).write_text(json.dumps(dict(inventory_size=len(inventory), chosen=len(chosen),
                                                 summary=summary, mutants=mutants), indent=1, default=str),
                                 encoding='utf-8')
    print(json.dumps({key: value for key, value in summary.items() if not key.endswith('_mutants')}, indent=1,
                     default=str))
