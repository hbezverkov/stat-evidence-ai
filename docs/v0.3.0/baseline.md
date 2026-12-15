# Baseline: v0.2.0 on `main`

Verified 2026-12-15, before any v0.3.0 change, on the commit from which the branch `feature/v0.3.0-statistical-engine` was created. Each figure was measured again, not copied from earlier records.

| Item | Expected | Found |
|---|---|---|
| `main` | Merge commit `7fdebb30380036f0ec34cdefe602f0ee1d060c52` | Local `main` and `origin/main` at that commit |
| Release | v0.2.0, published | Tag `v0.2.0` points to `a66fd90d565ba9d5ce3233095fb4ad7a857d3cd1`, the release commit recorded in the [decision log](../decision-log.md#publication-of-v020). It is the only tag |
| Unit tests | 251 | `Ran 251 tests`, OK (Python 3.14.11, Windows 11) |
| Branch coverage | 99% | 99%: 430 statements, 1 missed; 100 branches, 1 partial |
| Hand-picked faults | 73 of 73 | `73 of 73 faults noticed` |
| Release gates | 12 of 12 | All 12 rows of [release-criteria.md](../release-criteria.md#gates) say Pass |
| CI on `7fdebb3` | 20 of 20 | 20 of 20 checks passed (run 49452104428) |

**Preserved.** The release v0.2.0, its tag, its files and checksums, the decision log entries D-01 to D-42, the v0.2.0 requirements, risk register, traceability matrix, evaluation records and the pilot's conclusion are not changed on the branch. New records for v0.3.0 are in this folder; entries D-43 onwards are added to the decision log.

**To repeat.** From the repository root:

```
python -B -m unittest discover -s tests
python -B docs/validation/check_test_strength.py
```

Coverage uses the tools in `requirements/` as described in the [development guide](../development.md#run-the-checks).
