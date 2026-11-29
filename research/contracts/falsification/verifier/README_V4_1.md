# Verifier v4.1 (Falsifier), frozen

sha256 of `verify_retention_v4_1.py`: `87b732255f834edbf44f68df3adf5443cfcc8bd6c5401c0f6aa5ff4fb8166cae`. Supersedes v4 `9ca62284…b8042` (PR #101, not merged; close it in favour of this one) and v3 `4d9b257c…56c38`. Same CLI and exit codes (0 accept, 1 reject, 2 error). Custody: `convention only`. ESTIMATED, empirical.

## What v4.1 changes relative to v4
1. **Family normalisation.** `fam()` lower-cases and keeps the text before `/`, so `NTP`, `ntp` and `ntp/v4` match `VERIFIER_TARGET=ntp`.
2. **The datagram companion is not lineage evidence.** Its cases carry `lineage_evidence: false`, so nothing from it can count toward Layer C or q_c.
3. **Gain only for a valid target message.** A new identification of the target family counts as `target_gain` only if the case is a valid target message: a public `/whole` case, or a hidden case with `valid_target` (the transformed bytes equal the original datagram; a splice inside a zero run can leave the bytes unchanged, so the companion builder sets `valid_target = (bytes == original)`). A broken or mutated message that a candidate newly identifies stays a `new_identification` and rejects.
4. **Companion rebuilt (11,610 cases).** It adds an unhinted NTP capability block (valid NTP messages the anchor does not identify, no hint given), so a candidate that really adds an NTP capability has something to gain on. Companion sha256 `8e912192…bb7bd914`, answers `f7f65806…ed5bee4`, both pinned inside the file; the files stay private.
5. **`VERIFIER_TARGET`** is set by the gate, never by the candidate. Unset, v4.1 has v3 strictness.

## Controls (counts only)
- Exact NTP stub, `VERIFIER_TARGET=ntp`: **ACCEPT**, `target_gain` 50 (2 public, 48 hidden), no new identification.
- Same stub, target empty: **REJECT** (v3 strictness).
- Wrong-family stub (SNMP), target `ntp`: **REJECT**, gain 0.
- NTP stub with a false positive (broken message identified): **REJECT**.
- Anchor-equivalent candidates (3 builds): **ACCEPT**, gain 0.
- Parity with v4 on the 17 S2 mutants: 0 disagreements (12 answer-changing, 5 unchanged).
- Sensitivity, v4 against v4.1 on 598 planted-defect mutants (index 194 does not exist in the set): **0 disagreements**; 286 ACCEPT by both, 312 REJECT by both. So v4.1 rejects a superset of what v4 rejects, and equal here.
- Not rerun for v4.1: the 29 crash/timeout and resource mutants (S4 resource set) are tracked separately.

## Limits
- The candidate still runs under the verifier's uid in the gate's configuration unless the gate uses a separate uid; the gate must run it as a different uid from the hidden-data owner (residual risk, as in v4).
- The companion is a robustness check on transforms of public originals, not independent lineage evidence.
- No sealed-lineage evidence is added; NTP Layer C needs it and must be re-run with v4.1 when it exists.
