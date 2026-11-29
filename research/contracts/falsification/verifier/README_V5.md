# Verifier v5 (Falsifier), frozen for review

sha256 of `verify_retention_v5.py`: `18cc6addbda00443fadc9dec832dd82291795aa953e9b0622c5b8fe995479493`. Generator `build_dg_companion_v5.py`: `3833e72eeee4f543957afda19315fd465eb6f6341011294552b56c4fe340049d`. Supersedes v4.2 `3ff07fd9…576d863`. Oracle `ntp_structural_oracle_v1.py` `0a6e7f34…ea209` (merged #128; Lee's D1 to D4). Same CLI and exit codes. Custody: `convention only`. ESTIMATED, empirical.

## What v5 changes
1. **The fresh hidden datagram companion** (12,210 cases; cases `54a0f86a…eb453`, answers `b7f44e66…bace4`, both pinned inside the file; the files stay private). The seed and salt were created after the oracle freeze was merged; no candidate has been run against it. NTP-origin cases are edits of the public NTP originals: free-field edits (inside the oracle's mask), structural edits (version, mode, stratum, poll, precision, length, truncation) and any-position flips and overwrites, in a hinted and an unhinted block.
2. **Labels come from the oracle at verification time**, not from the builder: an NTP-origin case is `valid_client` (a gain if newly identified as ntp), `valid_other` (a valid NTP packet of another mode: neutral, counted as `neutral_new`, neither gain nor violation, D2) or `invalid` (a new identification is a violation). Non-NTP origins are never targets. The oracle file is pinned by hash.
3. **The v4.1 companion is kept for its non-NTP-origin cases only**, as a datagram check (no lost, no wrong relabel, no new identification, no other change). First v5 version without it: 6 of 597 mutants that v4.2 rejects only through that companion (datagram-only defects: 1 to 3 changed cases each, and one crash) were accepted, because the fresh companion samples different cases. Adding it back fixed all six.

## Controls on the real companion (stubs written from the oracle only; no candidate)
- Oracle-exact client rule, target ntp: **ACCEPT**, gain 232, 0 new identification. Anchor: ACCEPT, gain 0.
- Over-wide rule (any datagram of length 48, 68, 72): **REJECT**, 347 new identifications on the companion and 13 on the public cases.
- Over-wide rule that needs mode 3: REJECT (on the dev companion: 49 new identifications).
- Target empty with the exact client rule: REJECT (v3 strictness).
- Mutants: v4.2 against v5 on the 598 planted-defect mutants (index 194 does not exist), target empty: **0 disagreements** after the fix above (286 ACCEPT both, 312 REJECT both). The only class allowed to flip, damaged but structurally valid NTP, did not occur: no mutant flipped.

## Limits
Dev-seed runs were used for the control design; the real seed was created after the freeze and only stubs have run against it. The oracle covers client layouts 48, 68 and 72; IKE and STUN oracles are separate. Not rerun: S4 resource mutants (the resource code is unchanged from v4.2).

## Rule for use
A candidate is run through v5 once per build gate. A rerun after a fix needs a new seed (a new companion hash) or an explicit statement that it is not a fresh test.
