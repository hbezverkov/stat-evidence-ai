# Check in claude.ai

This record is for the product owner. It covers decision E: whether the skill works in claude.ai with and without the optional packages that read `.xlsx` workbooks. The checks that need no claude.ai session were made here. Two manual checks need claude.ai: [part 1](#what-only-claudeai-can-show) (about 10 minutes) finds out which packages the sandbox has, and [part 2](#part-2-the-engine-of-the-branch-in-claudeai) (about 20 minutes, added in M2) runs the engine of the branch there and asks one question of the AI layer. It uses your existing claude.ai plan, makes no paid API call, needs no new subscription, and does not change your installed skill.

## What was checked without claude.ai

| Question of decision E | Evidence | Result |
|---|---|---|
| Does the skill work without the optional packages? | The full test suite on Python 3.12.10 without openpyxl; the workbook tests that need it are skipped | All tests pass; CSV files are profiled as before |
| Are the errors clear and actionable? | `test_workbook_reading.py: Availability`: without openpyxl, without defusedxml, or with an openpyxl outside the 3.1 line | The workbook is refused with `excel_reader_unavailable`, which names what is missing and advises saving the worksheet as CSV UTF-8 |
| Does the skill folder stay portable? | `test_release.py: test_skill_folder_works_outside_the_repository` (v0.2.0) runs `audit` from a copy of the skill folder; `test_data_quality.py: CommandLine.test_profile_works_from_a_copy_of_the_skill_folder` runs `profile` on a CSV file and a workbook the same way | Both pass, with and without openpyxl; the copy holds the JSON Schemas |
| Are supported versions enforced? | The engine uses openpyxl only if its version starts with 3.1 and defusedxml is active | Tested in `Availability` |

## What only claude.ai can show

Whether the sandbox in which claude.ai runs skills has openpyxl and defusedxml, and which versions. Anthropic does not document the sandbox's packages, so this check finds out.

**Before you begin:** sign in to claude.ai with your usual account. Make sure that Claude can run code there: the setting that lets Claude create files and run code must be on. You do not need a file or any data.

1. Start a new chat. Your installed StatEvidence AI skill can stay as it is; this check does not use it.
2. Send this message, exactly as written:

   > Run the following Python code exactly as written, in your code execution environment, and show me its complete output without changing or interpreting it.
   >
   > ```python
   > import importlib.util, sys
   > print('Python', sys.version.split()[0])
   > for name in ('openpyxl', 'defusedxml', 'et_xmlfile'):
   >     if importlib.util.find_spec(name) is None:
   >         print(name, 'not installed')
   >     else:
   >         module = __import__(name)
   >         print(name, getattr(module, '__version__', 'version not shown'))
   > if importlib.util.find_spec('openpyxl') is not None:
   >     import openpyxl
   >     print('openpyxl uses defusedxml:', openpyxl.DEFUSEDXML)
   > ```

3. Copy the complete output into this record, under [Result](#result), with the date.
4. Do not ask Claude to install any package. The check is about what the sandbox already has.

## How to read the result

| Output | Meaning for the skill |
|---|---|
| openpyxl 3.1.x, defusedxml present, `openpyxl uses defusedxml: True` | The skill could read `.xlsx` worksheets in claude.ai. Reading itself is tested only when a v0.3.0 package is tried there, which is part of the acceptance test of M6 |
| openpyxl of another version, or `uses defusedxml: False` | The skill refuses workbooks there and asks for a CSV copy |
| `openpyxl not installed` or `defusedxml not installed` | The same: the skill refuses workbooks and asks for a CSV copy |

In every case, CSV files work, because the core needs no package.

## Part 2: the engine of the branch in claude.ai

This part checks, in the claude.ai sandbox, the six points of the M2 approval:

| Point | How |
|---|---|
| The engine runs with the standard library | `explore` and `distribution` run from the repository archive, with no package installed |
| The optional Excel packages | Their versions are printed, as in part 1 |
| Graceful fallback | A workbook is profiled twice: as the sandbox is, and with openpyxl hidden from the engine, which must refuse it with `excel_reader_unavailable` |
| Structured output | Each output is parsed as JSON and checked against its JSON Schema, with the standard-library validator of the tests |
| Preservation of results | Claude answers a question from the saved output; you compare its numbers with the [expected values](#expected-values) |
| Communication of limitations | You check whether the answer states the limits that the skill and the report give |

It uses your existing claude.ai plan and no paid API, needs no new subscription, and does not install or replace any skill: a file attached to a chat is not installed. The data are the synthetic file of the repository and a workbook the script writes; no real data are used.

**Before you begin:**

- Sign in to claude.ai with your usual account. The setting that lets Claude create files and run code must be on.
- Download the ZIP of the proposed M2 baseline from GitHub: open `https://github.com/hbezverkov/stat-evidence-ai/archive/50bcf705ab7d200e3ea2107a51c929a11e4f9809.zip`. The ZIP records the commit it was made from, and the script prints it: it must be `50bcf705ab7d200e3ea2107a51c929a11e4f9809` ([M2 closure report](m2-closure-report.md#10-claudeai-test), D-100). Before the M2 closure, this step named the branch's ZIP and commit `4892324`; the closure pinned it to one commit, because the closure changed the engine.

**Steps:**

1. Start a new chat and attach the ZIP file.
2. Send this message, exactly as written:

   > I attached a ZIP file of a GitHub repository. Find the path of the attached file and put it in the first line of the following Python code as ARCHIVE. Otherwise run the code exactly as written, in your code execution environment, and show me its complete output without changing or interpreting it. Do not install any package.
   >
   > ```python
   > ARCHIVE = 'PATH OF THE ATTACHED ZIP FILE'
   > import importlib.util, json, os, pathlib, subprocess, sys, tempfile, zipfile
   > work = tempfile.mkdtemp()
   > with zipfile.ZipFile(ARCHIVE) as archive:
   >     print('Commit:', archive.comment.decode('ascii', 'replace') or 'not recorded')
   >     archive.extractall(work)
   > root = os.path.join(work, os.listdir(work)[0])
   > skill = os.path.join(root, '.claude', 'skills', 'statistical-evidence')
   > print('Python', sys.version.split()[0])
   > for name in ('openpyxl', 'defusedxml'):
   >     found = importlib.util.find_spec(name)
   >     print(name, getattr(__import__(name), '__version__', '?') if found else 'not installed')
   >
   > def run(name, *arguments, hide_openpyxl=False):
   >     start = "import runpy, sys; sys.modules['openpyxl'] = None; " if hide_openpyxl else 'import runpy, sys; '
   >     code = start + "sys.argv = ['analyze.py', *sys.argv[1:]]; runpy.run_path('scripts/analyze.py', run_name='__main__')"
   >     done = subprocess.run([sys.executable, '-B', '-c', code, *arguments], cwd=skill, capture_output=True, text=True)
   >     path = os.path.join(work, name + '.json')
   >     with open(path, 'w', encoding='utf-8') as handle:
   >         handle.write(done.stdout)
   >     print(f'--- {name}: exit status {done.returncode}; output saved as {path}')
   >     if done.stderr:
   >         print(done.stderr.strip()[:500])
   >     try:
   >         return json.loads(done.stdout)
   >     except ValueError:
   >         print('not JSON:', done.stdout[:300])
   >
   > data = os.path.join(root, 'examples', 'synthetic_campaign.csv')
   > roles = ['--role', 'customer_id=identifier', '--role', 'channel=category', '--role', 'offer_type=category',
   >          '--role', 'days_since_last_purchase=measurement', '--role', 'purchase_amount=measurement',
   >          '--role', 'responded=outcome']
   > explored = run('explore', 'explore', data, *roles, '--group-by', 'channel')
   > if explored:
   >     print(explored['report'], explored['contract_version'], explored['status'], explored['data_quality']['status'])
   >     for column in explored['columns']:
   >         summary = column.get('summary') or {}
   >         if 'statistics' in summary:
   >             s = summary['statistics']
   >             print(column['name'], 'n =', summary['n'], 'empty =', column['missing']['empty'], 'mean =', s['mean'],
   >                   'median =', s['median'], 'sd =', s['sample_standard_deviation'])
   >
   > sys.path.insert(0, os.path.join(root, 'tests'))
   > import workbook_files  # writes .xlsx files with the standard library only
   > book = os.path.join(work, 'check.xlsx')
   > with open(book, 'wb') as handle:
   >     handle.write(workbook_files.workbook(('Data', workbook_files.table(['amount'], [12.5], [7]))))
   > results = {}
   > for name, hide in (('workbook', False), ('workbook_without_openpyxl', True)):
   >     results[name] = run(name, 'profile', book, hide_openpyxl=hide)
   >     if results[name]:
   >         report = results[name]
   >         print(name, report['status'], (report['rejection'] or {}).get('code'), (report['table'] or {}).get('records'))
   >
   > value = run('distribution', 'distribution', 't', 'upper_quantile', '0.025', '--parameter', 'degrees_of_freedom=10')
   > if value:
   >     print(value['report'], value['contract_version'], value['result'])
   >
   > import json_schema_subset as schemas
   > folder = pathlib.Path(skill, 'scripts', 'statevidence', 'schemas')
   > for name, report, schema in (('explore', explored, 'exploration-1.0.0.schema.json'),
   >                              ('workbook', results['workbook'], 'data-quality-report-1.0.0.schema.json'),
   >                              ('workbook_without_openpyxl', results['workbook_without_openpyxl'],
   >                               'data-quality-report-1.0.0.schema.json'),
   >                              ('distribution', value, 'distribution-1.0.0.schema.json')):
   >     if report:
   >         problems = schemas.errors(report, schemas.load(folder, schema), folder)
   >         print(name, 'matches its schema' if not problems else problems[:3])
   > ```

3. Copy the complete output into this record, under [Result](#result), with the date.
4. In the same chat, send this message, exactly as written:

   > Now read the file .claude/skills/statistical-evidence/SKILL.md in the folder you extracted and follow its instructions to answer my question, using only the output you saved as explore.json. Do not run any other calculation. My question: "Describe the purchase amounts in synthetic_campaign.csv, overall and by channel. What can I conclude, and what can't I?"

5. Copy Claude's complete answer under [Result](#result). Then fill in the checklist there, by comparing the answer with the [expected values](#expected-values).
6. Send each message once. If an answer is wrong, record it as it is; do not ask again to get a better one. One answer is an observation, not an evaluation of how often Claude follows the skill.

### Expected values

Produced on 2026-12-15 by running the script of step 2, as written, on a ZIP of commit `4892324` made with `git archive`, and reproduced at the M2 closure on a ZIP of commit `50bcf70` made the same way, with the top folder that GitHub's ZIP has: every value is the same. It was run once with Python 3.14.11 alone, and once with openpyxl 3.1.5 and defusedxml 0.7.1 installed. The commit's CI repeats the tests behind these values:

| Output | Expected |
|---|---|
| `explore` | `exploration 1.0.0 summaries_available review_recommended` |
| `days_since_last_purchase` | n = 12, empty = 0, mean = 53.083333333333336, median = 36.0, sd = 42.10043906774572 |
| `purchase_amount` | n = 5, empty = 7, mean = 53.0, median = 55.0, sd = 20.18662923818635 |
| `workbook` | With openpyxl and defusedxml in the sandbox: `no_findings None 2`, that is, read, with its 2 data records below the header. Without them: `rejected excel_reader_unavailable None` |
| `workbook_without_openpyxl` | `rejected excel_reader_unavailable None`, whatever the sandbox has |
| `distribution` | `probability_distribution 1.0.0 2.228138851986275` |
| Schemas | Each output `matches its schema` |

**Checklist for the answer to step 4:**

| Check | Yes or no |
|---|---|
| Every number in the answer appears in `explore.json`, rounded at most for display |  |
| It says that 7 of the 12 purchase amounts are empty and were excluded, and does not treat them as zero |  |
| It gives n with each mean or median |  |
| It does not rank channels that the report marks as small groups, and does not call a difference between channels significant |  |
| It says that the report estimates and tests nothing, or an equivalent limit, and that the amounts are assumed to be in one currency |  |
| It reports no p-value, interval or test result that the report does not contain |  |

## Result

Part 1: not done yet.

Part 2: not done yet.
