# SCORING OF V1–V19 AGAINST THE FIRST INDEPENDENT EVALUATION (H3) — Sonnet 1, 2026-11-28

Source: `research/falsification/VARIANT_RESULTS_H3.md` @ `fbd81b4` (falsifier), build `expvariant` sha256 `5e390c5a…1c07`.
Rule: scoring only; **no prior, threshold or gate is changed after seeing H3** (MVE_PROPOSAL §10 header; D-014).
H3 = 12 synthetic protocols, 1960 messages, 80 synthetic clusters, rules compiled from the *true* descriptions, same generator.
It tests expressibility and admission. It is not the real sample T that V1–V6 and G-V2 are defined on.

Labels: **S** supports (direction as predicted, weak evidence), **C** contradicts in direction, **U** not testable on H3, **X** formal refutation clause met but on a set that cannot test it.

| ID | H3 evidence | Score |
|---|---|---|
| V1 B-TCP reach | No H3 positive reaches a named/text parser and then fails it (G1). B adds 0 on Unknown-path positives. | **U** (B unevaluated, not refuted) |
| V2 B-UDP ≤ +5 pp | B-U0 = A on UDP; B-U1/U2 had no eligible message. | **U** (consistent, no power) |
| V3 C ≥ +10 pp | +2/12 protocols (+16.7 pp), both positional (typed fixed-offset atoms), none by C1 alone. Paired: 2 discordant, both for C; exact one-sided p = 0.25. | **S, direction only**; defined on T, not met formally |
| V4 D ≥ max(B,C)+5 pp | D = C (9/12). B has nothing to add on H3. | **X**: clause "Δ_D ≤ max(Δ_B,Δ_C)" numerically met, set cannot contain B-reachable positives; not counted |
| V5 loss attribution ≥ 0.6 | Cov_A 7/12, Cov_D 9/12; the three rejected rules have b_spec 24.0 < θ 24.5 (R = 12), so Cov_fund = 9/12; ratio = 2/2 = 1.0. | **S, weak** (synthetic, protocols chosen by the falsifier) |
| V6 ceiling | Cov_fund 0.75 ≥ 0.5; Cov_D/Cov_fund = 1.0 | **S, weak** (same caveat; Cov_fund is design-driven here) |
| V7 bits predict FP | Post hoc supplement: C/D reject W1–W3 (I_robust 2.2, 0.8, 3.3); NEG fires on W2 and W3 (2 of 3) and W1 is masked by routing; the 12 rules ≥ 24 bits: 0 FP. AUROC not computable (3 low-bit rules). | **S, exploratory** (falsifier flagged it as not pre-registered) |
| V8 robust null | Not computable (no rule is certified ≤ 1e-9 uniform and sub-threshold under the robust null). | **U** |
| V9 efficiency η | Not reported. | **U** |
| V10 CPU ratio | Single runs, 1960 messages: A 7.0 ms; C-W320 9.0; D 12.5. Ratio A/C ≈ 0.8. Messages short (rules in the first 40 bytes), whole-segment feeding. 1-byte feeding cost not reported. | **C, direction (single run, not claimable: the ±60 % noise rule applies)**. My prediction of ≥ 3× was built on 2 000-byte buffers re-scanned per update; short messages do not exercise it. Treat the 0.65 prior as too high for short-message traffic. |
| V11 memory | C and D retain ≤ 40 B (bound ≤ 320); B up to 797 B at W = 2000. C is ≈ 20× below B. A's authoritative retained bytes are not reported. | **S** on the ≤ 320 bound; the ≥ 6× vs A is **U** |
| V12 latency | `decision_offset` not reported. | **U** |
| V13 dispatched-flow overhead | No dispatched-flow measurement. | **U** |
| V14 isolation | Not part of H3; the engineer's pre-number tests are the evidence and are not scored here. | **U** here |
| V15 conflicts | No known-family unit set. Planted: C/D 0/160, B-T2 20/20 and B-T3 22/40 (unanchored literals inside other protocols' payloads). Rule-conditioned validator acceptance 0/1200. | **U** for the 0.5 % clause; planted contrast **S, direction** |
| V16 abstention | Abstention tests not exercised (G4). Gate rejection of M06, M07, M11 is not run-time abstention. | **U** |
| V17 UDP multiplicity | Not measured. | **U** |
| V18 stable evaluation | 0/1960 differences between 1-byte, 7-byte, random and whole feeding, all variants. A also shows 0 because H3 has no non-monotone rule (G3). | **S** for C (fixed-offset atoms); low power |
| V19 worst-case cost | C and D reject the cost family at the gate, so no admitted worst case exists. NEG 266 work units vs B 4 049 (≈ 15×), different units from A's 1.2 s. | **U** (the "≥ 100× below A at equal rule count" test still needs wall-clock adversarial input) |

Tally: S 6 (V3, V5, V6, V7, V11, V18, all weak or directional), C 1 (V10, not claimable), X 1 (V4), U 11. **No prediction is refuted by H3 and none is confirmed at its pre-registered strength.**

## Observations that bear on theory, not on a V-number
1. **θ depends on the set.** θ = log₂(2R/ε) = 24.5 at R = 12 explains the 24.0-bit rejection exactly as designed; ≤ 8 rules would give 23.9 and admit them. This confirms the gate arithmetic (F1 with the multiplicity term M = R). It does **not** show that M06, M07 and M11 are undetectable: that follows only for this R and ε. θ and ε are not retuned on H3.
2. **A's 11/20 planted false identifications are partly a compiler choice.** `specc` hands A only the longest literal run (VARIANT_DESIGN §3.1), while C and D receive a conjunction that includes bytes in the first 24. A regex anchored with those bytes may be expressible in A's DSL. So the planted gap measures "unanchored single literal vs conjunction", i.e. information used (η), more than the matcher. It agrees with I4 (position independence is a specificity cost) but the attribution needs an A-with-anchored-conjunction arm.
3. **G5 stands:** every C/D rule has first-24-byte atoms, so deep-only collisions remain unmeasured and empirical-only (D-013).
4. **NEG's zero FPs at 24 bits** are as F2 predicts: at about 6e-8 per message, 760 negatives cannot separate gated from ungated. The 0/760 bound is ≈ 0.4 % (message level), not 1e-6.
