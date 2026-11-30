# Results: attempt-matched placebo for the host-refit operator (demo pool; independently agent-authored, not human-authored)

Plan `PLAN_HOSTREFIT_PLACEBO.md` (commit 587bdf8, before any run). Code `hostrefit_placebo.py`. Demo pool only (seen data), no library, no sealed pool; frozen M12 scripts imported unchanged.
300 draws per task, seed `Random("20261130:<tid>:<draw>:<mode>")`, run as `env -i /usr/local/bin/python3 -B`. **One fix after the first launch:** the first run crashed (a constant atom whose values are bytes) before producing any output; the candidate filter now skips non-integer atoms. No result was seen before the fix.
**Deviation:** the plan's WIDTH-ONLY-BLIND sub-placebo was not re-run here; its exact expectation is in `claims_baseline` (PR #343: 5.44 of 6 covers expected, 3.44 of 4 mask tasks), cited instead.

| Arm (demo, 9 tasks with false negatives) | Attempted (mean, 90% range) | Covered | Wrong | Wrong rate |
|---|---|---|---|---|
| **D3** (the operator, frozen) | 6 | 6 | 0 | 0.00 |
| **BLIND** placebo: random clean site and width (the plan's main placebo) | **6.0** [6, 6] | 4.85 [4, 6] | **1.15** [0, 2] | **0.19** |
| SITE-ONLY-BLIND: random clean site, the operator's width | 6.0 [6, 6] | 6.0 [6, 6] | 0.0 [0, 0] | 0.00 |
| D4 label-shuffled (frozen, for reference) | 0 | 0 | 0 | n/a |

Per-task probabilities, BLIND: t3ec6f18d1272, t614b4cf4bb72, td73e9e529efc, te253fe94fe1b cover with probability 1.0; t68f9f1e7cf22 covers 0.39 and is wrong 0.61; tef9af5901a65 covers 0.46 and is wrong 0.54. The other 3 tasks abstain in every draw.

Rule from the plan: BLIND **attempts at D3's rate** (6.0, the same 6 tasks). It does **not match** D3 (covers 4.85 >= 0.8 x 6 holds, but wrong rate 0.19 > 0.1) and does **not separate** (wrong rate < 0.25, covers > 3). **Intermediate**, stated as such.

Readings
1. **The attempt-matched control is now informative.** Unlike D4 (0 attempts), a placebo that keeps the form and the clean gate attempts all 6 of D3's tasks and covers 4.85 of them. So the form plus the cleanliness gate, with no host-located atom and no width reading, already does about 80 percent of D3's covering on the demo. A later amendment that reads "placebo covers well below the operator" needs this as the matched reference, and D's own D4 reading (D4 `all` <= D3 `all` / 3) was easy to meet for the wrong reason.
2. **What the operator's host reading adds on the demo is mainly the wrong-cover rate, not coverage:** 0 wrong against about 1.15 wrong per 6 attempts for the blind placebo, concentrated on two tasks (t68f9f1e7cf22, tef9af5901a65) where several widths are training-clean and only some pass the holdout (consistent with the #343 width table).
3. **Site location adds nothing on the demo:** with the operator's width and a random clean site the result is identical to D3 (6 covers, 0 wrong), because each label's rule has exactly one training-clean atom. The blocking-atom location is untested here.
4. For any later host-refit amendment: report the BLIND placebo's attempted, covered and wrong beside D3's (not only `all`), and read "the operator beats the placebo" through the wrong rate (0 against 0.19 on demo; with 6 attempts a difference of 1.15 wrong is about one task).
5. Limits: demo pool, 6 attempted tasks; draws estimate an expectation over the random choice; the operator was designed after seeing the borrowed masks; this is a demo reference level, not a reading of D.
