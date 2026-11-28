# B-AGENT rules: custody record (independently agent-authored, not human-authored)

The rules for the falsifier's B-HUM draw were moved to the falsifier's custody on 2026-11-28 with Lee's approval, because spelling out the training-pool magics in a repository the M lane can read would make the M-versus-B-AGENT comparison non-blind (PI review of PR #6). Only the hashes are committed.

| File | sha256 |
|---|---|
| bhum_agent_tcp.json | 9b42946e4aea27d3519e38d7924946df87ab3acfb18c10a553a46a65885429fc |
| bhum_agent_udp.json | ad1230988382593d32fe0be353f017d514d1dcca61929d74b2971755d7099efe |
| rules README (per-protocol table) | 6b4241f25d03989f57a0bcf630abd4c6f578ab855466155981a1833304b31bc8 |

The falsifier recomputed all three hashes from the handed-over files and confirmed custody (copies verified, handoff folder deleted).
Draw: H03, H05, H06, H08, H09, H12, H13. Seven rules, all proposals ("no proposal" used for none). Time: about 15 minutes for the whole draw, not timed per protocol. Reported as B-AGENT, never B-HUM.
Rule bytes remain reachable in the history of the closed PR #6 (`refs/pull/6/head`); treat that as already exposed when judging leakage, and note it was never read by the M lane as far as this author knows (no evidence either way).
