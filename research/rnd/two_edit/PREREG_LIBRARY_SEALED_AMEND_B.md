# Amendment B to PREREG_LIBRARY_SEALED: similarity order for one-atom replacement, confirmatory (math lane, M12)

**B0, draft for CF review** (30 Nov 2026). It is frozen by hash after the CF review, merged to `main`, and only then
is a fresh pool drawn for it. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) and sits after
Amendment A (A3 sha 1b313569…078d). It adds **step 8** and one readout. It changes nothing in rev 2.1 or in A: not
their steps, floors, denominators, readings or outputs.

## B.1 Why (motivation only)
`RESULTS_LIB_REPLACE_SIM.md` (exploratory, its prereg was pushed after launch): the candidate set of `lib_replace.py`
(every site x every library atom) ordered jointly by the similarity between the host atom at the site and the library
atom, instead of library frequency first. On the 33 demo tasks open after the ladder, both orders fit 10 tasks in
training. On those 10, log2(checks of lib_replace / checks of lib_replace_sim) is, sorted:
1.21, 2.22, 2.95, 3.34, 3.82, 4.16, 4.20, 4.25, 7.17, 8.84 (median 3.99). Coverage 9 vs 8, holdout 0.90 vs 0.80.
The order was designed after seeing where replacement's cost lies (`RESULTS_LIB_REPLACE_S.md`). **The demo gain is
motivation, not evidence.** Only a fresh pool tests it. This is a cost claim about an existing candidate set, not a
new source of fixes.

## B.2 Pools
B applies only to the **next fresh pair drawn after B is frozen and merged**. Pools 1 to 8 are never used for B, not
even descriptively (1 and 2 are seen, 3 and 4 are E-CUM supply, 5 and 6 are rev 2.1, 7 and 8 are A). The key holder
records the B freeze sha, the merge commit on `main`, and the drawing commitments of the new pair with a hash stamp,
and confirms that the draw came after the merge. The pair runs rev 2.1 steps 1 to 5 and A steps 6 and 7 first,
under their own rules. The contamination rule of rev 2.1 §6 applies.

## B.3 Frozen code (sha256; checked by the key holder in the same record as the rev 2.1 and A checks)
- `lib_replace_sim.py` `93dc458edcff41da6ba29a008dc1950bcfb06dd2c719937fb7eb157989a120a6`. It imports
  `lib_replace.py` `76c300fe…3640`, `lib_lift.py` `8e22f85d…cfe1`, `library.py`, `cross_donor.py` and `two_edit.py`
  at the shas A.3 and rev 2.1 record, and `t_adapter.py` / `t_space.py` through them.

## B.4 Step 8 (after A step 7, same stripped copy, same jail, same invocation and site check as A.4)
`env -i python3 -B lib_replace_sim.py run --pool P --open-from open_P.json --out lib_replace_sim_P.json`, where
`open_P.json` is A step 6.1's output for the same pool, unchanged. The same shard and merge rule as A step 6. Fresh
`--out` path, recorded as in A.4.4. After the run the key holder records the sha256 of `lib_replace_sim_P.json`.
Step 8 never changes steps 1 to 7 or their outputs.

## B.5 Released (totals only, per pool and pooled)
- the summary of `lib_replace_sim_P.json`: `tasks`, `train`, `all`, `holdout_pass_rate`, `capped`, `checks`;
- the **paired gain**: over the tasks where both `lib_replace_P.json` (A step 6) and `lib_replace_sim_P.json` have
  `train` true, the count `n_pair`, and the median, minimum and maximum of g = log2(checks_6 / checks_8);
- the count of tasks with `train` true in exactly one of the two files, per file;
- the sha256 of the result file, kept in custody.
No per-task row, atom or fix text is released.

## B.6 Prediction and reading (secondary; not part of the rev 2.1 or A verdicts)
- **Primary B quantity:** the pooled median paired gain g over `n_pair`.
- **Prediction:** median g between 1.5 and 6 bits.
- **Replicates:** `n_pair` >= 5 and median g >= 2.0 bits.
- **Does not replicate:** `n_pair` >= 5 and median g < 0.5 bits.
- **Inconclusive:** `n_pair` < 5, or median g in [0.5, 2.0).
- **Side readout, not decisive:** step 8's `all` and holdout pass rate beside step 6's, on the same denominator
  (`tasks` of `open_P.json`). A drop of step 8's holdout pass rate below 0.5 is reported as a warning: a cheaper
  order that finds worse fixes.
- If A step 6 is capped on a task, its checks there are CAP; such tasks are not in the pair (train false).

## B.7 What it would and would not mean
Replicates: for one-atom replacement, host-to-library similarity is a usable prior that saves about 2 bits or more of
search per fix out of sample, so M2's space constructor should order replacement candidates jointly by it. It says
nothing about coverage, about other operators, or about E-CUM, and it changes no frozen arm.
