# Verifier v4.2 (Falsifier), frozen

sha256 of `verify_retention_v4_2.py`: `3ff07fd9c11267bf9c67b22eed83540ee07922e8cd5c9b1b5962b4440576d863`. Supersedes v4.1 `87b73225…166cae` (merged). Same CLI, exit codes, pins and private companion as v4.1. Custody: `convention only`. ESTIMATED, empirical.

## What v4.2 changes (two notes from the protocol falsifier's v4.1 re-review)
1. **The candidate's family is compared whole.** v4.1 normalised the candidate's answer with `fam()`, so an answer such as `ntp/evil` counted as the target `ntp`. v4.2 compares the candidate's `application_protocol` lower-cased and stripped, whole (`fam_exact`); the anchor-side label still uses `fam()` (text before `/`).
2. **Fail closed on validity.** `valid.get(cid, True)` became `valid.get(cid, False)`: a case without a validity entry earns no target gain.

## Controls (counts only)
- Exact NTP stub, target ntp: ACCEPT, gain 50 (2 public, 48 hidden), same as v4.1. Target empty: REJECT. Wrong family (SNMP): REJECT, gain 0. False-positive stub: REJECT. Same as v4.1.
- New: exact NTP stub answering `ntp/evil`: v4.1 ACCEPT with gain 50; **v4.2 REJECT, gain 0**.
- New: a case with no validity entry: `compare()` gain v4.1 1, **v4.2 0**.
- Mutant sensitivity: not rerun. With `VERIFIER_TARGET` empty the two changes sit on the target-gain path only, which is inactive, so v4.2 equals v4.1 there (v4.1 against v4 had 0 disagreements on 598 mutants).

## Limits
As v4.1: the datagram companion is robustness evidence, not lineage evidence; the candidate-uid residual risk stands.
