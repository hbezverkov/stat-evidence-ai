# Licensing

Checked on 2026-12-14. This is a reading of published terms, not legal advice.

## What this repository contains

| Material | Origin | Licence |
|---|---|---|
| Code, instructions, documentation and tests | Written for this project with help from Claude | [MIT](../LICENSE) |
| Example and pilot data | Invented for this project | MIT |
| The 60 pilot replies in `evaluation/pilot/replies` | Written by Claude during the pilot. Anthropic's [consumer terms](https://www.anthropic.com/legal/consumer-terms) and [commercial terms](https://www.anthropic.com/legal/commercial-terms) assign any rights in outputs to the user | MIT, as far as rights exist |

**No third-party code, book text, image or dataset is stored here or in the packages.** Book titles, section titles and links are references. The reference index uses its own wording and its own examples.

## What it only refers to

| Material | Terms | How it is used |
|---|---|---|
| OpenStax books | CC BY-NC-SA 4.0, and no use with generative AI without permission | Link for human readers. Claude is told not to open them |
| OpenIntro books | CC BY-SA 3.0 | Link and section title. No text copied |
| NIST/SEMATECH handbook | No statement for the handbook found | Link and section title. No text copied |
| Newcombe (1998) | Publisher's copyright | Citation only |

Details are in the [source index](../.claude/skills/statistical-evidence/references/sources.md).

## Development tools

The skill needs only Python. SciPy, Statsmodels, coverage.py, Cosmic Ray and the packages they need are listed in `requirements/` with version and hash. They are downloaded from PyPI by whoever runs the checks and are never part of this repository or its packages. Their licences are BSD, MIT, Apache 2.0, PSF and, for `yattag`, LGPL. Using them as separate tools puts no condition on this project's licence. The GitHub Actions used in CI are referenced by commit, not copied.

## Names

Claude, Anthropic, OpenStax, OpenIntro and NIST are named to describe what was used. They have not endorsed this project. The advertising channels named in pilot case C18 are real, but the numbers are invented.
