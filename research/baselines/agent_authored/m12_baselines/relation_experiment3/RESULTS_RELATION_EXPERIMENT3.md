# Relation experiment 3: results (as pre-registered; prereg sha256 fae95de9…0101b)

75 tasks (seed 11; 15 per kind K5 to K9), zero LLM spend, no hidden data read. `results/rows3.json` sha256 `94d25610fea6210a29ad1fda42417da50cfe6cb7a3232f8f38c31eb69e683af4`; `results/analysis3.txt` is the output of `analyse3.py`.

**Verdict (primary, K5 to K8, 60 tasks, budget 600,000 message evaluations): SEARCH ADMITS THE NEW TYPE AND IT HELPS.** Room gate passed (oracle minus blind coverage 0.875, CI [0.81, 0.93]).

| Arm | coverage within budget | median evaluations to accept |
|---|---|---|
| A blind enumeration | 0.125 | 1,836,930 |
| B current learner | 0.125 | 1,836,930 (it admitted no trailer relation) |
| D primitive search | 1.000 | 7,673 (discovery plus gate) |
| P placebo (shuffled byte order) | 0.117 | 1,840,686 (found nothing) |
| BS oracle | 1.000 | 1,740 |

D minus A coverage 0.875 (CI [0.81, 0.93]); D minus P 0.883 (CI [0.82, 0.93]); D equals the oracle in coverage and is about 240 times cheaper than A in evaluations where A succeeds. In every (kind, layout) dataset the search recovered the true expression on dev traffic (about 4,500 to 7,400 evaluations) and the placebo found nothing; it never read the target byte it predicts.

What bounds the claim:
- **Control K9 (CRC-8, outside the vocabulary):** D 0.000, equal to A and B; only the oracle covers it. The search stops exactly where its vocabulary stops.
- **Budget matters:** at 4x the budget A covers 0.617 and the D-A gap falls to 0.383; at 16x A covers all 60 tasks and the gap is 0. The advantage is cost, not reachability, within this vocabulary: a blind enumerator that is given the gate-check budget eventually finds the same fix, about 240 times later. That is the result for a space of 9,000 candidates; a larger space widens it, a gate that stops early narrows it (the prereg charges every check in full).
- **Vocabulary by construction:** K5 to K8 were built from the PI's examples and two compositions, inside a vocabulary I wrote; this is a test that composition search finds a type a fixed-family learner lacks, not open-ended discovery. Only trailing-byte relations, one constant and depth 2.
- The learner's own compute is not charged to B (favours B). B equals A here because the learner admitted only the inner layout's length relation for these tasks.
