# H-7 result (preregistration PREREG_H7_EMPIRICAL_EPS.md, 05acfd3)

Procedure as registered; nothing changed after the commitment. Frozen expvariant 0bfb334a...917c, variant NEG-ALL, v1 `specc`. Partition: S_sel 51 clusters, V 100 clusters.

## H-2 description (90 supported rules, 60 C-only)
- Rules that matched any S_sel message (dropped): 7 of the 60 C-only (NTP x2, Pro-MPEG, RTP, SNMP, Browser Elections, HEVC). 53 survive.
- Confirmation on V, one look: **k = 11 of 100 clusters hit** by the surviving C-only set. Not certified at eps = 3e-2 (the exact 95% upper limit for 11 of 100 is about 0.18). The set fails. Per the registered rule there is no drop-and-retest.
- Hits on V by the surviving rules came from a few rules: Iu-UP 4 clusters, NTP 4 (two rules), DCE/RPC connectionless 3, RTCP 2, SMB1 (second message type) 2, SQL Server Browser SSRP 1, OpenFlow 1. 38 of the 53 survivors had no hit on V.
- The weak-spec rules the theorist named (Nano, Harman HiQnet, TDS PRELOGIN) had no hit on S_sel and none on V individually; so did X11, Gopher, COTP, NSDP, PostgreSQL, Hotline. This is descriptive only: choosing them after seeing V is selection, and a certificate for them needs a new confirmation set of at least 99 unseen clusters.

## H4 minimal description (secondary)
41 rules, 18 C-only; 15 survive S_sel; k = 5 of 100 on V. Not certified.

## Non-vacuity step
Not run: it applies only to a certified set.

## Result against the kill
Admitted C-only protocols: 0. Under the preregistered kill, direct set-level certification at eps = 3e-2 and N = 100 does not admit a C-only protocol on S6. It also says that one or two noisy rules (Iu-UP, NTP, DCE/RPC-udp) spoil a set, which is the reason the L1 design certifies rules one by one with e-BH and not as an object. A per-rule view with a confirmation set the rules have not been selected on is the L1 experiment (L1_REVIEW_AND_EL1.md).

Limits as registered: public-capture mixture, equal weight per cluster, General/Unsorted files as separate clusters (optimistic), descriptions spec-only and from memory.
