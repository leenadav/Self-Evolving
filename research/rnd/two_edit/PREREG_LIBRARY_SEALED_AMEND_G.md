# Amendment G to PREREG_LIBRARY_SEALED: the ordered repair pipeline, end to end (math lane, M15 §4)

**G0, DRAFT for CF review. Not frozen; do not merge before CF clearance.** (30 Nov 2026.) It amends
`PREREG_LIBRARY_SEALED.md` rev 2.1 after Amendments A to F and addenda E-A1 and F-A1. It adds **steps G1 and G2** and
an optional descriptive **step G0′**. It changes nothing in rev 2.1 or in A to F.

## G.1 Why (motivation only)
Demo, prereg pushed before the run (`RESULTS_PIPELINE_MATRIX.md`, #336 and #339):
- Each of 9 repair operators was run on each of the 67 tasks open after steps 1 and 2.
- M15's anatomy routing reached the same coverage as the sealed ladder order at 0.44 of its CPU. It covered 58
  against 57 and made 1 wrong claim against 2; one-task differences are noise.
- **Label-decomposed replacement (`lib_replace_d`) covers 46 of 67 when run first.** As the ladder's late step 9 it
  covered 5 of 18. M15's p/c table had measured every rate on the residual input of the steps before it, so the rates
  were conditional on order.

**The design rule this amendment adopts.** The Simon–Kadane order (descending p/c) is optimal for independent
operators only when p and c are each operator's **unconditional** success rate and cost on a **common input**. Rates
read off a ladder's residuals are conditional on the order and must not be used as its priors. G therefore measures
every operator on the same input set M. On demo, everything here is motivation, not evidence.

## G.2 Pools
G uses a pair **only if it is drawn after G's merge commit and after F's pair**. Pools 1 to 12, and the pairs of D, E
and F, are never used for G (G0′ is the one exception, if the CF allows it). The custody record follows E.2 and F.2.
That means the freeze sha, the merge commit, the drawing commitments, the draw order against F's release, and the hash
of the Theorist's fresh-pair predictions, committed before the draw. The pair runs rev 2.1 step 2 (`two_edit.py`)
first, under its rules. That step's output defines M. No other earlier step is needed. The contamination rule of
rev 2.1 §6 applies.

## G.3 Frozen code (sha256; placeholders until the freeze, restated at G's merge commit)
- `pipeline_matrix.py` `ab0af024934c3fb810e3168211a1e21875e19f630518eba7252d8c8e6b208c6b`. This differs from #336's
  33ec05a0 in one line: M also excludes `two_all`, so `two_edit_P.json` can serve as input. On demo, M is unchanged
  (67 tasks).
- `pipeline.py` `0f7b05fc9e658f0bfc321ba4b15644a7e239834df1801858b4c6ad73c5359bd3` (#336, unchanged).
- The 9 operators and `open_anatomy.py`, at the shas already frozen in rev 2.1 and A to E. They are imported unchanged.
Self-tests pass under `python3 -B` and `python3 -I -B`. The run mode is `env -i python3 -B <script>` from the script
directory, plus the A3 site check, as in E.4.

## G.4 Steps (per pool P)
- **G1.** `pipeline_matrix.py --pool P --open-from two_edit_P.json --out matrix_P.json --jobs 4`. M is the tasks of
  `two_edit_P.json` with none of `single_all` or `two_all` true. Each operator runs on each task of M as if it were
  first. That is about 70 minutes per pool on 4 cores (demo). It may be split by task into disjoint shards, merged by
  concatenating the `tasks` maps.
- **G2.** `pipeline.py --matrix matrix_P.json --out pipeline_P.json`, per pool. The pooled run takes the merged
  matrix of both pools.

## G.5 Release (totals only, per pool and pooled)
- |M|.
- Per operator: covers, train, wrong, errored cells, and mean CPU s per task. CPU is defined as in
  RESULTS_PIPELINE_MATRIX.md: the child CPU of the per-task subprocess, start-up included.
- Per order (ladder, pc, routed, measured): claimed, covered, wrong, total CPU, and the routing branch counts.
- The union covered.
- No per-task row, atom or fix text. The sha256 of each output goes in the custody record.

## G.6 Predictions and readings (secondary; not part of any earlier verdict)
The orders are those frozen in `pipeline.py`, which were read off the demo. **No order is changed after the run, and
`measured` is in-sample and a reference only.** The primary quantities, pooled, are:
- ρ = routed total CPU / ladder total CPU;
- Δ = routed covered − ladder covered;
- the wrong-claim difference.

- **Supports** (anatomy routing is cheaper at no loss): ρ ≤ 0.6, Δ ≥ −1, routed wrong ≤ ladder wrong + 1, and
  |M| pooled ≥ 40.
- **Does not support:** ρ > 0.9, or Δ ≤ −3, or routed wrong ≥ ladder wrong + 3.
- **Inconclusive** otherwise, including |M| pooled < 40. Inconclusive is final for G.
- **Unconditional rate of label-decomposed replacement**, descriptive: lib_replace_d's run-first p on M, pooled, with
  its holdout pass rate. Demo prior: 0.69 at 46/48. A rate of at least 0.4 would make it the first general operator
  after step 2, and that would be reported.
- **Rank stability**, descriptive: the Spearman correlation between the fresh per-operator p/c ranking and the demo's.
  The demo ranking was in-sample, so this measures transfer, not a test.
- The Theorist's numeric predictions for the fresh pair are committed by hash before the draw, labelled "committed at
  the draw, before any step ran". The demo numbers above are priors, not blind predictions.
- **Multiplicity:** one table, no selection afterwards, no rerun.

## G.7 Optional step G0′ (only if the CF rules it admissible)
The PI suggested measuring lib_replace_d's run-first rate early, on C's pools 9/10 (B and C's pair), by running
`pipeline_matrix.py --ops lib_replace_d --pool P --open-from two_edit_P.json --out g0_P.json` on each. It is
descriptive only, run after B and C's totals are released and audited, and reported as "pools 9/10, not
preregistered for B or C, descriptive". It changes no B or C reading. **Open question for the CF:** does running a
new operator on an already-read pair count as contamination under rev 2.1 §6? If it does, G0′ is dropped, and
G1 alone measures the rate.

## G.8 What it would and would not mean
Supports: on a fresh pool, routing by training anatomy halves the repair cost without losing coverage, with orders
fixed in advance. That is a statement about cost; it is not a new coverage claim. It does not show that the order is
optimal, since the orders were read off the demo. It changes neither E-CUM nor any frozen arm.
