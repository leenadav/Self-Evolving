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
| `transferx/gate.py` | H-X-06 / H-X-12 gate machinery (F-5 limits), evaluates a set it is handed; registered in `GATE_REGISTRATION.md` |
| `transferx/split.py` | Dev split (tuning / reporting halves) and the one-reporting-run-per-learner-hash ledger |
| `run_pc.py` | Positive control (v2c) |
| `transferx/ecert.py`, `learner3.py`, `kb3.py`, `run3.py` | Experiment E: matcher and exact certificate, learner v3, E KB, driver (`E_REPORT.md`) |
| `tools/validate_cert.py` | Brute-force and Monte Carlo validation of the E certificate (numpy; validation only) |
| `run_e_tuning.py`, `run_e_pc.py` | P-E1a and PC1/PC2 on the tuning half |
| `tests/test_harness.py`, `tests/test_gate.py` | Unit tests (`python3 -B tests/test_harness.py`) |

## Status
Built: A0 (uniform and frequency-ordered), A1, A2-agent adapter (7 of 25 primitives map), A2+, A3, A4, A5, A6, A7, metric, statistics, gate C1, learner versions v1 and v2a-c.
Built, not run: the H-X-06 and H-X-12 gates (`transferx/gate.py`; no untouched negative set exists)
(need the falsifier's untouched negative set and a decision on earlier-source regression), target tiers, any source
beyond the engine fixtures. No loopback or public capture has been ingested; each needs a falsifier cluster first.
The `cluster_map_v1.json` copy is verbatim from the falsifier's PR #4.

## Isolation
Held-out data was never read. Falsification files read: `FREEZE_CONFIRMATION.md` and `cluster_map.json` only.
The 'heldout_training/' project files were not opened.
