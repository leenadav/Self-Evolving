# F8 window sweep result (fixtures, tuning half): veto fires

Pre-registered in `F8_PREREGISTRATION.md` (committed before the run). Script `f8_sweep.py`, data `results/f8_sweep.json`. Windows 24/96/192/512/2000, both certificates, LEN search exhaustive at every W, tuning half only. **Fixtures can only veto; this is a veto, not a go and not a no-go for D.**

**K1 fires.** Oracle abstention at W = 2000, n = 4: kerberos 0.90, ldap 0.60, onc-rpc 0.40. Two of the three (kerberos, ldap) exceed 0.50. Longer windows barely move them: kerberos 0.90 at every W for n = 4, 6; ldap 0.65 -> 0.60 at n = 4. Only onc-rpc responds (0.80 -> 0.40 at n = 4, 1.00 -> 0.90 at n = 6).

**K2 fires at every W >= 96.** Clusters with oracle-minus-best-scratch headroom >= 0.10 AULC: 0 of 4 at 96, 192, 512 and 2000 (need 3 of 4). Cluster headroom at W = 2000: C-BER 0.013, C-RPCIDL 0.023, C-SMB 0.070, C-TPKT 0.080. Ceiling: 3 clusters survive at W = 24 (C-SMB excluded), 4 at W >= 96, so H-X-01a and H-X-10 stay "not testable" in any case (need >= 6).

**K3** (held-out-seed split) is not evaluable: fixture cases expose only id, kind, label, chunks; no seed. So the fixtures could not have supported a go in any case (F-12).

**Registered predictions scored.** P-F8-1 (oracle abstention <= 0.20 for kerberos, onc-rpc, ldap at n = 4): not met (0.90, 0.40, 0.60). P-F8-2 (oracle recall gain >= 0.15 on average over those families at n = 4-6): not met, mean +0.045 (onc-rpc n = 4 +0.26; kerberos and ldap about 0). P-F8-3 replaced by K2 (fires). P-F8-4 not evaluable.

**Descriptive.** The longer window does not help where abstention binds: kerberos and ldap messages have few identical positions beyond the header and the ones that exist are common bytes (variable-length fields shift later bytes, the misalignment trap in the amendment). Oracle recall even falls at long windows for smb1 (1.00 -> 0.78 at n = 4) and smb2 (1.00 -> 0.86), because more positions are constants that fail on held-out messages. v2c scratch also drops at long windows (smb2 n = 4: 0.76 at W = 24 -> 0.35), a POC-relevant observation: a longer fixed window is not free for the constants-only template.

**Limits.** C4 certificate check covers W <= 24 only; numbers for W > 24 are descriptive veto evidence. Fixtures are mutations of few seeds. No claim for any real traffic: that is D's role.

**Process note.** While running this I found that `learner5._len_choice` inherited the module default `SET_RULE = "v1"` of `transferx/learner.py` instead of v2c. I fixed it (the v2c cost model is forced inside the LEN decision) and re-ran Stage B (PC1/PC2/scratch arms), the headroom analysis and this sweep: every number in `STAGE_B_RESULT.md` and `HEADROOM_ANALYSIS.md` is unchanged (max difference 0.0).
