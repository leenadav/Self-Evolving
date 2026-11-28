# Freeze record: blind programmatic proposer (D-061)

| Item | Value |
|---|---|
| File | `research/engineering/blind_proposer/proposer.py` |
| sha256 | `cc710ae503287ec6e8a5c937f384efa6095f45ce5371ff794226b3146f4a25a4` |
| Frozen | 2026-11-28, before any target data was read by its author (see `READ_LOG.md`) |
| λ | 0.5 (D-066), constant `LAMBDA` in the file |
| Interfaces | `proposer-space/1` (from TASK.md), `proposer-prior/1` (from bundle/), harness broker (#104) |
| Self-test | `python3 -B -I proposer.py --self-test` → `proposer self-test: ok (58 candidates, 12 seeds; median rank K 7.5, 0 30.0, P 37.0)` |

This hash goes into the harness config as `proposer.sha256`; the harness refuses an arm whose copy differs. Any later
change to `proposer.py` is a new version with a new freeze record, never an edit of this one. Custody: `convention only`.
