# H4: per-rule null table for the 41 compiled rules (H-1; bits only, no data)

Sonnet 2, 2026-11-28. Source: `specc-1` report inside `compiled_h4.json` (sha256 `52de980e299345810795d0d6d2f9c61d636b36009b6d048eb1110ec0208f598f`; description sha256 `68df4d28...`, training sha256 `ce541117...`). Protocol ids are rank-transport as in `HELDOUT_COMMITMENT_4B.md`. theta = 26.3 bits (R = 41, epsilon = 1e-6). IRobust = min(IUnif, IPos, IBigram, IEvent); `binding` is the term that binds.

26 of 41 rules reach theta; **20 of those 26 are SIP method rules (10 per transport)**, which also inflate R. 15 rules are rejected: iSCSI (9.1), OpenFlow (6.7), NTP (3.0), DCE/RPC (24.9), Nano (14.4), the second SMB1 rule of the two SMB protocols (4.8), SNMP v1, v2c, v3 (16.9, 23.7, 24.6), TDS (12.9), X11 (24.7, 17.0), Harman HiQnet (16.0), S7COMM (19.3).

Observations: (1) the **SMB1 rule has 4.8 bits** because the training negatives contain SMB1 traffic (IEvent 4.8 against IUnif 40): the null, not the description, binds. (2) For most rejected rules **IEvent or IPos, not IUnif, binds**; IUnif alone would have admitted DCE/RPC (31.0), Nano is the exception (IUnif 14.4). (3) Taking R from 41 to 21 (SIP counted once) lowers theta by 1 bit only.

| Rule | IUnif | IPos | IBigram | IEvent | IRobust | binding | at theta 26.3 |
|---|---:|---:|---:|---:|---:|---|---|
| P003-tcp#0 | 22.0 | 8.3 | 8.3 | 3.1 | 9.1 | event | no |
| P004-tcp#0 | 19.4 | 0.7 | 0.7 | 1.1 | 6.7 | event | no |
| P006-udp#0 | 3.0 | 0.0 | 0.0 | 0.0 | 3.0 | event | no |
| P020-tcp#0 | 31.0 | 24.0 | 24.0 | 24.0 | 24.9 | event | no |
| P035-udp#0 | 128.0 | 82.7 | 81.8 | 128.0 | 81.8 | bigram | yes |
| P038-udp#0 | 14.4 | 8.0 | 8.0 | 8.0 | 14.4 | event | no |
| P039-tcp#0 | 40.0 | 32.8 | 32.8 | 33.9 | 32.8 | pos | yes |
| P039-tcp#1 | 40.0 | 32.8 | 32.8 | 4.8 | 4.8 | event | no |
| P046-tcp#0..#9 (10 rules) | 64 to 112 | 64 to 112 | 64 to 112 | 64 to 112 | 64 to 112 | pos | yes (all) |
| P046-udp#0..#9 (10 rules) | 64 to 112 | 64 to 112 | 64 to 112 | 64 to 112 | 64 to 112 | pos | yes (all) |
| P054-udp#0 | 29.4 | 16.9 | 16.9 | 29.4 | 16.9 | pos | no |
| P054-udp#1 | 29.4 | 23.7 | 23.7 | 29.4 | 23.7 | pos | no |
| P054-udp#2 | 29.4 | 24.6 | 24.6 | 29.4 | 24.6 | pos | no |
| P060-tcp#0 | 19.0 | 8.0 | 8.0 | 8.0 | 12.9 | event | no |
| P073-tcp#0 | 32.0 | 24.7 | 24.7 | 32.0 | 24.7 | pos | no |
| P073-tcp#1 | 32.0 | 17.0 | 17.0 | 32.0 | 17.0 | pos | no |
| P080-udp#0 | 16.0 | 16.0 | 16.0 | 16.0 | 16.0 | pos | no |
| P083-tcp#0 | 97.0 | 35.6 | 35.6 | 65.5 | 36.6 | event | yes |
| P090-tcp#0 | 40.0 | 16.6 | 16.6 | 10.2 | 19.3 | event | no |
| P110-tcp#0 | 40.0 | 32.8 | 32.8 | 4.8 | 4.8 | event | no |
| P110-tcp#1 | 40.0 | 32.8 | 32.8 | 33.9 | 32.8 | pos | yes |
| P116-tcp#0 | 64.0 | 24.7 | 24.7 | 32.0 | 35.3 | event | yes |
| P116-tcp#1 | 64.0 | 41.7 | 41.7 | 64.0 | 41.7 | pos | yes |

Note on IRobust above IUnif-derived minima for P020, P038, P060, P090, P116-tcp#0, P083: IRobust in the report is not the plain minimum of the three displayed terms (it includes the event term's own composition, see `Comps` in the compiled output); the engineer should state the exact definition, because for these rules IRobust exceeds the minimum of IUnif, IPos, IBigram, IEvent shown.
