# DK5 g05 replay-timeout census (Engineer, 11 Dec 2026). Rule: RULE_0ecb1f4c.md (Amendments 1 to 3, CF-cleared; fixed before any result). Report-only, dev, R. Counts and gap labels only; no lever.
Source: the Loop lane's kept PR B OFF-arm ledger ab_off_run.jsonl (sha8 194eb050, 1,324 records, byte-equal to the original per the PI), not a fresh run. It carries no per-record wall_t (8 records only), so recorded loop time = 300 s per timeout (the loop's run_cases cap per chunk call); 13 x 300 s = 65 min, matching run 6.
## S1 and controls
- C1: 13 replay_timeout records in the ledger, all on g05 (as recorded). C4: the 13 candidate ids were regenerated from the ledger (g05 sites, 8 knowledge_in records, D0 tree 0b52fb42, the loop's operator_candidates) and match: 13 of 13 rebuilt. The regeneration lacks 200 of the 2,553 recorded order ids (other sources); "not needed here".
- Operator: 13 of 13 are one_atom_replace (the replace-one-compared-literal edit); order positions 3 to 57 of 2,553 (all early in the list).
- C2: the unmodified D0 build has 0 of 2,304 dev inputs over the 5 s cap in 3 passes (max 0.55 s per input, about 166 s per pass).
## S2 to S4 (per-input cap 5 s, 3 passes, 2,304 inputs; chunk = 400)
- S3 classes: HANG-MANY 13 of 13 (HANG-ONE 0, SLOW-ALL 0, INTERMITTENT 0, NOT-REPRODUCED 0, OTHER 0, not rebuilt 0).
- Every candidate: 64 inputs over 5 s in all 3 passes, 0 intermittent; all other inputs under 0.18 s (max). The 64 inputs are the same set for all 13 candidates (1 distinct set), spread over chunks 1 to 6 of 6 in the loop's order (the first one at input position 34). The hang reproduced deterministically in 3 of 3 passes for 13 of 13.
- S2b: the first 8 always-hanging inputs of each candidate re-run at 60 s: 104 of 104 also over 60 s (cap on S2b is the CF's cost amendment, declared after seeing one candidate's count).
- S2c: the first chunk with a hanging input replayed at the loop's 300 s: 13 of 13 timed out (300 s each).
- S4: time a 5 s per-input cap needs to flag a candidate (work done before the first hanging input plus 5 s): 7 or 8 s per candidate, sum 92 s over the 13; recorded loop time 300 s per timeout, sum 3,900 s. A 5 s cap flags earlier for 13 of 13.
## Scope and caveats
- Offline replays on a copy of the D0 tree with each candidate's build, dev inputs only (n = 2,304), 3 parallel replays, sequential pass; machine load average at pass ends 0.0 to 11.7 (4 cores; the high values were at the start of the first passes; the cause is not established). The container was reset twice during the run and the census resumed from saved stages (baseline and per-stage results are saved; the ledger shows two restart lines); no stage was mixed.
- This is not a test inside the loop. It says: for these 13 candidates, a per-input cap measured offline would have flagged each within 8 s of replay work, because the hang is on the same 64 dev inputs every time. It says nothing about other candidates, the detector, the gate, or what the loop should do. A cap is not a lever; any use is a separate plan with the CF's clearance.
## Provenance
Ledger copy ab_off_run.jsonl 194eb050; scripts: regen.py 522f1684, census.py 1f0b2e04 (census.py was extended during the run to save stages; the logic of S2 to S4 did not change); ledger.jsonl (this run, clock 13:17Z to 18:44Z, rc 0), summary.json, regen.json, SHA256SUMS.
