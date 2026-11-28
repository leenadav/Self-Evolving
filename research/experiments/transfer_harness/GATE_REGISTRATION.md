# Registration: structured-negative gate, and the positive control (written before either is run)

Date: 2026-11-28. Basis: falsifier amendments F-4 and F-5 (PR #4, `AMENDMENTS_FALSIFIER_2.md`, `C1_AUDIT_AND_NEGATIVE_SET.md`).
Code: `transferx/gate.py` (sha256 recorded in the commit that adds this file), tests `tests/test_gate.py`.

## 1. Gate H-X-06 (limits as registered by the Falsifier in F-5)
- The negative set is held by the Falsifier and is fresh per round. This module only evaluates a set it is given (JSON lines: hex, source, class, kind). I have no copy and no sample of it. The unit tests use synthetic **self-test fixtures** generated inside the test; they are not the negative set and prove only that the mechanism works.
- A set is usable only if it has >= 3000 messages, >= 10 sources and >= 300 messages in each of the classes len2be, len4be, len3, varint, lele, magic, tlv. Otherwise the gate returns "not evaluable" (never a pass).
- Pass: for each emitted module and for the union of an arm's modules, the upper bound on the acceptance rate of the negatives is <= 0.01, where the bound is the larger of the one-sided 95 % Clopper-Pearson bound (counting messages) and the 95th percentile of a block bootstrap that resamples sources. In addition no look-alike class the module was not trained on has an acceptance rate above 0.01.
- Until the real set exists, every recall figure from a permissive arm (A5, A2, any E arm) is labelled "gate pending". Acceptance on the touched engine-fixture negatives is reported as informational only.
## 2. Gate H-X-12 (non-regression; tolerance proposed by the Falsifier, 0.02)
After each KB update, recall on every earlier source must not fall by more than 0.02 absolute and its negative acceptance must not rise by more than the 0.01 limit; a violating update is rolled back and logged. The update order list is defined by me before any run that uses it; none exists yet, so H-X-12 is implemented but not run.
## 3. Positive control (design section 6; vacuity guard F-4)
The design says only that a KB built from the target's own primitives "must show a large gain". I register the meaning of "large" now, before running it:
- **KB:** built from the target family's own source model (all of its messages, learned with an empty KB), library clusters requirement relaxed to 1, same KB form as A1. Deliberate leak; it is a control, not a result.
- **Learner v2c, dev (all 11 families, 8 clusters), m = target only, grid {2,3,4,6}, 19.93 bits:** pass iff the mean over clusters of rho(PC, A0) >= 0.10 **and** at least 6 of 8 clusters have rho > 0.
- **Learner v3 (E), tuning half (4 clusters):** pass iff mean cluster rho >= 0.10 and at least 3 of 4 clusters positive. The thresholds are ones I chose (0.10 is the registered rho floor); the Falsifier can replace them before the E run.
- If a control fails: the instrument is insensitive to the KB, and the corresponding confirmatory family is recorded as "not run: instrument insensitive". No target is run. The vacuity guard (F-4) voids any non-inferiority or equivalence statement.

## 4. Experiment E positive control (registered 2026-11-28, before any E code runs; T-1b P-E9)
- Learner v3 on the tuning half (ldap, kerberos, smb1, smb2, rdp, onc-rpc, giop; 4 clusters), grid {2,3,4,6}, 19.93 bits, abstention = recall 0.
- KB (arm PC-expr): built from the target family's own v3 model (all its messages, exhaustive search, no budget), same KB form as A1-expr, no byte prior. Deliberate leak.
- Comparator: **A0-expr with uniform search order** (the primary scratch comparator, as in every rho so far); the A0-expr frequency-ordered result is reported beside it. Pass iff mean cluster rho >= 0.10 and >= 3 of 4 clusters positive. If it fails: E is "not run: instrument insensitive"; no reporting-half run.
- Order of events: P-E1a on the tuning half (A0-expr vs A0 v2c, no KB arm) -> hash freeze -> certificate validation -> this control -> only then one reporting-half run per hash.
