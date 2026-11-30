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

## Which candidate type produced the wrong covers (CF request; from the `picks` field of `results/placebo_demo.json`, 300 BLIND draws)
The script was re-run once with a pick tally (same seeds; the aggregates and per-task probabilities are identical to the first run, checked key by key).
- **All 183 + 162 = 345 wrong covers are mask-form fixes at the host's own atom** (t68f9f1e7cf22: cobalt `r7.a4` and cedar `r6.a4`; tef9af5901a65: vale `r3.a4`). None is a `== v` / `in (...)` value-form fix, and none is at another atom.
  The value form is chosen only for t3ec6f18d1272 (300 of 300 correct); every other task's picks are masks.
- **The wrong covers come from too-narrow masks.** tef9af5901a65: the correct covers use widths 9 to 12 bits (`& 511`, `& 1023`, `& 2047`, `& 4095`); the wrong ones use 4 to 8 bits (`& 15`, `& 31`, `& 63`, `& 127`, `& 255`), which are training-clean but too permissive on the holdout.
  t68f9f1e7cf22: correct covers use widths 9 to 13 on both labels; the wrong ones have a narrow mask (`& 1` to `& 255`, 1 to 8 bits) on at least one label (cobalt or cedar), the other label often wide.
- **Why this does not contradict the #343 width table.** #343 forces **one width for all labels** (3 training-clean widths for t68f9f1e7cf22, all passing the holdout). The placebo here chooses the width **per label**, and after one label is fixed with a narrow mask the second label's search is on the edited engine, so more
  narrow widths remain clean. The per-label space is larger, and its narrow end is where the wrong covers sit. So "a random training-clean width carries little" (#343, same width for every label) and "a random per-label width gives wrong covers on 2 of 6 attempted tasks" (this PR) are statements about two different random spaces; neither says the operator's width rule is redundant in the per-label space.

Readings (rewritten from the table above)
1. **The attempt-matched control is now informative.** Unlike D4 (0 attempts), a placebo that keeps the form and the clean gate attempts all 6 of D3's tasks and covers 4.85 of them, so the form plus the cleanliness gate already does about 80 percent of D3's covering on the demo. D4's reading (placebo covers <= D3 / 3) was met only because D4 attempted nothing.
2. **What the operator's host reading adds on the demo is protection from too-narrow masks, not coverage and not the site.** D3 reads the width as the smallest number of trailing zero bits of the differences (>= 4), which is the true field width on these tasks (12 to 13 bits on t68f9f1e7cf22, 12 on tef9af5901a65); the blind placebo picks a narrow clean width in about 60 percent of draws on those two tasks (wrong rate 0.61 and 0.54).
   The wrong rate difference (0.19 against 0) rests on two tasks and about one task of difference with 6 attempts.
3. **Site location adds nothing on the demo:** with the operator's width and a random clean site the result is identical to D3 (6 covers, 0 wrong) because each label's rule has one training-clean atom; the blocking-atom location is untested here. The value-versus-mask form choice adds nothing either: no wrong cover came from a value form.
4. For any later host-refit amendment: report the BLIND placebo's attempted, covered and wrong beside D3's, and read "the operator beats the placebo" through the wrong rate (0 against 0.19 on demo) and the per-label width space.
5. Limits: demo pool, 6 attempted tasks; draws estimate an expectation over the random choice; the operator was designed after seeing the borrowed masks; this is a demo reference level, not a reading of D.

## Timing, as checkable file times (UTC, 30 Nov)
- Plan `PLAN_HOSTREFIT_PLACEBO.md`: written and committed 15:32:47 (commit 587bdf8) and pushed in the same command; file birth 15:32:47.4.
- `hostrefit_placebo.py`: first written 15:33:04.9 (after the push), first run started about 15:33:05 and crashed at once (a bytes-valued constant atom, no output); fixed at 15:33:12; the rerun produced `placebo_demo.json` at 15:35:39 and the results commit f23185f is 15:36:06.
  So the run began 17 seconds after the plan push; the 300 draws take about 2.5 minutes. The pick-tally rerun for this revision ran later (about 15:46 to 15:48) with identical aggregates.
