# Amendment C to PREREG_LIBRARY_SEALED: label-decomposed replacement and contrastive tightening (math lane, M12)

**C1, CF-cleared wording** (C1 applies the CF's six wording fixes to C0 be35a769…, with no code change: the pool rule, multiplicity, step 10's coverage readouts, H-M-20's minimum counts and overlap, the concentration order, the custody record) (30 Nov 2026). It is frozen by hash after the CF review and merged to `main` before the
pool it uses is drawn. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) after Amendment A (A3
1b313569…078d) and Amendment B (B1 0ab60d9e…, under review in #309). It adds **steps 9, 10 and 10b**. It changes
nothing in rev 2.1, A or B: not their steps, floors, denominators, readings or outputs.

## C.1 Why (motivation only)
Three exploratory demo runs, each prereg pushed before launch (`RESULTS_LIB_REPLACE_D.md`,
`RESULTS_CONTRASTIVE_APPEND.md`; M12 §4f, H-M-19 and H-M-20):
- **Label-decomposed replacement** covered 5 of the 18 tasks A's steps left open on demo (holdout 5/7): exactly the
  5 whose two labels share one blocking length atom. 4 of 5 use a masked length field. The operator was designed
  after a training-only diagnosis of those same tasks.
- **Contrastive tightening** (append the unique byte atom that separates a label's correct probes from its false
  positives; abstain otherwise) covered 2 of 4 attempted. Both equality atoms passed, both tightest ranges failed.
  The equality-only variant (`contrastive_append_eq.py`) was written after that holdout was seen; its demo run
  (2 attempted, 2 covered) is a sanity check on seen data, not evidence.
**The demo gains are motivation, not evidence.** The demo samples are tiny (5 covers, 4 attempts).

## C.2 Pools
C uses a pair **only if that pair is drawn after C's merge commit**. If B merges first and a pair is drawn before C
merges, C does not use it and waits for the next pair. The recommended course (the PI's decision) is to hold the
draw until B and C have both merged, so that one pair serves both; steps 8 and 8b do not read or change what steps 9
to 10b read. Pools 1 to 8 are never used
for C, not even descriptively. The key holder records C's freeze sha, the merge commit, the drawing commitments of
the pair with a hash stamp, and that the draw came after the merge. The pair runs rev 2.1 steps 1 to 5 and A steps 6
and 7 first, under their rules. The contamination rule of rev 2.1 §6 applies.

## C.3 Frozen code (sha256; checked by the key holder in the same record as rev 2.1, A and B)
- step 9: `lib_replace_d.py` `361b093ddfe6ce46bf128c5f98f4ced21dce6e50afc82cc8217ba086a7e33ea6` (imports
  `lib_replace.py`, `lib_lift.py`, `library.py`, `cross_donor.py`, `two_edit.py` at the A.3 / rev 2.1 shas)
- step 10: `open_anatomy.py` `5463418c5044390007c0a60d3c75232486a1626074c41645270a156293182cab`;
  `contrastive_append_eq.py` `5c3d3ab7f56ed91d989acf6b5fed39520bf663600014b58495cff8992a6c5047`, which imports
  `contrastive_append.py` `3baa44e4dd0ac139bfc993c4d215455499bf188e0a51e2dcaf225815e509c0cd`
- step 10b: `contrastive_append.py` (same sha)
All self-tests pass under `python3 -B` and `python3 -I -B`.

## C.4 Steps (after A step 7, and after B's steps if B runs on the same pair; same stripped copy, jail, invocation and site check as A3)
- **Step 9.** `env -i python3 -B lib_replace_d.py run --pool P --open-from lib_replace_t_P.json --out lib_replace_d_P.json`.
  It runs on the tasks `lib_replace_t_P.json` leaves uncovered (`all` false). Shards as in A step 6.
- **Step 10.** `env -i python3 -B open_anatomy.py --pool P --open-from lib_replace_d_P.json --out anatomy_P.json`, then
  `env -i python3 -B contrastive_append_eq.py run --pool P --anatomy anatomy_P.json --out contrastive_eq_P.json`.
  It reads only training probes to choose and abstains unless training identifies one atom per label.
- **Step 10b (comparison for H-M-20).** `env -i python3 -B contrastive_append.py run --pool P --anatomy anatomy_P.json --out contrastive_P.json`.
- Fresh `--out` paths and the records of A.4.4. Before the run the key holder's record lists the script directory
  (frozen scripts only), the A3 site check and C's final freeze sha. After the run it records the sha256 of
  `lib_replace_t_P.json` (the step-9 input) together with `lib_replace_d_P.json`, `anatomy_P.json`,
  `contrastive_eq_P.json` and `contrastive_P.json`. Steps 9 to 10b never
  change steps 1 to 8b or their outputs.

## C.5 Released (totals only, per pool and pooled; pooled = the tasks of both pools together)
- the summary of `lib_replace_d_P.json` (`tasks`, `train`, `all`, `holdout_pass_rate`, `capped`, `checks`), the count
  of its covers whose `fixes` hold two or more labels, and the A.7 concentration over its covers (family of each fix
  atom, K-normalised; a task with several fixes counts once, under the family of the fix whose label name sorts
  first);
- `anatomy_P.json` totals: tasks, tasks with only false positives, only false negatives, both, any confusion;
- the summaries of `contrastive_eq_P.json` and `contrastive_P.json` (`tasks`, `abstain`, `train`, `all`,
  `holdout_pass_rate`); for step 10b the count of attempted tasks whose fix holds a range atom, with how many of
  those pass the holdout;
- for step 10, the **coverage readouts** (no threshold): `open` = the number of tasks in `lib_replace_d_P.json` with
  `all` false (the tasks open after step 9), attempted / open and `all` / open;
- the sha256 of each result file, kept in custody. No per-task row, atom or fix text.

## C.6 Prediction and reading (secondary; not part of the rev 2.1, A or B verdicts)
**Step 9** (denominator: its `tasks`). Demo 5 of 18 (0.28), holdout 5/7.
- Prediction: covers 0.03 to 0.35 of its input pooled.
- Replicates: covers at least 0.08 pooled, at least 3 tasks, holdout pass rate at least 0.7, and at least half of the
  covers hold two or more labels (the decomposition did the work).
- Does not replicate: covers below 0.03 pooled, or holdout pass rate below 0.5.
- Inconclusive otherwise, or fewer than 3 fixes pass training. The concentration readout of A.7 applies: one family
  at 80 % or more is a single-primitive effect (on demo, the masked length field).

**Step 10** (rate = `all` / `train`; the attempted tasks all pass training by construction). This rate measures
reliability, not coverage; the coverage readouts of C.5 are reported beside it. At 3 attempted, a rate of at least
0.7 means 3 of 3. Demo (seen) 2 of 2.
- Prediction: at least 3 tasks attempted pooled, holdout pass rate at least 0.7.
- Replicates: at least 3 attempted pooled and holdout pass rate at least 0.7.
- Does not replicate: at least 3 attempted and holdout pass rate below 0.5.
- Inconclusive otherwise, including fewer than 3 attempted.

**Step 10b, H-M-20.** The range-atom rate is over step 10b's attempted tasks whose fix holds a range atom (C.5); the
equality rate is step 10's `all` / `train`. The sets can overlap: a task can be attempted in both steps, and it
counts in each set by its own step's fix. A reading other than Inconclusive needs **at least 3 range-atom fixes and at
least 3 step-10 fixes**, pooled. H-M-20 holds if the range-atom rate is lower than the equality rate; it fails if it
is at least as high; otherwise Inconclusive. Descriptive: no significance claim is made.

**Multiplicity.** B and C put five readings (steps 8, 8b, 9, 10, 10b) on one pair. All of them are reported in one
table, whatever their outcome, and none is selected afterwards. Each "replicates" is a separate reading; no
family-wise claim is made.

An Inconclusive reading is final for C; a further pair needs a new amendment, never a rerun.

## C.7 What it would and would not mean
Step 9 replicating: when a stage breaks several rules through one shared field, a per-label clean fix composes, so
M2's space constructor should search per label. Step 10 replicating: training can identify a stricter atom for a rule
that says its label too often, and abstention keeps the holdout rate up. Neither changes E-CUM or any frozen arm, and
neither is autonomous discovery of a new primitive: step 9 borrows atoms from other chains, and step 10 reads one
constant off the task's own probes.
