# Amendment D to PREREG_LIBRARY_SEALED: host-only refit against borrowed repair and a placebo (math lane, M12)

**D1, CF-cleared wording** (D1 applies the CF's five wording fixes to D0 a7155cca…, with no code change: demo-tuned parameters, the D2 restriction, a floor on |F|, the placebo's limits, the custody record) (30 Nov 2026). It is frozen by hash after the CF review and merged to `main` before its
pool pair is drawn. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) after Amendments A (A3
1b313569…), B (B1 0ab60d9e…) and C (C1 39d2c5b0…). It adds **steps D1 to D5** and their readouts. It changes nothing
in rev 2.1, A, B or C.

## D.1 Why (motivation only)
Exploratory demo runs, each prereg pushed before launch (M12 §4f; `RESULTS_HOST_REFIT*.md`):
- **Host-typed refit with a mask** (`host_refit_mask.py`) keeps the host engine's own blocking atom as the form of
  the repair and reads only a constant and a low-bit mask off the training probes. **No library is read.** On the 9
  demo tasks with false negatives that A's steps left open, it covered 6, holdout 6/6. On the same 9 tasks the
  borrowed operator (C's step 9, `lib_replace_d.py`) covered 5, holdout 5/7.
- The **label-shuffled placebo** (`host_refit_placebo.py`: the same search, constants read from probes whose labels
  are permuted) covered 0 and attempted 0.
- The mask operator was **designed after** the borrowed fixes showed that the missing operation was a mask, and on
  tasks whose holdout outcomes were then seen. Nine demo tasks is a small sample. **KMIN = 4 and the three-value limit were set after seeing the demo masks**:
  they are demo-tuned parameters, not blind ones. **The demo result is motivation, not evidence.**
- **The placebo's limit.** It removes the label evidence, but where a masked field is shared by all probes of a stage,
  the real and the shuffled reading can agree. So a placebo cover is informative, and a placebo zero is a weaker
  control than it looks. The placebo is one permutation per task, used as it is and never resampled, so D4 is noisy at
  small counts.
H-M-19 (label decomposition) is already tested by C's step 9; D reuses that operator only as the borrowed arm.

## D.2 Pools
D uses a pair **only if it is drawn after D's merge commit**; pools 1 to 10 are never used for D, not even
descriptively (9 and 10 are B and C's). The key holder records D's freeze sha, the
merge commit and the pair's drawing commitments with a hash stamp, and that the draw came after the merge. The pair
runs rev 2.1 steps 1 to 5 and A steps 6 and 7 first, under their rules. The contamination rule of rev 2.1 §6 applies.

## D.3 Frozen code (sha256; checked in the same record as rev 2.1 and A)
- `open_anatomy.py` `5463418c5044390007c0a60d3c75232486a1626074c41645270a156293182cab`
- `lib_replace_d.py` `361b093ddfe6ce46bf128c5f98f4ced21dce6e50afc82cc8217ba086a7e33ea6` (C.3's sha)
- `host_refit.py` `f2b2c1cc87dfe503a1e86821e79ede177443f830b8526dbc688593b045dd0f33` (imports `cross_donor.py`,
  `lib_replace.py`, `lib_replace_d.py`, `library.py`, `two_edit.py` at the A.3 / rev 2.1 / C.3 shas)
- `host_refit_mask.py` `2e61381f297c81bef2f7d585ca42ff9eee92cecc5253811a05719c0105505afe` (imports `host_refit.py`; KMIN 4)
- `host_refit_placebo.py` `bc247d707dab5d1753286ebae0dda6850caf255a06505f353afb67d82aa2e8b3` (imports both; seed
  20261130, keyed by task id)
All self-tests pass under `python3 -B` and `python3 -I -B`.

## D.4 Steps (after A step 7; same stripped copy, jail, `env -i python3 -B <script>` from the script directory, site check of A3)
- **D1.** `open_anatomy.py --pool P --open-from lib_replace_t_P.json --out anatomy_t_P.json`.
- **D2 (borrowed arm).** `lib_replace_d.py run --pool P --open-from lib_replace_t_P.json --out lib_replace_d_P.json`.
- **D3 (host arm).** `host_refit_mask.py run --pool P --anatomy anatomy_t_P.json --out host_mask_P.json`.
- **D4 (placebo).** `host_refit_placebo.py run --pool P --anatomy anatomy_t_P.json --out host_placebo_P.json`.
- **D5 (descriptive).** `host_refit.py run --pool P --anatomy anatomy_t_P.json --out host_const_P.json`.
Fresh `--out` paths, checked as in A.4.4. Before the run the key holder's record lists the script directory (frozen
scripts only), the A3 site check and D's final freeze sha; after it, the sha256 of `lib_replace_t_P.json`,
`anatomy_t_P.json` and every output (`lib_replace_d_P.json`, `host_mask_P.json`, `host_placebo_P.json`,
`host_const_P.json`), as in C.
D2 to D5 may be split by task into disjoint shards; shards are merged by concatenating their `tasks` maps.

## D.5 The comparison set and what is released (totals only, per pool and pooled; pooled = tasks of both pools)
**F** = the tasks of `anatomy_t_P.json` with at least one false negative (exactly the tasks D3, D4 and D5 run on).
**D2 restricted to F** = the rows of `lib_replace_d_P.json` whose task ids are in F. Released:
- |F|, per pool and pooled, beside every reading;
- for each arm on F (D2 restricted to F, D3, D4, D5): `tasks`, attempted (not abstained; for D2, every task),
  `train`, `all`, holdout pass rate (`all`/`train`);
- the paired counts between D3 and D2, over all |F| tasks: covered by both, by D3 only, by D2 only, by neither;
- D1 totals: tasks; only false negatives; only false positives; both; any confusion;
- the sha256 of each output, kept in custody. No per-task row, atom or fix text.

## D.6 Predictions and readings (secondary; not part of the rev 2.1, A, B or C verdicts)
- **Prediction:** D3 covers at least 3 pooled at a holdout pass rate of at least 0.7; D4 covers at most 1; D3 covers at
  least as many tasks of F as D2.
- **D3 replicates (H-M-21, host knowledge suffices for these gaps):** D3 `all` >= 3 pooled, its holdout pass rate
  >= 0.7, and D4 `all` <= D3 `all` / 3.
- **D3 does not replicate:** D3 `train` >= 3 and its holdout pass rate < 0.5, or D4 `all` >= D3 `all` with D3 `all`
  >= 1.
- **Inconclusive** otherwise, including D3 `train` < 3. At 3 fixes, 0.7 means 3 of 3.
- **Host versus borrowed (descriptive):** "host-only matches borrowing" if D3 `all` >= D2 `all` on F and D3's
  holdout pass rate >= D2's; "borrowing adds" if D2 only >= 2 and D2 only > D3 only. No significance claim.
- **Floor:** if pooled |F| < 8, every D reading is Inconclusive (no replicate and no non-replicate).
- **Multiplicity:** all readings are reported in one table, whatever their outcome; none is selected afterwards; no
  family-wise claim. An Inconclusive reading is final for D; a further pair needs a new amendment, never a rerun.

## D.7 What it would and would not mean
Replicating: for a stage that changes a field's width or a length constant, the engine can repair its own rule from
its own atom and labelled probes, with no external knowledge, and abstention keeps the holdout rate high. A placebo cover would be informative (the shared-field case of D.1); a
placebo zero alone is a weak control. It is not
the discovery of a new kind of relation (the form is the host's), and it changes neither E-CUM nor any frozen arm.
