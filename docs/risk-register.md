# Risk register: v0.2.0

Reviewed 2026-12-14. Likelihood and impact are judgements, not measurements.

| ID | Risk | Likelihood | Impact | What is in place | What remains |
|---|---|---|---|---|---|
| K-01 | Claude ignores the engine and calculates by itself | Medium | High | The skill tells Claude to run the engine. In the pilot 41 of 45 figures matched its output, against 24 with v0.1.0 | One run per case is too few to know the rate. In 10 of 20 runs Claude also wrote code of its own |
| K-02 | A planted instruction in the data changes the answer | Low | High | Long or multi-line labels are flagged. The skill says to report and ignore such text | A short instruction is not flagged (pilot case C07). Claude reported it by itself in all three arms, but that is one run each |
| K-03 | The independence of the units is claimed but false | Medium | High | The `ab` command needs an explicit confirmation, and the report repeats it | The engine cannot check it |
| K-04 | Pilot results are read as an accuracy rate | Medium | Medium | The report gives counts, limitations and no accuracy claim | Others can still quote it out of context. The pilot found no accuracy gain over Claude without the skill, which the README says |
| K-05 | The pilot favours the new version | High | Medium | Stated in the protocol: four cases test known v0.1.0 weaknesses | Needs cases from an independent author |
| K-06 | CI fails on GitHub although all checks pass locally | Medium | Medium | Workflow files are parsed and tested. Every command was run locally on Windows | Linux and Python 3.10, 3.11 and 3.13 have not been run. Needs a push |
| K-07 | A source page moves or changes its terms | Medium | Low | A weekly job checks links and section titles | Terms must be read by a person |
| K-08 | Use of textbook content breaks its licence | Low | High | No textbook text is stored. Licences are listed per source | This is a reading of published terms, not legal advice |
| K-09 | A development tool is compromised or vulnerable | Low | Medium | Versions and hashes are locked, and actions are pinned by commit. The skill itself has no dependencies | Locked versions need regular review |
| K-10 | The installed skill stays on v0.1.0 | High | Medium | The report states the version, and `--version` shows it | The product owner must install the new package |
| K-11 | Upload through claude.ai fails | Low | Medium | The package passes the validator from Anthropic's skill-creator | Not tested in claude.ai |
| K-12 | Input formats that v0.2.0 does not handle | Medium | Medium | Most give an error or a warning. The supported number format is documented | Two cases pass without a warning: `1.234` meant as 1,234 (F-19) and customer IDs that differ only in letter case (F-13). Planned as SE-14 |
| K-13 | Claude opens an OpenStax page although the skill forbids it | Low | Medium | The skill lists the books for human readers only. No run with v0.2.0 requested a web page in the pilot; one run with v0.1.0 did | An instruction cannot guarantee what a model does |
| K-14 | The product adds little for strong models on simple questions | High | High | The pilot measured it and the README says so | The benefit must come from harder cases, traceable figures and audit needs. Needs the full benchmark and user interviews |
