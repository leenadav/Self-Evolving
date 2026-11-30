# Amendment A to PREREG_LIBRARY_SEALED: one-atom replacement as a third secondary operator (math lane, M12)

**A3, CF-cleared wording** (A3 changes only the interpreter invocation of A.4 and A.4b and adds the site check, with no code change and no change to any reading; A2 was 4891d75f…324f, merged in #302. Pools 7 and 8 were drawn at 11:19:24Z under A2, after A2's freeze and before A3. A3 changes nothing about the draw, and no A step (6 or 7) has run on them before A3 merges. A2 applied the CF's four fixes and the PI's pool ruling to A1 ac752f3b…, with no code change; A1 added step 7, templated replacement, to A0 743c2702…) (30 Nov 2026). It is frozen by hash after the CF review and before any step 6 or 7
is run on a pool. It amends `PREREG_LIBRARY_SEALED.md` rev 2.1 (sha d185e7bd…7e65) by adding one step and one readout. It
changes **nothing** in rev 2.1: not the primary (sections 2 steps 1 to 4, 4 and 5), not the rev-2 secondaries
(step 5, section 7), not their floors or wording.

## A.1 Why, and what the demo shows (motivation only)
`RESULTS_LIB_REPLACE.md`: replacing one atom of one rule by a library atom covers 8 of the 33 demo tasks that the
whole ladder left open, with holdout 8/10. The operator reads no leaked rule. Every replacement atom comes from the
engines of other chains. But the operator was designed after an inspection of the leaked rules: the host already
holds 58 of the 66 hidden atoms, and one atom per rule is too strict. Four of the 8 covers use one borrowed
length-with-flag atom. **The demo gain is motivation, not evidence.** Only fresh pools test it.

## A.2 Pools
Pools 5 and 6 were already drawn when A was frozen, under commitments d71ac1d1 and eaa39fe3, and the rev 2.1 run on them
is in progress. **A therefore applies only to the next fresh pair, pools 7 and 8.** The key holder draws them after A
is frozen and runs rev 2.1 steps 1 to 5 on them first. Before the run, the key holder records the freeze sha of A
and the drawing commitments of pools 7 and 8, with a hash stamp, and confirms that the draw came after the freeze.
**Pools 5 and 6 are never used for A, not even descriptively.** The contamination rule of rev 2.1 §6 applies to pools
7 and 8.

## A.3 Frozen code (sha256; checked by the key holder before the run, in the same record as the rev 2.1 checks)
- `lib_replace.py` `76c300fef6ec87c94349177d5e8d9877ef9dbd6e7946a77fc1fabbeed4273640`
- `lib_lift.py` `8e22f85d20780fb5af71fd4fe11a1f90ed9411a11d888e253eaae0e5fa4cfbe1` (imported for the
  frequency order only)
- `open_after.py` `01a4a117b876ebf7686869a02bb95aac17436ec63ea19a24251a405b23835469`
- step 7: `lib_replace_t.py` `a623397e7ac7229e9703f1d5e00c983e34cd68e1e91463a82486637a522fd7d1`. It imports `lib_replace.py`, `lib_lift.py`, `library.py` and `rule_induce4.py`
  `48695202f1a4068ae2794a3efc12f451be70897e3fb28a4953d543be9a3a1e43` (for its `relational` test only), which imports `rule_induce.py` `8b310e896bafa8c0b92e5be9f5becd01eb0c24f3db0c1b23c67d0149d2873425`, `rule_induce2.py` `72f29c3d362ab721ef896992a839c9b8806a1e305b669520b77dfbfff3913cb2` and
  `rule_induce3.py` `bedc7f0c1cb89b49f4fc0307ed250884a709f69b7ae8517474ce274567c7cba9`.
- These import `library.py`, `cross_donor.py`, `two_edit.py`, `t_adapter.py` and `t_space.py`, at the rev 2.1 shas.

## A.4 Step 6 (after rev 2.1 step 5, same stripped copy, same jail)
**Invocation (A3).** Every command in A.4 and A.4b runs as `env -i python3 -B <script> …` from the script directory,
which is the form the key holder uses for rev 2.1. `lib_replace.py` and `lib_replace_t.py` insert their own directory
into `sys.path` and also run under `-I` (checked: both self-tests pass under `python3 -I -B`). The libraries they
import do not insert it, so the script directory form is the one that is required. Before the run, the key holder
records the **site check**: no user site, no `usercustomize`, `sitecustomize` or `.pth` file, and a listing of the
script directory.

1. `env -i python3 -B open_after.py --in lib_lib_P.json --out open_P.json` gives the tasks still open after the rev 2.1
   ladder.
2. `env -i python3 -B lib_replace.py run --pool P --open-from open_P.json --out lib_replace_P.json`. The run may be
   split by task into disjoint shards, provided `run_task` is called unchanged. The shards are merged by
   concatenating their `tasks` maps.
3. Step 6 never changes steps 1 to 5 or their outputs.
4. **Fresh outputs.** The code overwrites its outputs without warning. The key holder therefore uses fresh `--out`
   paths, on a stripped copy with no `.log` file and no earlier result file. Before the run the key holder records
   that check. After the run the key holder records the sha256 of `open_P.json`, `lib_replace_P.json` and
   `lib_replace_t_P.json`.

## A.4b Step 7 (after step 6)
`env -i python3 -B lib_replace_t.py run --pool P --open-from lib_replace_P.json --out lib_replace_t_P.json`. It runs on the
tasks that `lib_replace_P.json` leaves uncovered. It borrows a relational form, re-instantiates its offsets with the
host atom's own offset first and the others in 0..15, and replaces one atom. The same shard and merge rule as step 6
applies. Known failure mode, kept frozen: a re-instantiation can be a tautology, which deletes an atom. On demo, that
case passed training and failed the holdout once.

## A.5 Released (totals only, per pool and pooled)
- the summaries of `lib_replace_P.json` and `lib_replace_t_P.json`: `tasks`, `train`, `all`, `holdout_pass_rate`, `capped` and `checks`;
- the concentration of A.7;
- the sha256 of each result file, kept in custody.

## A.6 Prediction and reading (labelled secondary; not part of the rev 2.1 verdict)
**Terms:**
- **covers** means `all`: the chosen fix passes training and the holdout.
- The **holdout pass rate** is `all / train`.
- The **denominator** is the step's own input, its summary `tasks`:
  - for step 6, the tasks open after the rev 2.1 ladder;
  - for step 7, the tasks step 6 does not cover by `all`. That includes tasks whose step-6 fix passed training and
    failed the holdout.

Step-7 rates are on a different denominator from step 6's and are never added to them.

- Demo: 8 of 33 (0.24). Holdout 8/10.
- **Prediction:** covers 0.05 to 0.35 of its input tasks pooled.
- **Replicates:** it covers at least 0.08 of its input tasks pooled, at least 3 tasks, with a holdout pass rate of at
  least 0.7.
- **Does not replicate:** it covers below 0.03 pooled, or the holdout pass rate is below 0.5.
- **Inconclusive** otherwise, and also when fewer than 3 fixes pass training.

**Step 7** (`lib_replace_t.py`). Demo: 7 of 25 (0.28), holdout 7/8. All 7 use one form, a nibble relation.
- **Prediction:** covers 0.03 to 0.35 of its input tasks pooled.
- **Readings:** the same thresholds as step 6.
- **The concentration readout (A.7) is decisive for the reading.** If one family covers at least 80 %, the result
  is a single-primitive effect.

## A.7 Concentration
For each of steps 6 and 7 separately, the count runs over **covered tasks only** (`all` true). Each covered task's `fix` reads `rN.aM := <atom>`. For step 7 the atom is the **instantiated** atom, so a re-instantiated relation at different offsets falls in ONE family: the K-normalisation below does that. A fix whose text holds no atom text is classed by its text as written. Its family is `<atom>` with every integer literal replaced by
`K`, by `re.sub(r'\b\d+\b', 'K', text)`. Report the number of distinct exact atoms, the number of distinct families,
and the share of covered tasks in the most common family. If one family covers at least 80 % pooled, the result is
read as a **single-primitive effect** (on demo it would be the masked length field), not as a general replacement
mechanism.

## A.8 What it would and would not mean
Replicates: a stage that makes one atom too strict is repaired by borrowing a looser atom from unrelated tasks, out
of sample. That gives M2's space constructor a replace operator beside append. It changes neither E-CUM nor any
frozen arm.
