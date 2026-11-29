# Freeze record: blind programmatic proposer (D-061)

## v2 (current)

| Item | Value |
|---|---|
| File | `research/engineering/blind_proposer/proposer.py` |
| sha256 | `053af32e284ef61660bb470394ff50fc59e89035c4bb82d54f954780c9d9e56b` |
| Frozen | 2026-11-28, before any target data was read by its author (see `READ_LOG.md`) |
| Change from v1 | the contract falsifier's required change (#109): `p_K` now multiplies the initial prior, so a null bundle reproduces arm 0 exactly. Test added: a null bundle gives arm 0's exact order for every seed, under uniform and non-uniform initial priors (it fails on v1). |
| λ | 0.5 (D-066), constant `LAMBDA` in the file |
| Interfaces | `proposer-space/1` (from TASK.md), `proposer-prior/1` (from bundle/), harness broker (#104) |
| Self-test | `python3 -B -I proposer.py --self-test` → `proposer self-test: ok (58 candidates, 12 seeds; median rank K 7.5, 0 30.0, P 37.0)` |

## v1 (superseded, never to be run)

sha256 `cc710ae503287ec6e8a5c937f384efa6095f45ce5371ff794226b3146f4a25a4` (commit 8b3f81c). With a bundle present,
`p_K` dropped the initial prior, so a null bundle did not reproduce arm 0.

The current hash goes into the harness config as `proposer.sha256`; the harness refuses an arm whose copy differs.
Any later change to `proposer.py` is a new version with a new row, never an edit of an earlier one. Custody:
`convention only`.
