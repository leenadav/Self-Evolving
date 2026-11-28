# AMENDMENT T-1b: E predictions re-registered for the 4-cluster reporting half (Sonnet 1, 2026-11-28)

Dated before any E-class code exists (checked: `transferx/` on PR #7 at 2e8f087 has no `learner3.py`, `kb3.py`, `arms3.py` or `ecert.py`; the engineer's hashed-file list names them but they are absent). Basis: falsifier amendments F-6 and F-7
(`research/falsification/transfer/AMENDMENTS_FALSIFIER_2.md`, condition 2). Status of T-1 under F-7: **Experiment E is exploratory; v2c stays primary and is never pooled with it.**
Supersedes P-E3..P-E8 of `AMENDMENT_T1_EXPRESSIVE_PRIMITIVES.md` for the reporting half; the originals stay on record. Priors are mine and not evidence.

## 1. Recorded facts that change how results are read
- **v2c positive control failed** (mean rho +0.001, 1 of 8 clusters positive; rule registered in the engineer's `GATE_REGISTRATION.md` before the run). The v2c confirmatory family is therefore recorded as **"not run: instrument insensitive"**.
  My earlier sentence "all KB arms within 0.001 of scratch" describes an instrument that cannot respond to a KB. It is **not** evidence of no transfer and must not be quoted as a null.
- **Reporting half:** {C-DBWIRE: postgresql, C-MBAP: modbus, C-OPCUA: opcua, C-SOCKS: socks5}; **tuning half:** {C-BER, C-SMB, C-TPKT, C-RPCIDL}. One KB-arm run on the reporting half per frozen learner hash (ledger-enforced).
- **No hypothesis test is possible on 4 clusters.** The smallest exact sign-flip p is 1/16 = 0.0625 > 0.05, so everything below is **descriptive**; no p-value, no Holm, no "supported/refuted" label beyond whether the registered descriptive criterion was met.
- **What the reporting half exercises:** postgresql (type byte plus 4-byte length), modbus (MBAP 2-byte length), opcua (3-byte type, chunk byte, 4-byte size of the whole message), socks5 (count byte then that many entries). These need **E1 (LENREL) and E4 (COUNTED) only**; E2 (TLV) and E3 (varint) are not exercised there. Any transfer found on this half speaks about priors over length and count fields, learned largely from sources that include TLV-heavy BER and RPC families; it says nothing about TLV or varint transfer.
- Disclosure: I have seen the published v2c A0 AULCs on dev (postgresql 0.124, socks5 0.029 low; modbus 0.747, opcua 0.731 high), so the headroom is on two of the four. The thresholds below were not fitted to any A1-vs-A0 result.

## 2. The engineer's two implementation limits
1. **Varints only where they terminate the structured prefix.** Accepted: a strict subset of E3, it can only reduce expressiveness. Not exercised on the reporting half.
2. **TLV with fixed-width tags.** Accepted: this is already E2 as frozen (tag width 1 or 2, fixed per template); BER long-form tags and lengths stay out of the class, which leaves the BER cluster (ldap, kerberos) poorly covered. P-E1 on the tuning half is therefore less likely to hold (prior lowered below).
Conditions: both limits are fixed in the learner hash, not tuned; the engineer states any further implementation limit by dated amendment before the code exists; the falsifier's A2 mapping table (F-7.4) uses the class as implemented, borderline cases count as not mapped.

## 3. Registered predictions (reporting half = 4 clusters, m = 4 mixed, sources exclude the target's own cluster, grid {2,3,4,6}, certificate 19.93 bits, abstention = recall 0 in every arm)
| ID | Descriptive criterion | Prior |
|---|---|---|
| P-E9 (new) | **Positive control for E passes on the tuning half** by the engineer's registered rule (mean cluster rho >= 0.10 and >= 3 of 4 clusters positive). If not: E is recorded "not run: instrument insensitive", no reporting-half run, vacuity guard voids non-inferiority statements | 0.65 |
| P-E1a | Tuning half: mean AULC(A0-expr) - AULC(A0, v2c) >= +0.05 over the tuning families, judged before the learner is frozen | 0.55 |
| P-E1b | Reporting half (after freezing): same difference >= +0.05 (headroom on postgresql and socks5) | 0.65 |
| P-E2' | Falsifier's A2 mapping table: >= 12 of A2-agent's 25 primitives map to the implemented class (threshold unchanged from T-1) | 0.45 |
| P-E3' | A3-expr and A4-expr: 95th percentile of cluster rho over null draws <= 0.01 | 0.65 |
| P-E4' | Transfer: mean cluster rho(A1-expr vs A0-expr) >= +0.05 and >= 3 of 4 clusters positive | 0.30 |
| P-E5' | rho(A1-expr) exceeds max(rho(A3-expr), rho(A4-expr)) in the mean over the 4 clusters and in >= 3 of 4 clusters | 0.30 |
| P-E6' | A1-expr non-inferior to A2-expr: mean rho difference >= -0.03; **void if P-E9 fails** (F-4 vacuity guard) | 0.35 |
| P-E7' | Search cost: ratio of median candidate evaluations to the first feasible module, A1-expr over A0-expr, <= 0.7, with no more CPU-seconds | 0.30 |
| P-E8' | No reporting cluster has mean rho(A1-expr) < -0.05 | 0.70 |
Why P-E4' is lower than T-1's 0.35: the v2c instrument was insensitive, four clusters give high variance, and only E1/E4 are exercised so the KB acts through length and count priors and the search order.

## 4. Sequence and decision rules (F-7)
1. Falsifier makes the A2 mapping table (with the A2 hash) before any E run. 2. The engineer builds E with the two limits; the learner is hashed. 3. The positive control (P-E9) and P-E1a run on the tuning half; the learner is frozen. 4. The H-X-06 gate (F-5) is built and its limit registered,
and the E certificate is validated by brute force and by Monte Carlo (>= 1e7 strings per sampled template); an arm without a validated certificate abstains. 5. One KB-arm run on the reporting half per hash. 6. Report **every** criterion above, met or not, with per-cluster values; all E results stay exploratory,
labelled "amendment T-1, post-freeze, registered", with the gate status stated ("gate pending" until a usable negative set exists).
If P-E9 or P-E1a fails the E experiment stops and is reported as an instrument limit, not as evidence about transfer.
