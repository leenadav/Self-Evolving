# Amendment B to PREREG_LIBRARY_SEALED: similarity order for one-atom replacement, confirmatory (math lane, M12)

**B1, CF-cleared wording** (B1 applies the CF's six fixes to B0 fb6c2385…: a seeded random-order control, step 8b, with its own frozen script; pairing by same fix; censoring; the pooling rule; the custody record; the weak demo prior) (30 Nov 2026). It is frozen by hash after the CF review, merged to `main`, and only then
is a fresh pool drawn for it. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) and sits after
Amendment A (A3 sha 1b313569…078d). It adds **steps 8 and 8b** and one readout. It changes nothing in rev 2.1 or in A: not
their steps, floors, denominators, readings or outputs.

## B.1 Why (motivation only)
`RESULTS_LIB_REPLACE_SIM.md` (exploratory, its prereg was pushed after launch): the candidate set of `lib_replace.py`
(every site x every library atom) ordered jointly by the similarity between the host atom at the site and the library
atom, instead of library frequency first. On the 33 demo tasks open after the ladder, both orders fit 10 tasks in
training. On those 10, log2(checks of lib_replace / checks of lib_replace_sim) is, sorted:
1.21, 2.22, 2.95, 3.34, 3.82, 4.16, 4.20, 4.25, 7.17, 8.84 (median 3.99). Coverage 9 vs 8, holdout 0.90 vs 0.80.
The order was designed after seeing where replacement's cost lies (`RESULTS_LIB_REPLACE_S.md`), and the demo prereg
(`PREREG_LIB_REPLACE_SIM.md`) was pushed after that run had launched. Ten demo pairs make the 3.99 median a weak
prior. No random-order control was run on demo before B was frozen. **The demo gain is motivation, not evidence.** Only a fresh pool tests it. This is a cost claim about an existing candidate set, not a
new source of fixes.

## B.2 Pools
B applies only to the **next fresh pair drawn after B is frozen and merged**. Pools 1 to 8 are never used for B, not
even descriptively (1 and 2 are seen, 3 and 4 are E-CUM supply, 5 and 6 are rev 2.1, 7 and 8 are A). The key holder
records the B freeze sha, the merge commit on `main`, and the drawing commitments of the new pair with a hash stamp,
and confirms that the draw came after the merge. The pair runs rev 2.1 steps 1 to 5 and A steps 6 and 7 first,
under their own rules. The contamination rule of rev 2.1 §6 applies.

## B.3 Frozen code (sha256; checked by the key holder in the same record as the rev 2.1 and A checks)
- step 8b (control): `lib_replace_rand.py` `9866785f90dd9213e55e9893917b912e855d501b9e6184180521f090478daa53`, run with its
  default seed **20261130**. Same candidate set, cap and scoring as `lib_replace.py`; the pairs (library frequency
  order x site order) are shuffled by `random.Random("20261130:<task id>")`, so a task's order does not depend on
  sharding. Same imports as step 8 except `cross_donor.py`.
- `lib_replace_sim.py` `93dc458edcff41da6ba29a008dc1950bcfb06dd2c719937fb7eb157989a120a6`. It imports
  `lib_replace.py` `76c300fe…3640`, `lib_lift.py` `8e22f85d…cfe1`, `library.py`, `cross_donor.py` and `two_edit.py`
  at the shas A.3 and rev 2.1 record, and `t_adapter.py` / `t_space.py` through them.

## B.4 Step 8 (after A step 7, same stripped copy, same jail, same invocation and site check as A.4)
`env -i python3 -B lib_replace_sim.py run --pool P --open-from open_P.json --out lib_replace_sim_P.json`, where
`open_P.json` is A step 6.1's output for the same pool, unchanged.
**Step 8b:** `env -i python3 -B lib_replace_rand.py run --pool P --open-from open_P.json --out lib_replace_rand_P.json`
(no `--seed` flag: the default 20261130 is the frozen seed).
The same shard and merge rule as A step 6. Fresh `--out` paths, checked as in A.4.4. Before the run the key holder's
record lists the script directory (frozen scripts only), the site check of A3, and B's final freeze sha. After the
run it records the sha256 of `open_P.json`, `lib_replace_P.json`, `lib_replace_t_P.json`, `lib_replace_sim_P.json`
and `lib_replace_rand_P.json`. Steps 8 and 8b never change steps 1 to 7 or their outputs.

## B.5 Released (totals only, per pool and pooled)
- the summaries of `lib_replace_sim_P.json` and `lib_replace_rand_P.json`: `tasks`, `train`, `all`,
  `holdout_pass_rate`, `capped`, `checks`;
- three **paired gains**, each over the tasks where both files have `train` true: g_sf = log2(checks_6 / checks_8)
  (similarity vs frequency), g_sr = log2(checks_8b / checks_8) (similarity vs random) and g_rf = log2(checks_6 /
  checks_8b) (random vs frequency). For each: the count `n_pair`, and the median, minimum and maximum;
- for g_sf and g_sr also: `n_pair_same_fix` (pairs whose two `fix` strings are equal; a count, no text), the median
  over those pairs, and the median over the pairs where both `all` are true;
- **censoring**, per pair of files and per direction: the count of tasks with `train` true in exactly one file.
  The candidate sets are equal, so this can only come from the CAP;
- the sha256 of each result file, kept in custody.
**Pooled** means the pairs of both pools concatenated, then the median taken.
No per-task row, atom or fix text is released.

## B.6 Prediction and reading (secondary; not part of the rev 2.1 or A verdicts)
- **g is the cost to the FIRST training pass.** The two orders may find different fixes; the same-fix medians of
  B.5 show how much of g is the same fix found sooner.
- **Primary B quantities:** the pooled medians of g_sf and g_sr.
- **Prediction:** median g_sf between 1.5 and 6 bits; median g_sr at least 1 bit.
- **Replicates:** `n_pair` >= 5 for both, median g_sf >= 2.0 bits **and** median g_sr >= 1.0 bit.
- **Does not replicate:** `n_pair` >= 5 and median g_sf < 0.5 bits, or median g_sr < 0 bits.
- **Inconclusive** otherwise, including `n_pair` < 5 for either. An Inconclusive result on this pair is final for B:
  a further pair needs a new amendment, never a rerun under B.
- **If median g_rf >= 2.0 bits** (random alone is 2 bits cheaper than frequency), that is reported, and "similarity
  is a usable prior" is read as not supported unless g_sr also meets its threshold.
- **Censoring is conservative.** A task capped under one order and found under the other is the largest possible
  saving, and it leaves the pair; this biases the medians down. Its counts (B.5) are reported beside them.
- **Side readout, not decisive:** step 8's `all` and holdout pass rate beside step 6's, on the same denominator
  (`tasks` of `open_P.json`). A drop of step 8's holdout pass rate below 0.5 is reported as a warning: a cheaper
  order that finds worse fixes.
- If a step is capped on a task, that task is not in its pairs (train false); see censoring.

## B.7 What it would and would not mean
Replicates: for one-atom replacement, host-to-library similarity is a usable prior. Out of sample it reaches the first
training pass about 2 bits or more sooner than the frequency order, and at least 1 bit sooner than a random order, so M2's space constructor should order replacement candidates jointly by it. It says
nothing about coverage, about other operators, or about E-CUM, and it changes no frozen arm.
