# B-AGENT baseline: frozen

Source: Self-Evolving PR #6, commit `706fb6ee905e759f61e145e182f619d264ff563d`, directory `research/baselines/agent_authored/rules/`. Label: **independently agent-authored, not human-authored**. It is never reported as B-HUM.

I fetched the commit with git and hashed the files:

| File | SHA-256 |
|---|---|
| `README.md` | `4465973d51542add11a664b92e450e6e161a9873b494d6c08aa6f1b19cade193` |
| `bhum_agent_tcp.json` | `9b42946e4aea27d3519e38d7924946df87ab3acfb18c10a553a46a65885429fc` |
| `bhum_agent_udp.json` | `ad1230988382593d32fe0be353f017d514d1dcca61929d74b2971755d7099efe` |

Combined (README, tcp, udp concatenated in that order): `2da0ba6a261957f80ca2b4f2b6f301d142f15be2a4fca588c5aefe1241a5fd81`.

Any later change to these rules is a new baseline with its own hash; the frozen one stays in the comparison.

## What the baseline is

Seven proposals, one per drawn protocol (H03, H05, H06, H08, H09, H12, H13), all anchored literal-prefix patterns with literal runs of 7 to 11 bytes (an or-group for the multi-type protocols; session-constant fields wildcarded). No "no proposal" answers. The frame has no UDP protocol, so the UDP file is unused unless a UDP commitment exists.

## Notes for the evaluation plan

1. **The out-of-scope check did not test abstention.** Two of the seven draws are out of scope (they are never consulted by the unchanged engine), but they have a long literal prefix, and the agent was given only the pools and the signature documentation. Nothing in those inputs says which first bytes the router sends to a text parser, so the agent could not know. The two out-of-scope rules therefore measure **reachability**, not the agent's abstention. Under variant A they are expected to score zero recall because they are never consulted; under variant B they become a direct test of eligibility.
2. **Per-protocol time was not recorded** (about 15 minutes for the whole batch). Minutes are reported as "under 15 per protocol, not individually timed". The baseline therefore says nothing about authoring cost per protocol.
3. **Training fit only.** The agent's own check shows each protocol's 48 training messages match only its own rule. That is not held-out performance.
4. **Forecast, recorded before any run:** on held-out sources of the in-scope protocols, B-AGENT recall is at least 0.95 for at least four of the five (probability 0.9), because each protocol has a stable magic that a second generator keeps. If that holds, B-AGENT equals B1 in this frame and a learner cannot show value over it there; the interesting cases are those where the constant is short, positional or session-dependent.
5. **Known gaps the agent itself listed:** length fields are not checked (the signature language cannot test them), and verbs seen in the pool only.
