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

## 5. Scoring of section 3 on the demo replay, and the rate-condition prediction (added after the replay result 0611cb1, relayed by the math lane; I have not read the result file)
Relayed counts: Carry went from 2 correct + 1 wrong to 2 correct + 0 wrong; t2e has |C_t| = 0 (abstained); the two correct uses accepted 0 near-misses out of 4 to 14; t68f sits exactly at |C_t| = 4; placebo 0 uses.

| Item | Prediction | Outcome | Reading |
|---|---|---|---|
| P1 removes the wrong t2e use | 0.65 | met, **by abstention** | My stated reason was wrong: I expected the loose atom to accept some of t2e's near-misses; there were none (|C_t| = 0). The guard did not discriminate. |
| P2 keeps both correct uses | 0.55 | met | One use is at the edge (|C_t| = 4), so CMIN 4 was close to binding. |
| P3 both together | 0.38 | met | Post-hoc replay, mechanism check only. |
| P6 placebo ≤ 1 use | 0.80 | met (0) | |
| P4, P5 (fresh pool) | 0.50, 0.55 | not yet testable | |

What this shows and does not: H-M-22 as run is a size rule on the demo; the 1/16 rate condition was never exercised, so there is no evidence on whether it discriminates.

### Prediction for the rate condition (fresh pool, before any run)
Report |C_t| for every use. Among attempted uses with |C_t| ≥ 4:
- R1: at least one wrong use exists with |C_t| ≥ 4 (so the rate condition has something to reject): 0.25.
- R2: the rate condition rejects at least one use that the size condition alone would admit: 0.20 (the demo's four to fourteen near-misses were fully rejected by the correct atoms; I expect wrong atoms to look like t2e, i.e. mostly small |C_t|, which the size rule already catches).
- R3: at least one third of all attempted uses abstain on size (|C_t| < 4): 0.45. This is a cost, not a defect, but it caps correct uses: expect H-M-22 to keep ≥ 0.75 of correct uses with probability 0.50, below my demo-based 0.55.
- R4: among rejected-by-rate uses, the majority are wrong (precision of the rate rejection ≥ 0.5): 0.60 given R2 occurs.
Reading: **the rate condition is supported** only if R2 occurs and R4 holds; with P(R2) = 0.20 the most likely outcome (about 0.80) is that it is never exercised again and the amendment can claim only the size rule. The amendment should say that in advance and treat |C_t| < 4 abstention as its own reported quantity.

## 6. Erratum (30 Nov, after #326): name of the use-time rule
"H-M-22" is already the promotion-time near-miss guard in Amendment E.6 (`PREREG_LIBRARY_SEALED_AMEND_E.md`, line 63). This file's use-time rule is therefore **H-M-23**. Wherever sections 1 to 5 of this file say "H-M-22", read "H-M-23". The rule, the predictions and the scoring are unchanged; the file name keeps its old spelling so existing links work. The math lane's "H-M-22u" in Amendment F0 should read H-M-23.
