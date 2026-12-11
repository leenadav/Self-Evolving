# DK5 harness (research/edv0/harness)

Moved into the repository from the project files (`edv0/triage_plan/step8/harness/`, CF-accepted, harness.py sha256 `e85dac6b…`).
One reviewed command per dev knockout set (preflight, run, records, append, tally); dev, R, record-only. See the docstring of `harness.py`.

Logic is the accepted code. The only differences from the project-files copies are listed in `PROVENANCE.md` (the hidden-folder id in two
test strings). Not included: data (`inputs/`, `out/`, `state/`, `specs/`), the mask list (it names custody directories; `MASK_LIST.template.txt`
shows the format), and run outputs.

Layout: `harness.py` reads the records (STAGE_TABLE, LEVER_RULE, TALLY_SOURCES) relative to its own directory as in the lab layout
(`<records>/step8/harness/`); in this repository `preflight`, `run` and the self-test do not need them, `tally` and `append` do.

CI runs (`research/ci/suites.json`): `tests/test_harness_refusals.py` (forbidden-path fragments, the subprocess filter, mask_exec fail-closed
exits), `harness.py --self-test` and `hc_cls.py --self-test`. `refusal_tests.py` and `mask_tests.py` need a pinned clone, the cached b6 and
`unshare -r -m`, so they stay lab-run: `python3 -B refusal_tests.py EDV0_DIR SCRATCH`, `python3 -B mask_tests.py EDV0_DIR SCRATCH`.

## Custody
The harness is the custody layer (forbidden-path audit, subprocess check, mask). Any change to it is protected: the falsifier's OK comes first, and the new sha goes into every ledger line. It has no counted use: dev, R, record-only.
