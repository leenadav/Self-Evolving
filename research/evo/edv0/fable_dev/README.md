# fable_dev - few-group protocol learning without supplied protocol knowledge (development study)

A family-agnostic learner: given a few labelled positive groups of one protocol family plus negatives, it emits a rule
(a conjunction of generic predicates over the payload bytes and the transport flag). Every atom parameter, prior and pick
is fitted from the labelled rows, and the primary (conservative) menu holds no protocol constant, field layout or
vocabulary. The menu of generic structure classes itself is hand-made and development-informed, and the secondary
(extended) menu holds two items the audit classes as borderline (`RESULT.md` section 9). The evaluation is a nested
leave-one-family-out protocol over the 22 development target families.

**Status: development numbers on families that were already studied. NOT a counted test.**
The pre-registration (method, procedure, predicted numbers) is `RULE.md`; the result of the single outer pass is
`RESULT.md`; the working log with every inner-fold number along the way is `PROGRESS.md`.

**Result of the single outer pass (19 Dec 2026): the breakthrough threshold was not met.** Pooled over the 22 families
(266 positives in 198 groups), primary menu: 120 TP with 20 "!" FP and 1 other FP when every family gets a rule (earlier
result ASTRA-Q1: 60 / 23 / 1); 56 TP with 3 "!" FP and 0 other FP when the learner abstains on the 16 families with few
groups; no family reaches recall 0.90 without a false positive in the registered series (one does, at one point, in the
fold-clean sensitivity series; five are needed). With 1 to 5 training groups per family the false positives do not fall. Details, controls and the knowledge-leak audit are in `RESULT.md`.

## One command

    python3 run.py --traffic <path to traffic_dev.jsonl>

runs, for both registered miner menus, the inner picks, the single outer leave-one-family-out pass, the data-efficiency
curve, the memorise-exact baseline and the shuffled-label control, and prints the tables (opaque family tokens only).
`--inner-only` stops before the outer pass and prints the picks and the predicted numbers. The outer pass refuses to run
while `RULE.md` is missing. Deterministic: every split, fold and tie-break is a function of sha256 hashes of the data,
and the only random number generator (the label permutation of the control) has a fixed seed. The registered pipeline needs the Python 3 standard library only
(two unused exploration files, `score.py` and `devscripts/metasel.py`, import numpy).

Tests (invented data, no traffic): `python3 -m unittest discover -s tests`

## Files

| file | role |
|---|---|
| `RULE.md` | pre-registration, committed before the outer pass: method, constants, pick procedure, predicted numbers, decision rule |
| `RESULT.md` | the result: verdict, headline and per-family tables, data-efficiency curve, controls, knowledge-leak audit, what failed |
| `result.json`, `result_report.txt`, `TABLES.md` | output of the single outer run: JSON written by `run.py --out`, its printed report, and the tables of `report_md.py` (tokens, configuration names and counts only) |
| `posthoc_anatomy.txt`, `posthoc_variants.txt` | post-hoc diagnostics, written after the outer pass (`RESULT.md` section 12): where the outer errors come from, hindsight ceilings, two variants tried on inner folds only |
| `PROGRESS.md` | working log of the checkpoints |
| `SHA256SUMS` | sha256 of every other file of this folder (`sha256sum -c SHA256SUMS`) |
| `fdata.py` | loads the traffic file, checks its sha256, builds the groups (near-duplicate payloads and case stems), folds, opaque tokens |
| `core.py` | the atom language (generic predicates over bytes) and bit-mask evaluation over all rows |
| `harness.py` | training tasks, grouped 5-fold cross-validation, the related-rows rule for leave-one-family-out |
| `mine.py`, `m_rel.py`, `m_tlv.py`, `m_text.py` | invariant miners: fixed-offset bytes and lengths, keyed and relational invariants, nested length-prefixed records, text and bracket structure |
| `plain.py` | the conservative miner menu (drops three generic but debatable choices; see the audit in `RESULT.md`) |
| `learn.py` | mining cache, cross-family reliability priors, the rule builder (threshold plus negative cover) |
| `xc_prior.py` | own-table prior: the family's own training groups enter the reliability estimate |
| `nested.py` | the nested protocol: configuration grid, two-stage pick, abstention gate, outer pass, data-efficiency curve |
| `run.py` | the command above and the report |
| `report_md.py` | markdown tables (headline, picks, per family, data-efficiency curve) from the JSON written by `run.py --out` |
| `base.py` | memorise-exact baseline |
| `tests/` | unit tests of the miners and of the protocol (grouping, nesting, determinism, controls) |
| `dev.py`, `devtools.py`, `devscripts/` | development runners and diagnostics (inner universes only), except the post-hoc diagnostics written after the outer pass: `devscripts/outer_anatomy.py` (outer errors), `devscripts/posthoc_variants.py` (inner folds only), `devscripts/cp_bars.py` and `devscripts/family_bootstrap.py` (both read `result.json` only) |
| `score.py`, `cal.py`, `xa_miners.py`, `xa_pool.py`, `xb_atoms.py`, `xd_cover.py` | ideas that did not help, kept for the record (not used by `run.py`) |

## Repository hygiene

No traffic row, payload byte or family label is stored here. Families appear as the first 8 hex digits of
sha256(label). The traffic file is read from the path given on the command line and is never copied.
