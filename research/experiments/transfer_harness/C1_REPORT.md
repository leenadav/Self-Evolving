# Gate C1 result (dev protocols only; 2026-11-28)

**Outcome: C1 passes. The stop rule did not fire.** A0 (scratch) AULC on the frozen grid {2,3,4,6} is 0.145 to 0.817 on all 11 dev
protocols; the lowest is socks5 (0.145). Zero protocols are below 0.02, against a stop threshold of half of them. The frozen metric can
resolve differences at this scale. This is a feasibility check, not a confirmatory result: no targets, no held-out data, no hypothesis test.

| Dev protocol | Cluster | Distinct msgs | A0 uniform AULC | A0 freq-ordered AULC | A1 (m=4, mixed, R=10) | A1 (all outside-cluster families) | Max A0 abstention over n |
|---|---|---|---|---|---|---|---|
| giop | C-RPCIDL | 11 | 0.382 | 0.382 | 0.280 | 0.270 | 0.00 |
| kerberos | C-BER | 25 | 0.276 | 0.276 | 0.226 | 0.222 | 0.00 |
| ldap | C-BER | 64 | 0.359 | 0.359 | 0.273 | 0.265 | 0.00 |
| modbus | C-MBAP | 12 | 0.431 | 0.431 | 0.337 | 0.317 | 0.00 |
| onc-rpc | C-RPCIDL | 11 | 0.450 | 0.450 | 0.339 | 0.322 | 0.00 |
| opcua | C-OPCUA | 10 | 0.357 | 0.357 | 0.283 | 0.283 | 0.00 |
| postgresql | C-DBWIRE | 14 | 0.308 | 0.308 | 0.257 | 0.243 | 0.20 |
| rdp | C-TPKT | 15 | 0.338 | 0.338 | 0.209 | 0.202 | 0.00 |
| smb1 | C-SMB | 31 | 0.817 | 0.817 | 0.816 | 0.813 | 0.00 |
| smb2 | C-SMB | 58 | 0.750 | 0.750 | 0.750 | 0.750 | 0.00 |
| socks5 | C-SOCKS | 12 | 0.145 | 0.144 | 0.054 | 0.044 | 0.25 |

Descriptive paired rho (A1 vs A0 uniform, per lineage cluster), not a test: **negative in all 8 clusters** (mean over clusters -0.118 for m=4, -0.133 for the full pool; range -0.003 to -0.208).
At this learner the accumulated KB reduces held-out recall. Per-target and per-cluster numbers are in `results/c1_result.json`.

## What I found, with the limits
1. **Ablation on dev (diagnosis, not tuning):** removing the byte-value (content) prior takes the mean rho from -0.127 to 0.000; removing only the kind prior gives -0.097; removing the LEN prior or the fragment library changes nothing; the library alone gives 0.000. The loss comes from the content channel making SET segments over common byte values cheap, so the learner picks more SETs and rejects unseen held-out values. This is the negative-transfer path the design anticipated for the content channel (FX-16, H-X-13). The structure (library) channel has no measurable effect at these n.
2. **The shared learner is weak in one known way.** Recall is not monotone in n (for example kerberos 0.54 at n=2, 0.17 at n=6) because MDL picks SET for positions that merely varied across few samples. This affects every arm equally, but it makes A0's AULC partly an overfitting artefact. I did not change the learner after seeing A1; that is a decision for the PI (see below).
3. **Search channel:** with the frozen budget and stop rule the LEN search is cheap (about 20 to 134 evaluations); A1 saved 0 to 1 evaluation. No search-time claim is supported yet.
4. A0 frequency-ordered and uniform give the same AULC here (the stop rule reaches the same consistent candidates).
5. The run is deterministic: two full runs give the same result hash (`result_sha256_without_cpu` = d7a3585033a36cd1...).

## Choices the freeze does not specify (implementation parameters, please confirm or amend)
- **Certificate:** I certify a model when its uniform-null specificity is >= log2(k/eps) = 19.93 bits, with k = 1000 messages per flow and eps = 1e-3 (MF Lemma 3 worked example). The freeze names the certificate but not k or eps.
- **Dev protocols:** the freeze never lists them. I used the 11 engine families with >= 10 distinct messages (the cluster map covers exactly these). If any of them becomes a Tier 0 target, the dev calibration has touched it.
- Window 24 bytes, one LEN field with width 1/2/4, evaluation budget 400, stop after 3 consistent LEN candidates, SET cap 16. The common grid reaches n=6 on families with only 10 to 11 distinct messages, so held-out recall there uses 4 to 5 messages.
- Recall is over the remaining distinct messages per resample; abstention counts as recall 0.
- A0 frequency-ordered is a hand-set generic order (width 2, 4, 1; big endian first), with no source data.
