# B-AGENT rules for the falsifier's B-HUM draw (independently agent-authored, not human-authored)

Per STAGE2_BASELINES.md these are **B-AGENT**, never B-HUM. Draw (from the falsifier via the coordinator): H03, H05, H06, H08, H09, H12, H13.
Inputs used: only `heldout_training/B-HUM/<id>.jsonl` (48 first messages, 4 sessions) and `SIGNATURES.md`. No held-out data, learner output or other baseline.
Transport (TCP or UDP) is not given in the pools, so `bhum_agent_tcp.json` and `bhum_agent_udp.json` are identical except for the context used.

## Time
Wall-clock for the whole draw was about 15 minutes in one batch (data inspection, rules, engine check). Per-protocol time was not measured separately; the budget of 15 minutes per protocol was not used. Treat per-protocol minutes as "under 15, not individually timed".

## Observations from the pools
- Every message of H05, H06, H08, H09, H12 has the shape `magic/verb ... 0x00, u8 length, random-looking printable body`; the u8 length equals the remaining byte count in all 48 messages of each. The DSL cannot test that, so the rule is magic only.
- H05 has an 8-byte field after the verb that is constant within a session but different across the 4 sessions (session-constant trap): wildcarded, not matched.
- H03 and H13 are text lines `<MAGIC> (get|put|ping) <1-3 digits>\n`; they differ only in the magic.
- H09 uses three verb/version tokens (AL-HI.01, CX-BYE.3, BT-QRY.2); other verbs may exist unseen.

## Rules (all proposals; none is "no proposal")
| id | pattern(s), raw payload context | literal run | known gaps |
|---|---|---|---|
| H03 | `^WHSP/3 (get|put|ping) [0-9]{1,3}\n` | 7 | verbs limited to the 3 seen |
| H13 | `^FUZZ-V1 (get|put|ping) [0-9]{1,3}\n` | 8 | same |
| H05 | `^\xa5MX-INIT\x00` or `^\xa5MX-PUSH\x00` | 9 | other verbs unseen; length not checked |
| H06 | `^\x11~~vortex~\x00` | 10 | length not checked |
| H08 | `^,NODE-REG\x01\x00` | 11 | length not checked |
| H09 | `^\x14AL-HI\.01\x00`, `^\x14CX-BYE\.3\x00`, `^\x14BT-QRY\.2\x00` (or-group) | 9-10 | unseen verbs missed |
| H12 | `^\x7b\x00kfrm\x01\x02\x00` | 9 | length not checked |

I judged none unsafe: each has a literal run of 7 bytes (H03), 8 (H13) or 9 to 11 (the rest), as the table shows, so false positives on other traffic are unlikely; H03's 7 bytes is the weakest. I did not know which draws are out of scope, so I did not use "no proposal"; the coverage gaps above are where a rule may miss held-out variants.

## Check
Both files load in the Go engine's `signatures.FromJSON` (pinned content pack) with no error. Run on the training pool through the engine's `MatchCounted`: each protocol's 48 messages matched only its own rule (7 x 48 of 336), no cross-matches, for the TCP and the UDP file. This checks syntax and training fit only, not held-out performance. The check used a throw-away copy of the engine in a scratch directory; protocol-detector was not modified.
