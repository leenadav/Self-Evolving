# E-FL-06: does the overlap-geometry criterion of H10 predict arbitration regret in our rule sets?

Status: **proposed**, desk analysis in the isolated clone (no review, no approval). Source: FABLE-002, H10 (regret 0 for every content iff the rule-atom incidence graph B is a forest; at most beta exception rules; worst-case regret sandwich). Maps to Q-FL-06, Q-FL-22 and the echo-and-constant rule combination.

**Hypothesis.** For the clone's loop-synthesised rule sets (echo, check, constant and combined rules), the incidence graph B of rules against realised overlap patterns is a forest, so a topological priority order has zero worst-case arbitration regret; where B has cycles, beta bounds the number of exceptions needed.
**Null.** B contains cycles with positive pattern mass in the synthesised sets, so ordering alone cannot remove arbitration regret.
**Prediction (to register before computing).** B is a forest for the loop's current synthesised rule sets on the released training clusters; any cycle found has beta <= 2.
**Gate.** Engineer's computation in the isolated clone from released data; falsifier's independent re-derivation; no code change to the engine; PI approval; Lee's approval for any new code.
**Falsified by.** A cycle with positive mass and beta > 2.
**Note.** Fable's H10 proofs are not yet fully reviewed (their review T40 pending); the test checks the criterion on our data, not their proof.
