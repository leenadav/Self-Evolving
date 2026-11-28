# Cycle-1 K bundle (K2 to K5), ready to hash at close-out

Author: Engineer. Sources: PI D-054 and D-059; `contracts/falsification/PREREG_CYCLE2_3_JOINT.md` §10. Status: **draft for the close-out, not yet hashed into the record.**

## Contents

**K1 is not in this bundle (D-059).** For cycle 3, K1 counts only if arm K's own proposer produces it during cycle 2.

| Item | File | Content |
|---|---|---|
| K2 | `k2_site_order_priors.json` | the order cycle 1 used to localise its gap, with the counts that decided it |
| K3 | `k3_template_heuristics.json` | how cycle 1 chose its rule body (exact constants, `len_in` as a set) and its controls |
| K4 | `k4_query_and_evidence_stats.json` | verifier queries, timings and resource ratios from cycle 1 |
| K5 | `k5_failure_memory.json` | the cycle-1 rule-level and mechanism-level failures, with their fixes |

## Making the manifest

`make_manifest.py` writes `MANIFEST.json`. For each item it lists the files with their sha256 and the item's production cost. The bundle hash is the sha256 of the canonical manifest (sorted keys, no spaces).

Every production cost currently reads `PENDING harness log`. #88 §10 item 6 says costs come from the harness's own logs, so until then each item carries only a git-timestamp proxy, labelled as a proxy. Once the harness owner has the costs, they run `python3 -B make_manifest.py --costs COSTS.json`, and the final hash is taken at close-out.

The PI writes the predicted saving from this manifest before cycle 2.
