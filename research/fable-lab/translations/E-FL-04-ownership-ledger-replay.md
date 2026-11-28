# E-FL-04: does region ownership bound installed error in the L1 loop as H8 v2 predicts?

Status: **proposed** (no review, no approval). Source: FABLE-002, H8 v2 (E40: total installed error over T adversarial retries under ownership <= g ln(1+0.582T)/k in expectation, independent of the number of accepted capabilities). Maps to Q-FL-15, the theory lane's ledger point, Q-FL-22.

**Hypothesis.** If the loop's promoted rules own their tested region (disjoint regions, no re-claim of abstentions without a charged re-test), then on a synthetic stream total installed false-positive mass after T retries stays at most the H8 value g*v_T (for example k = 100, T = 1000: 0.0574 g), and does not grow with the number of promoted rules.
**Null.** The loop's accounting (e-process per rule, e-BH, re-entry budget delta*2^-k) lets installed error grow with the number of promotions or with retries faster than H8 allows.
**Prediction (to register before any run).** On falsifier-generated synthetic streams (never real held-out data), the empirical installed-error fraction over replayed retry sequences stays below g*v_T computed from the loop's own per-rule sample size k and retry count T, with the adversarial proposer of E40 as the worst case; values and attack set from the falsifier.
**Gate.** Falsifier-owned replay on the L1 clone with the verifier interface frozen; contract check applied; PI approval; Lee's approval for any code. Positive control first: the unowned (re-claiming) variant must violate the bound, otherwise the test is insensitive.
**Falsified by.** Observed installed error above g*v_T under ownership, or no violation in the unowned control.
**Data and custody.** Synthetic only; nothing shared with Fable beyond aggregate results already in committed documents.
