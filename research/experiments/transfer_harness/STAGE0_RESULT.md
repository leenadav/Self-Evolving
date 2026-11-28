# Stage 0 result (pre-registered in `STAGE0_PREREGISTRATION.md`, pushed before the run; dev families only)

**By the pre-registered rule the stop condition holds: length and E-field causes are under 20 % of A0's missed recall on 10 of 11 families for A0 (v2c) and on 8 of 11 for A0-expr (uniform).** The check is marginal for A0-expr uniform (exactly 8; it falls to 6 if abstention is left out of the denominator). Data: `results/stage0.json`; the matcher used for v2c and v3 agreed on every held-out message (0 mismatches). T-2 capture is therefore not worth running on the current learner; the re-scoping is the PI's.

## Check 2: where A0's missed recall goes (pooled over n = 2, 3, 4, 6)
Share of missed mass by cause, A0 v2c uniform; "excl." = length+both share with abstention left out of the denominator.
| Family | Total missed | Constants | Length / E field (len+both) | Abstention | Length share excl. abstention |
|---|---|---|---|---|---|
| giop | 0.37 | 0.49 | 0.26 | 0.00 | 0.26 |
| kerberos | 0.22 | 1.00 | 0.00 | 0.00 | 0.00 |
| ldap | 0.66 | 0.18 | 0.16 | 0.57 | 0.38 |
| modbus | 0.25 | 0.48 | 0.00 | 0.00 | 0.00 |
| onc-rpc | 0.26 | 1.00 | 0.00 | 0.00 | 0.00 |
| opcua | 0.27 | 1.00 | 0.00 | 0.00 | 0.00 |
| postgresql | 0.88 | 0.09 | 0.05 | 0.69 | 0.17 |
| rdp | 0.36 | 0.72 | 0.20 | 0.00 | 0.20 |
| smb1 | 0.13 | 1.00 | 0.00 | 0.00 | 0.00 |
| smb2 | 0.14 | 1.00 | 0.00 | 0.00 | 0.00 |
| socks5 | 0.97 | 0.12 | 0.07 | 0.77 | 0.31 |
(The remaining share in each row is message-too-short or other.) Length-only (strict) share is under 20 % on all 11 families for v2c and 10 for A0-expr uniform. The A0-expr frequency-ordered learner has 11 of 11 under 20 %. Two causes carry the misses: **constants that happened to be constant in the few training messages** (five families: 100 % of misses) and **abstention** (ldap, postgresql, socks5: 57-77 % of missed mass, where the learned template has too few constant bytes to reach the 19.93-bit certificate). Length fields are a minor cause, 0-26 %.
Reading: this confirms the Falsifier's hypothesis. The bottleneck is the constant-versus-variable decision (and the certificate's need for constant bytes), not missing length structure, so complete messages would not by themselves make recall respond to structure.

## Check 1: does the source builder lose length fields it should keep?
| Rule | Families with a length / E field (of 11) |
|---|---|
| All-messages (v2c LEN) | 4 (kerberos, modbus, onc-rpc, opcua) |
| All-messages (v3 E) | 4 (same) |
| >= 90 % of messages, any v3 candidate (pre-registered) | 7 |
| >= 90 %, excluding TLV (E2) candidates (post hoc, not pre-registered) | 5 (adds giop: offset 8, 4 B, 10 of 11 messages) |
The 90 % rule recovers a field in 7 families, but two of the three extra ones are E2 TLV tilings, which are permissive and not specific; excluding them the all-or-nothing builder lost one field (giop). ldap (0.80) and rdp (0.87) stay below 90 %; postgresql 0.71, socks5 0.42; smb1 and smb2 are low for non-TLV relations (0.16 and 0.33), so smb1 and smb2 really lack a consistent length relation, as I first said. The Falsifier's smb2 count of 19 of 58 matches mine order-of-magnitude (0.33 = 19 of 58). The pre-registered consequence ("most families have a field under the 90 % rule but not under all-messages, so PC1 must be rerun on a robust builder under F-3") is met on the pre-registered 7-of-11 count but weakly: the real extra length field is giop alone.

## Corrections to E_REPORT
- Retracted: "the engine fixtures are initial chunks... no LENREL relation holds" as a general explanation. True only for smb1 (and mostly smb2); the relation holds for most messages in kerberos, modbus, onc-rpc, opcua, giop, rdp, ldap.
- Better-supported cause of the E stop and the PC1 failure: **the dominant misses are constants and abstention, which the E class does not touch**, so adding length, count and TLV structure cannot move recall by much. PC1 fails for that reason.
