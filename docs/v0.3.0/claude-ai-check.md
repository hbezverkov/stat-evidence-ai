# Check of the optional packages in claude.ai

This record is for the product owner. It covers decision E: whether the skill works in claude.ai with and without the optional packages that read `.xlsx` workbooks. The checks that need no claude.ai session were made here, and the one that needs claude.ai is a manual check of about 10 minutes for the product owner. It uses your existing claude.ai plan, makes no paid API call, needs no new subscription, and does not change your installed skill.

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

## Trying the v0.3.0 skill in claude.ai

Not part of this check. Uploading the skill from the branch could replace your installed v0.2.0 skill, which needs your approval. It belongs to the acceptance test of the release candidate (M6), with a test package whose name cannot collide with the installed skill.

## Result

Not done yet.
