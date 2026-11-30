# Amendment E to PREREG_LIBRARY_SEALED: the near-miss guard for host refits (math lane, M14)

**E1, CF-cleared wording** (E1 applies the CF's four wording fixes to E0 41bedf6c…, with no code change: paired counts, rejections by reason, the power limit, the custody record) (30 Nov 2026). It is frozen by hash after the CF review and merged to `main` before its
pool pair is drawn. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) after Amendments A (A3
1b313569…), B (B1 0ab60d9e…), C (C1 39d2c5b0…) and D (D1 01654244…). It adds **steps E1 to E4**. It changes nothing
in rev 2.1 or in A to D.

## E.1 Why (motivation only)
Exploratory demo runs, each prereg pushed before launch (`RESULTS_HOST_REFIT_EXT.md`, `RESULTS_HOST_REFIT_GUARD*.md`;
M14 §5 and §6):
- The **unguarded** host refit (`host_refit_ext.py`: constant, mask, offset shift, enum extension) accepted 7 refits on
  the 9 demo false-negative tasks. 6 were right, and 1 was **wrong**: an offset shift onto a framing constant that
  passes training and fails the holdout.
- **Near-miss set C**: the training probes of other labels that pass every other atom of the rule. Each of the 11
  correct refits was checked against 4 to 16 near-misses and accepted none of them. The wrong refit had |C| = 0.
- The **guard** (`host_refit_guard2.py`: admit iff |C| >= 4 and the new atom accepts at most 1/16 of C) gives 6
  covered and 0 wrong. **That rule was read off these same tasks: post hoc, demo-tuned (CMIN 4, RATE 1/16).**
- The **random-contrast placebo** (same |C|, random other-label probes) rejects all 11 correct refits, because the
  correct atoms are framing atoms shared by all labels. It is a control for the *conditioning* on near-misses, not a
  lenient placebo.
One wrong refit on demo is a tiny sample. **The demo result is motivation, not evidence.**

## E.2 Pools
E uses a pair **only if it is drawn after E's merge commit**. Pools 1 to 12, and any pair used for D, are never
used for E, not even descriptively. The key holder records E's freeze sha, the merge commit and the drawing
commitments with a hash stamp, and confirms that the draw came after the merge. The pair runs rev 2.1 steps 1 to 5
and A steps 6 and 7 first, under their rules. The contamination rule of rev 2.1 §6 applies.

## E.3 Frozen code (sha256; checked in the same record as rev 2.1 and A)
- `open_anatomy.py` `5463418c5044390007c0a60d3c75232486a1626074c41645270a156293182cab`
- `host_refit.py` `f2b2c1cc87dfe503a1e86821e79ede177443f830b8526dbc688593b045dd0f33`, `host_refit_mask.py`
  `2e61381f297c81bef2f7d585ca42ff9eee92cecc5253811a05719c0105505afe` (D.3's shas)
- `host_refit_ext.py` `7e5448d8974802d3789e23c8f60297777cf0d6a9ccac53a4e256b966cdf4910d` (OMAX 32, SMAX 8, Good–Turing 0.05)
- `host_refit_guard.py` `3ab0d9b69aca1b8e070693517a5dee1f665eb69df4f253fd789d95e0ff3b089a` (imported for its run wrapper and log)
- `host_refit_guard2.py` `ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d` (CMIN 4, RATE 1/16, seed 20261130)
They import `cross_donor.py`, `lib_replace.py`, `lib_replace_d.py`, `library.py` and `two_edit.py` at the A.3, rev 2.1
and C.3 shas. No library is read. All self-tests pass under `python3 -B` and `python3 -I -B`.

## E.4 Steps (after A step 7; same stripped copy, jail, `env -i python3 -B <script>` from the script directory, site check of A3)
- **E1.** `open_anatomy.py --pool P --open-from lib_replace_t_P.json --out anatomy_e_P.json`.
- **E2 (unguarded).** `host_refit_ext.py run --pool P --anatomy anatomy_e_P.json --out refit_ext_P.json`.
- **E3 (guarded).** `host_refit_guard2.py run --pool P --anatomy anatomy_e_P.json --out refit_guard_P.json`.
- **E4 (placebo).** `host_refit_guard2.py run --placebo --pool P --anatomy anatomy_e_P.json --out refit_placebo_P.json`.
Fresh `--out` paths, checked as in A.4.4. Before the run the key holder's record lists the script directory (frozen
scripts only, `host_refit_guard.py` 3ab0d9b6 among them), the A3 site check and E's final freeze sha. After it, the record holds the sha256 of
`lib_replace_t_P.json`, `anatomy_e_P.json` and the three outputs. E2 to E4 may be split by task into disjoint shards,
merged by concatenating their `tasks` maps.

## E.5 Comparison set and release (totals only, per pool and pooled; pooled = tasks of both pools)
**F** = the tasks of `anatomy_e_P.json` with at least one false negative (exactly the tasks E2 to E4 run on). For each
arm on F the release gives:
- |F|, per pool and pooled, beside every reading;
- `tasks`, accepted (not abstained), `train`, `all`;
- **wrong** = tasks with `train` true and `all` false, and the **wrong-refit rate** = wrong / accepted;
- for E3 and E4, the number of refits rejected by the guard, split by reason: |C| < 4, and an accepted rate above
  1/16;
- **paired counts, E3 against E2.** The guard only rejects, so E3's accepted tasks are a subset of E2's. Released:
  E2's wrong refits that E3 rejects (wrong removed), E2's correct refits that E3 rejects (covers lost), and E3's
  wrong refits;
- the sha256 of each output, kept in custody. No per-task row, atom or fix text.

## E.6 Predictions and readings (secondary; not part of the rev 2.1 or A to D verdicts)
**The primary metric is the wrong-refit count and rate of E3 against E2** (H-M-22: the near-miss guard removes wrong
host refits at little cost in covers).
- The primary reading rests on the paired counts of E.5: wrong removed against covers lost.
- Prediction: E3 wrong-refit rate at most 0.1. E2 has at least 1 wrong refit. E3 keeps at least 75 % of E2's covers.
- **Replicates:** E2 wrong >= 2, E3 wrong <= floor(E2 wrong / 2), and E3 `all` >= 0.75 × E2 `all`.
- **Does not replicate:** E2 wrong >= 2 and E3 wrong >= E2 wrong; or E3 `all` < 0.5 × E2 `all` with E2 `all` >= 4
  (the guard costs too many covers).
- **Inconclusive** otherwise, including E2 wrong < 2 (nothing for the guard to remove) and pooled |F| < 8.
- **Power limit, accepted knowingly.** The demo had 1 wrong refit in 7 accepted. A pair may well give E2 wrong < 2,
  and then the reading is Inconclusive, which is final for E: the pair is spent. If pooled E2 accepted < 8, the
  release says so beside the reading.
- **E4, descriptive:** its accepted, `all` and wrong counts beside E3. On demo it accepted 0. A fresh E4 that keeps
  most of E3's covers would contradict the reading that the correct refits are framing atoms.
- **Multiplicity:** all readings are reported in one table, whatever their outcome. None is selected afterwards. No
  family-wise claim is made. An Inconclusive reading is final for E. A further pair needs a new amendment, never a
  rerun.

## E.7 What it would and would not mean
Replicating: a host refit should be admitted only on positive evidence that it restores the distinction the rest of
the rule leaves to it. That evidence is the exclusion of at least a few near-misses. It does not show that the guard
is optimal (CMIN and RATE are demo-tuned). It does not show that a refit without near-misses is wrong, only that it
is unidentified. It changes neither E-CUM nor any frozen arm.
