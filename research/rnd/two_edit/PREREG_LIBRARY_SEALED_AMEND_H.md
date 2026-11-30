# Amendment H to PREREG_LIBRARY_SEALED: the host-only mask refit against an attempt-matched placebo (math lane)

**H0, DRAFT for CF review. Not frozen. The placebo's code sha waits for #344 to clear.** (30 Nov 2026.) It amends
`PREREG_LIBRARY_SEALED.md` rev 2.1 after Amendments A to G and addenda E-A1 and F-A1. It adds **steps H1 to H3**. It
changes nothing in rev 2.1 or in A to G.

## H.1 Why (motivation only)
- D1 on pools 11/12 (`RESULTS_LIBRARY_SEALED_AMEND_D.md`): the host-only mask refit D3 met D.6's thresholds (9 covered
  of 10 attempted among 26 tasks, holdout 0.90). But the label-shuffled placebo D4 **attempted 0**, so the control was
  uninformative. H-M-21 therefore reads "replicates by the D.6 thresholds; control uninformative".
- The baselines lane's **attempt-matched placebo** (#344, demo) keeps D3's form and its training-clean gate, but picks
  the site and the mask width at random among the training-clean choices ("BLIND"). On demo it attempts exactly D3's 6
  tasks and covers 4.85 of them, with a **wrong rate of 0.19**, against D3's 0. So the form plus the clean gate already
  do most of the covering. What the host reading adds on demo is a lower wrong rate, not more coverage. The SITE-ONLY
  placebo (random clean site, D3's width) equals D3 on demo, because each rule has one clean site.
- On demo, D3's 0 wrong is matched or beaten by 19 % of BLIND draws (p_le = 0.19), so 6 attempts cannot separate
  them. That demo result is motivation, not evidence.

## H.2 Pools
**Preferred: fold into G's pair** (CF to decide). H1 to H3 run on the same fresh pair as G, after G's steps, under
G.2's custody. **Otherwise** H uses the first pair drawn after G's pair, under the same custody rules as F.2 and G.2.
Either way: pools 1 to 12 and the pairs of D, E and F are never used. The order of the draw against the previous
releases, and the hash of the Theorist's fresh-pair predictions, are logged before the draw. The contamination rule
of rev 2.1 §6 applies.

## H.3 Frozen code (sha256; placeholders until the freeze, restated at H's merge commit)
- `hostrefit_placebo.py` (baselines, #344): **pinned only after #344 is CF-cleared and merged**. Current draft sha
  `f58cdaf93309015850a1e5956c5b63b3139f011172112de2751fef791daa2e0d` (#344 head f23185f6). H imports its `draw_task` and `cands` unchanged.
- `hostrefit_placebo_sealed.py` `3151e85b57a8f007dfc23280893fb6e3a5613ee2b781e5ccf9fa5961bc9063c9`: a wrapper that takes the inputs explicitly
  (`--anatomy`, `--d3`) and writes totals only. On demo it reproduces #344's numbers exactly: BLIND attempted 6.0,
  covered 4.85, wrong 1.15, wrong rate 0.19; SITE-ONLY 6, 6, 0.
- `open_anatomy.py` and `host_refit_mask.py` at D.3's shas.
The run mode is `env -i python3 -B <script>` from the script directory, plus the A3 site check, as in E.4.

## H.4 Steps (per pool P; on G's pair, after G2)
- **H1.** `open_anatomy.py --pool P --open-from two_edit_P.json --out anatomy_h_P.json`. The input set is the tasks
  open after step 2, the same M as G.
- **H2 (D3).** `host_refit_mask.py run --pool P --anatomy anatomy_h_P.json --out host_mask_h_P.json`.
- **H3 (placebo).** `hostrefit_placebo_sealed.py --pool P --anatomy anatomy_h_P.json --d3 host_mask_h_P.json --out
  placebo_h_P.json --draws 300`.
On a separate pair, H first runs step 2 (`two_edit.py`) under its rules.

## H.5 Release (totals only, per pool and pooled; pooled = sum over both pools, and draws pooled task-wise)
- |F_H| = tasks with at least one false negative.
- D3: attempted, covered, wrong, and wrong rate = wrong / attempted.
- BLIND and SITE-ONLY: attempted, covered and wrong (mean and 90 % range), the wrong rate, and p_le (the share of draws
  whose wrong count is ≤ D3's).
- The sha256 of each output. No per-task value.

## H.6 Predictions and readings (secondary; not part of any earlier verdict)
**The primary metric is the wrong rate at matched attempts, D3 against BLIND. Coverage is secondary.**
- **Matched** means the BLIND mean attempted is within ±1 of D3's attempted, pooled. If the two are not matched, the
  reading is "control not attempt-matched": no comparison of rates is read, and the numbers are released.
- **Supports** (the host reading lowers wrong refits): matched, D3 attempted ≥ 8 pooled, BLIND wrong rate − D3 wrong
  rate ≥ 0.10, **and** p_le ≤ 0.10.
- **Does not support:** matched, D3 attempted ≥ 8, and D3 wrong rate ≥ BLIND wrong rate.
- **Inconclusive** otherwise, including D3 attempted < 8. Inconclusive is final for H.
- **Coverage, secondary:** D3 covered against the BLIND covered mean, reported side by side. "D3 covers more" is
  claimed only if D3 covered is above the BLIND 90 % range.
- **SITE-ONLY, descriptive:** it tests whether the host's site location matters, beyond the width.
- **Power limit, accepted knowingly.** With the demo's wrong rate of 0.19 and 10 attempts, a placebo draw has 0 wrong
  with probability about 0.12. So even D3 at 0 wrong reaches p_le ≤ 0.10 only if the fresh BLIND wrong rate is at
  least as high as on demo. Inconclusive is the likeliest single outcome.
- The Theorist's numeric predictions for the fresh pair are committed by hash before the draw. The demo numbers above
  are priors.
- **Multiplicity:** one table, no selection afterwards, no rerun. H's reading of H-M-21 replaces neither D1's reading
  nor its wording.

## H.7 What it would and would not mean
Supports: the host's own reading of the mask width (and of the site) prevents wrong refits that the form and the
clean gate alone would make. That is the part of H-M-21 a placebo can test. It does not show that the host refit
covers more than a blind refit. It changes neither E-CUM nor any frozen arm.
