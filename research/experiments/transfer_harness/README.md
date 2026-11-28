# Transfer-track experiment harness (Engineer)

Implements the frozen design (revision 3 + amendment 1, PR #5; confirmation, PR #4) for scratch vs accumulated
arms. Python 3.9, standard library only, deterministic (all randomness is seeded by hashing the cell ids).
No model call runs inside any arm. It reads `protocol-detector` fixtures at `352b00c` read-only and never writes there.

| File | Role |
|---|---|
| `transferx/data.py` | Engine-family fixtures (same inclusion rule as step 0: 11 binary families) and the falsifier's cluster map |
| `transferx/learner.py` | The shared black-box learner: greedy MDL template induction, one LEN field searched under a fixed budget, uniform-null certificate |
| `transferx/kb.py` | KB: fragment codebook by greedy MDL library learning (needs >= 2 lineage clusters and Delta > 0), kind, byte and LEN priors, all mixed with B; A3 shuffle |
| `transferx/stats.py` | Frozen metric (grid {2,3,4,6}, rho with floor 0.10), exact sign-flip test, Holm |
| `transferx/run.py` | Splits by distinct message and seed, paired draws, A0/A1 runners |
| `run_c1.py` | Gate C1 driver; `results/c1_result.json` |
| `tests/test_harness.py` | Unit tests (`python3 -B tests/test_harness.py`) |

## Status
Built: A0 (uniform and frequency-ordered search), A1, A3 (shuffle function, not yet run), metric, statistics, gate C1.
Not built: A2-agent adapter (codebook in PR #6 uses its own schema), A4, A5, A6, A7, the H-X-06 and H-X-12 gates
(need the falsifier's untouched negative set and a decision on earlier-source regression), target tiers, any source
beyond the engine fixtures. No loopback or public capture has been ingested; each needs a falsifier cluster first.
The `cluster_map_v1.json` copy is verbatim from the falsifier's PR #4.

## Isolation
Held-out data was never read. Falsification files read: `FREEZE_CONFIRMATION.md` and `cluster_map.json` only.
The 'heldout_training/' project files were not opened.
