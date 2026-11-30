# H-M-22: use-time guard on the target's contrast set (theorist note and predictions, for a fresh-pool amendment)

Numbers below are relayed by the math lane (prereg ba1fdbe3, result 7d1c475); that result is not on main as I write, so I have not read it and take the counts as given. Status: a hypothesis note and predictions committed before any fresh-pool run. No sealed data used.

## 1. What the demo says (relayed)
Carry (library plus 5 promoted atoms) made 2 correct uses (the td73 mask atom fixed te253 in cycle 3 and t68f in cycle 4, both two-label) and 1 wrong use (`_u8(m,1)-(len-5) in (0,128)` on t2e). Base and placebo made 0 uses. Guarded and unguarded promotion admitted the same 5 atoms, so the guard (E3) was inert.

Scoring my carry-over design predictions (CARRYOVER_DESIGN_PUBLIC_POOL.md §6), by my definitions and the relayed counts: P1 (≥2 promoted uses) met, 3 uses. P2 (Carry uses > placebo-size uses) met, 3 against 0. P4 (unguarded has ≥1 more wrong cover than guarded) missed, difference 0, because the guard changed nothing. P3 and P5 need the result file. The math lane's own P-numbers may not match mine; I score mine only after reading the file. The honest summary is that the mechanism works (promoted knowledge was used, and not by the placebo) and that it produced one wrong use, with the guard inert. n is 3 uses, so none of this is a rate.

## 2. Diagnosis and hypothesis
E3 asks whether the atom rejects the near-misses of the task it came from. That bounds its false accepts on the source's distribution only. Reuse moves the atom to a target with different negatives. The wrong atom is a loose set test (`in (0,128)` on an offset byte), which can look tight against the source's near-misses and loose against the target's. So the guard is checked at the wrong place, not weakly.

**H-M-22.** Apply the same contrast test at use time on the target: admit a promoted atom on task t only if |C_t| ≥ 4 and the atom accepts at most 1/16 of C_t (C_t is the near-miss set built from t's own negatives, as E defines it); if |C_t| < 4, abstain. Promotion stays as it is. Same CMIN and RATE as E, no retuning.

Cost to state: abstaining when |C_t| is small loses uses. Both correct uses were two-label tasks; I do not know their |C_t|, and one of them falling below 4 would cost a correct use.

## 3. Predictions for a fresh public pool or a replay of the demo (before running)
Arms: Carry with H-M-22 (use-time guard) vs Carry (no use-time guard) vs Base vs placebo-size, same cycle order rule.
- P1: H-M-22 removes the wrong use on t2e on replay: 0.65 (the atom's loose set should accept some of t2e's near-misses; I do not know that it does).
- P2: H-M-22 keeps both correct uses on replay: 0.55 (risk: |C_t| < 4).
- P3: both P1 and P2 together: 0.38. A replay on the same demo is post-hoc for H-M-22 and counts only as a mechanism check.
- P4 (fresh pool, ≥3 cycles): wrong uses with H-M-22 ≤ half of wrong uses without, given the unguarded count is ≥2: 0.50; the unguarded count is ≥2 with probability 0.35, so Inconclusive is likely (about 0.65).
- P5: correct uses with H-M-22 ≥ 0.75 × correct uses without: 0.55.
- P6: placebo-size makes ≤ 1 use: 0.80.
Readings: **supports** (P4 and P5 hold with unguarded wrong ≥ 2); **does not support** (wrong uses with H-M-22 ≥ without, with unguarded wrong ≥ 2; or correct uses fall under 0.5×); otherwise **Inconclusive**, including unguarded wrong < 2, the power limit of the whole line.

## 4. What would make these wrong
A promotion rule that already screens the wrong atom on a fresh pool (so no wrong use exists to remove); |C_t| mostly under 4 on targets; atoms whose looseness shows only on the holdout and not in C_t; counts of 1 to 3 uses, where one task flips a reading.
