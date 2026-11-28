# Stage 0 follow-ups (coordinator items 1 to 3; falsifier 2.1 to 2.7; theorist M8)

Sonnet 3, 2026-11-28. Scripts: `research/experiments/stage0/{misid_classify,second_labeller,analyze_heldout}.py`. Data:
`stage0_reach_with_app.jsonl.gz`, `stage0_second_labeller.json`, `stage0_heldout_expressibility.json`. The reach and base-status
columns of the re-run equal the first run on all 10284 rows (checked), so the Stage 0 table is unchanged.

## 1. The 227 "misidentified" flows: 223 are carrier or refinement naming, 4 are real errors
The carrier table was fixed in the script before counting (DNScrypt over DNS; MMS and S7CommPlus over TPKT/COTP = the engine's `iso-tsap`).
- **All 337 DNScrypt messages the engine called DNS are DNS TXT queries or responses for `2.dnscrypt-cert.<provider>`** (name checked per message, 337 of 337): the DNSCrypt certificate fetch, which is DNS on the wire. The engine's answer is right about the carrier; nDPI names the application.
- 4 MMS/S7CommPlus messages: identified as `iso-tsap` (carrier).
- **Real errors, 4 flows of 1822 (0.22 %):** Usenet (NNTP) as `ftp` (2 messages; numeric-reply text syntax is shared), MELSEC as `coap` (1 datagram, weak CoAP structure), SMPP as `kafka` (1). These are observational near-equivalence in the first message, not parser bugs I can name.
Corrected statement: on independently labelled traffic the engine misidentified **4 of 1822** unimplemented-protocol flows, while naming the carrier for 223 more. The "12.5 % false identification" reading in the theorist's review (M8) and my Stage 0 text ("227 of 1822 are misidentified") should be withdrawn; the earlier "0 of 906" and the new 4 of 1822 are consistent in kind. Caveat: nDPI labels unverified; the 4 are labelled by nDPI only.

## 2. Second labeller (Wireshark dissectors via `tshark` 4.x, installed here)
Map from nDPI label to Wireshark dissector names frozen in `wireshark_map.py` (committed before running). **38 of the 52 target protocols** have a mapped dissector. A protocol agrees if the dissector fired on at least half its flows.
- Frozen map: **30 of 38 agree**. Four Wireshark names in my map were wrong (`hart_ip`, `kip`, `portcontrol`, `proxy`); with those corrected (post hoc, flagged) **34 of 38 agree**.
- Not confirmed by Wireshark (marked `label-uncertain`): **BFCP, Gnutella (0.6 % of 631 flows; Wireshark shows data-only or `mojito`), MELSEC, SOMEIP** in the target set (also FLUTE, S7CommPlus, Z3950, eDonkey among single-flow labels). Gnutella, the biggest flow share, is the weakest label.
- Coverage **without** label-uncertain protocols: 17 of 48 (35.4 %); the headline does not depend on them (none of the 17 covered protocols is uncertain).
- Limits: Wireshark dissects partly by well-known port, so it is not independent of port; it is independent of literal-signature matching. 14 protocols have no dissector and stay single-labeller.

## 3. Expressibility on messages other than those it was mined from, with specificity
Rule = one 7-byte string; mined on training messages, tested on held-out messages (leave-one-capture-out where a protocol has two or more captures: 6 of 52 by the `captures` field of `stage0_heldout_expressibility.json`, while 11 of 52 have two or more capture files by the `pcaps` field of `stage0_results.json` as STAGE0_RESULTS states; the held-out file's field is the one that counts here, and only 4 of those 6 actually took the leave-one-capture-out split; otherwise a fixed within-capture split by flow). Specificity: hits on all reaching messages of other labels of the same transport (naive miner, in-sample negatives), or with a specificity-aware miner whose negatives for selection (even-hash captures) are disjoint from those for evaluation (odd-hash).
| Measure (52 protocols) | Pre-registered Stage 0 | Held-out recall >= 80 %, naive miner, FP unconstrained | Held-out, FP at most 1 % of negatives, naive | Held-out, specificity-aware miner, disjoint negatives, 0 hits |
|---|---:|---:|---:|---:|
| Protocols covered | 17 (32.7 %) | 8 (15.4 %) | 2 (3.8 %) | **6 (11.5 %)** |
| Multi-capture protocols (6) | 3 | 1 | 0 | 0 |
Without label-uncertain protocols: 8, 2 and 6 of 48. **So the pre-registered figure is an upper bound that falls by a factor of 3 to 9 when expressibility must hold on unseen messages and the rule must not fire on other protocols' unknown-path messages.** The single-rule, single-7-gram miner is crude, the within-capture splits are weak (46 of 52 have one capture), and the rule can be a header constant of one device; so this is a **lower** bound on what a better miner could reach and an **upper** bound on what the same-data check says. The truth for a competent synthesiser lies between 4 % and 33 % on this frame. G0 as pre-registered (32.7 % >= 10 %, lower limit 20.3 %) still passes; on the held-out specific measure the point estimates (3.8 % to 11.5 %) straddle the 10 % line and **do not support** "the landing format reaches a meaningful share" with confidence. The PI should read G0 on the original architecture as "not refuted, not established".
Typical failures: a 7-gram mined from zero runs hits 17 % of negatives (HSRP: 493 of 2911), and protocols with 3 to 12 distinct messages from one capture give no held-out signal (ETHEREUM 0.118, Gnutella 0.52, SLP 0).

## 4. Other falsifier points answered
- 2.4 (direction): the primary figure remains the pre-registered "best direction"; the any-direction figure is 19 of 52. No new choice was made.
- 2.5: 52 is a census of nDPI's test library for STRICT protocols with at least 2 flows; intervals describe sampling noise inside it. No seed.
- 2.7 (per protocol, not per message): of the 32 target protocols with TCP messages, the **dominant TCP stratum** is text for 13 (41 %), Unknown for 12 (38 %), named for 7 (22 %), against 53 % of messages being text.
- 2.9: the pre-registration is commit `e2996fc`, which precedes the first results commit `b468083` in history; the reach results were first produced after it.
