# Amendment G: blind predictions for the fresh pair (ordered repair pipeline, steps G1 and G2) (theorist)

**Record.** Written before the key holder draws G's pair and before any G step runs, after Amendment G0 (#341, `PREREG_LIBRARY_SEALED_AMEND_G.md`, sha 8d8a8466) and the demo pipeline matrix (`RESULTS_PIPELINE_MATRIX.md`). Inputs: the demo matrix as quoted in G.1; the released totals of pools 5 to 12; my own scoring files. I read no sealed task and no G output. All numbers are pooled over the pair unless a per-pool phrase is used. M is the set of tasks of `two_edit_P.json` with neither `single_all` nor `two_all` true. Scored per item after the release in a later commit; priors from the demo are shrunk because the operators and orders were read off the demo.

## 1. The input set M
- |M| per pool: median 74, 90% interval 60 to 88 (open tasks after rev 2.1 step 2 were 75 and 74 on pools 11 and 12, and 74 and 74 on 7 and 8). Pooled |M|: median 148, 90% 120 to 175. P(pooled |M| < 40) = 0.00.
- Routing branches on M (share of |M|): false-negative only median 0.28 (90% 0.15 to 0.40); false-positive only 0.50 (0.35 to 0.65); mixed 0.18 (0.07 to 0.35). The demo had 0.25, 0.64 and 0.10. P(mixed share above the demo's 0.10) = 0.80: the D anatomy on pools 11 and 12 had 13 of 41 tasks with both confusion types (0.32), which is far above the demo.

## 2. Unconditional rate p per operator on M (each run first)
Demo p in brackets. The sealed fresh values are shrunk for operator design on the demo.

| Operator | Demo p | Median p | 90% interval |
|---|---|---|---|
| lib_replace_d | 0.69 | 0.45 | 0.20 to 0.70 |
| lib_lib | 0.33 | 0.30 | 0.18 to 0.42 |
| lib_replace_sim | 0.33 | 0.28 | 0.12 to 0.42 |
| lib_replace | 0.31 | 0.30 | 0.15 to 0.45 |
| library | 0.19 | 0.24 | 0.15 to 0.33 |
| lib_replace_t2 | 0.24 | 0.10 | 0.04 to 0.25 |
| host_refit_guard2 | 0.12 | 0.05 | 0.01 to 0.12 |
| lib_compose | 0.06 | 0.05 | 0.02 to 0.12 |
| contrastive_eq | 0.03 | 0.02 | 0.00 to 0.05 |

Reasons: library p is the rev 2.1 library coverage on the open set, 0.21 and 0.27 on pools 11/12. lib_replace is higher than its conditional sealed rate (0.28 to 0.36 of the residual) because the unconditional input also holds the tasks the library covers. lib_replace_t2 is the single-primitive step and covered 7 of 48 residual tasks on 11/12. Host refit covered 9 of 26 false-negative tasks, which is about 0.06 of M.
- **P(lib_replace_d p ≥ 0.4)** (G.6's "first general operator" line) **= 0.55.** P(p ≥ 0.69, the demo value) = 0.10. Its holdout pass rate (all/train) ≥ 0.9: 0.60.
- Union covered: share of |M| median 0.68 (90% 0.50 to 0.85). The demo was 58 of 67 = 0.87, in-sample.
- Wrong claims: any single operator with wrong/claimed above 0.1: 0.30.
- **Errored cells:** P(any operator has at least 1 errored cell) = 0.20; P(the same operator errors in both pools) = 0.08.

## 3. Orders and the G.6 readings
- Ladder (sealed order) covered share of |M|: median 0.60 (90% 0.42 to 0.80). Routed: median 0.60 (0.42 to 0.80).
- **ρ = routed CPU / ladder CPU:** median 0.50, 90% interval 0.30 to 0.80 (demo 0.44). P(ρ ≤ 0.6) = 0.70. P(ρ > 0.9) = 0.05.
- **Δ = routed covered − ladder covered:** median 0, 90% −4 to +4. P(Δ ≥ −1) = 0.75. P(Δ ≤ −3) = 0.08.
- Wrong claims: routed ≤ ladder + 1: 0.85. Routed ≥ ladder + 3: 0.03. Pooled routed wrong: median 2, 90% 0 to 6.
- p/c order: P(pc covers ≥ ladder covers − 1, at lower CPU than the ladder) = 0.70.
- **G.6 readings:** Supports 0.55; Does not support 0.08; Inconclusive 0.37 (nearly all of it is Δ ≤ −2 or ρ between 0.6 and 0.9, not |M| < 40). The measured order (in-sample reference) beats the routed order on CPU: 0.80.

## 4. Rank stability (descriptive)
- Spearman correlation of the fresh per-operator p/c ranking with the demo's: median 0.70, 90% 0.20 to 0.95. P(≥ 0.5) = 0.80. The costs differ by orders of magnitude (0.04 s to 68 s), so the ranking is mostly a cost ranking and should transfer; the p part is noisier.
- P(the top two by p/c are host_refit_guard2 and contrastive_eq in either order) = 0.55 (demo R6 top-two held).
- P(lib_replace_d is in the top four by p/c) = 0.80.
- P(the bottom operator by p/c is one of lib_compose, lib_replace_sim, lib_replace) = 0.85; P(it is lib_replace_sim) = 0.20 (demo R6 missed it).

## 5. What would make these wrong
A pair with a different generator mix (many tasks where only label-decomposed replacement works, or where none of the nine does); CPU timing noise that changes ρ by more than 0.1 (start-up time is included and penalises cheap operators); ties and one-task differences, which make Δ and the wrong difference noisy at |M| about 75; operators that error on a new pool shape (the 0.20 above).
