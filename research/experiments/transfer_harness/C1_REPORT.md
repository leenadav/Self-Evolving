# Gate C1 result, both learner versions (dev protocols only; 2026-11-28)

**C1 passes for v1 and v2c at the ratified certificate (19.93 bits): no dev protocol has A0 AULC below 0.02; the stop rule did not fire.**
At the 28-bit sensitivity setting, v2c has one dev protocol below 0.02 (socks5, 0.013), which is 1 of 11, short of half. Feasibility check only: no targets, no held-out data, no hypothesis test.
Learner v1 is the unfixed learner; v2c is the fixed one chosen under falsifier rule F-3 (see below). Both are reported; the confirmatory run uses v2c only.

| Dev protocol | Cluster | Distinct | v1 A0 AULC | v1 A1 (m=4) | v2c A0 AULC | v2c A1 (m=4) |
|---|---|---|---|---|---|---|
| giop | C-RPCIDL | 11 | 0.382 | 0.280 | 0.634 | 0.634 |
| kerberos | C-BER | 25 | 0.276 | 0.226 | 0.779 | 0.779 |
| ldap | C-BER | 64 | 0.359 | 0.273 | 0.344 | 0.344 |
| modbus | C-MBAP | 12 | 0.431 | 0.337 | 0.747 | 0.747 |
| onc-rpc | C-RPCIDL | 11 | 0.450 | 0.339 | 0.742 | 0.742 |
| opcua | C-OPCUA | 10 | 0.357 | 0.283 | 0.731 | 0.731 |
| postgresql | C-DBWIRE | 14 | 0.308 | 0.257 | 0.124 | 0.124 |
| rdp | C-TPKT | 15 | 0.338 | 0.209 | 0.643 | 0.643 |
| smb1 | C-SMB | 31 | 0.817 | 0.816 | 0.870 | 0.870 |
| smb2 | C-SMB | 58 | 0.750 | 0.750 | 0.859 | 0.859 |
| socks5 | C-SOCKS | 12 | 0.145 | 0.054 | 0.029 | 0.028 |

## The v1 finding stays: negative transfer at the unfixed learner
Descriptive paired rho of A1 vs A0 per lineage cluster is **negative in all 8 clusters** (mean -0.118 (0/8) at m=4, -0.133 (0/8) with the full pool). An ablation on dev (v1) took the mean rho from -0.127 to 0.000 when the byte-value prior was removed, -0.097 without the kind prior, and no change without the LEN prior or the fragment library. The mechanism is the content prior making SET cheap, so the learner builds more SETs and rejects unseen values. This is the content-channel negative-transfer path (FX-16, H-X-13), reported as a finding about the content prior and not removed. The ablation was run on v1 only.

## The learner fix, with the process error
- **Selection (F-3):** variants v2a (SET if r <= n/2), v2b (r <= n/3) and v2c (never) were listed in the commit message `bdba70e` before the selection run. Selection used A0 alone: the fraction of falling recall steps over the grid pairs 2-3, 3-4, 4-6 across the 11 dev families. Results (all logged in `results/variant_selection.json`): v1 12/33 = 0.364 (mean A0 AULC 0.419); v2a 13/33 = 0.394 (0.530); v2b 12/33 = 0.364 (0.579); **v2c 10/33 = 0.303 (0.591)**, selected.
- **Process error, disclosed:** before F-3 reached me I had applied v2a alone and run C1 with it after seeing the v1 A1-vs-A0 result (commit 22fe7e4 is v1; the following commit carried that run). That is the single-variant pattern F-3(e) rules out, so it was not used as a selection; v2a was re-scored on A0 alone with the other two. The v2a run showed A1 = A0 to 3 decimals, so v2a does not change the conclusion below.
- A0 stays non-monotone in n under v2c (30 % of steps fall), which is mostly resampling noise at 20 resamples with different splits per n, not an over-eager SET.

## What v2c shows: the harness barely responds to the KB
Under v2c the descriptive rho for A1, A3, A4, A6 and A7 is 0.000 to 3 decimals (all arms are within 0.001 of A0). The learned model differs from A0's in only 177 of 2640 sampled cells (6.7 %) under v2c, against 1077 (40.8 %) under v1. With SET removed, the learner's only KB-dependent decisions are the length-field choice and CONST vs VAR, and neither moves recall. At this learner and these sources a macro-only KB cannot change held-out recall, consistent with the structure-share bound (RESULT_STRUCTURE_SHARE). This is a limit of the harness as built; it cannot show positive transfer through structure, and a positive result would need an expressive primitive class (outside the approved POC).

## Other arms (descriptive dev, m=4 mixed; not tests)
A2-agent (7 of 25 primitives map onto the template class; 18 do not) and A2+ are within 0.001 of A0. A3 and A4 give the same, so the dev null calibration gives a 95th percentile rho of 0.000 under v2c (0.007 under v1): thresholds would stay at the floors 0.10 and 0.05. **A5 (retrieval) is far from A0 and unstable** (v2c mean rho -0.583 at 19.93 bits, +0.185 under v1; sign flips with the certificate). Retrieval keeps only the surviving length-prefix field of a source model, which the uniform-null certificate accepts, so A5 recall is a generic length-prefix detector. **Warning for the falsifier:** the uniform-null certificate alone rewards permissive models like this; only the untouched structured-negative gate (H-X-06, not built here) can penalise them.

## Certificate sensitivity (F-1, descriptive; m=4 mixed, mean cluster rho vs A0, clusters positive)
| Learner | Cert bits | Min A0 AULC | Dev protocols < 0.02 | A1 | A3 | A4 | A2-agent | A5 |
|---|---|---|---|---|---|---|---|---|
| v1 | 14 | 0.156 | 0 | -0.130 (0/8) | -0.019 (0/8) | -0.001 (6/8) | +0.001 (1/8) | +0.475 (7/8) |
| v1 | 19.93 | 0.145 | 0 | -0.118 (0/8) | -0.016 (1/8) | -0.001 (5/8) | +0.000 (1/8) | +0.185 (5/8) |
| v1 | 28 | 0.134 | 0 | -0.109 (0/8) | -0.015 (1/8) | -0.000 (6/8) | +0.000 (0/8) | -0.028 (3/8) |
| v2c | 14 | 0.047 | 0 | +0.000 (2/8) | +0.000 (2/8) | -0.000 (2/8) | +0.000 (1/8) | -0.440 (3/8) |
| v2c | 19.93 | 0.029 | 0 | -0.000 (1/8) | -0.000 (1/8) | -0.001 (1/8) | +0.000 (1/8) | -0.583 (4/8) |
| v2c | 28 | 0.013 | 1 | -0.000 (2/8) | -0.000 (2/8) | -0.001 (2/8) | +0.000 (0/8) | -0.960 (1/8) |

The sign of A1's effect does not change across 14, 19.93 and 28 bits under v1 (negative in all) and is zero within 0.001 under v2c. A5 changes sign with the certificate.

## Implementation parameters (ratified or fixed)
Certificate k = 1000, eps = 1e-3 (19.93 bits), ratified by the falsifier (F-1). Dev set confirmed (F-2). Window 24, one LEN field (width 1/2/4), evaluation budget 400, stop after 3 consistent LEN candidates, SET cap 16. Recall is over the remaining distinct messages; abstention scores 0; families with 10 to 11 messages use 4 to 5 held-out messages at n = 6.

Inputs: cases.json sha256 in each result file; run hashes (without CPU time) are reproducible. Pre-fix (v1) numbers: `results/c1_v1_cert19.93.json` and the original `results/c1_result_prefix.json`.

## Addendum: positive control under v2c (rule registered before the run, `GATE_REGISTRATION.md`)
KB built from the target family's own model, dev, grid {2,3,4,6}, 19.93 bits. Result: mean cluster rho **+0.001**, 1 of 8 clusters positive (C-TPKT +0.011, all others 0.000). **The control fails** (rule: mean >= 0.10 and >= 6 of 8 positive).
Record: **confirmatory family on this harness under v2c: not run, instrument insensitive to the KB.** The F-4 vacuity guard applies: no non-inferiority or equivalence statement from v2c arms (for example A1 vs A2) counts. No target was run. Data: `results/positive_control_v2c.json`.
The v2c C1 numbers above remain the pre-registered primary descriptive result; the v1 negative transfer remains a reported finding.
