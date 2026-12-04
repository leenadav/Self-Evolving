# Threshold search in the EDv0 loop: dev results (4 Dec 2026)

Open dev sets only: dev set 1 (ko-tplink, ko-lifx, ko-tacacs, traffic `dev_traffic/traffic_dev.jsonl`) and
dev_knockouts_2 (ko-rip-version, ko-rpc-opaque-bound, traffic `dev_traffic_2/traffic_dev.jsonl`), base e5c0f90.
No gate, no holdout, no sealed or hidden data. Tool: `ts_dev.py` (this folder), `--scope tree`, labels supplied,
PYTHONHASHSEED=0. It runs the loop's own `Run.localize` and `Run.threshold_candidates` on every M1 gap that holds an
input the true inverse E changes back, then dev-checks (replay only, as MS-1's S5/IN-dev) the proposals.
Raw output: project files `edv0/threshold_search/ts_set1.json`, `ts_dk2.json`.

Cost of the search per gap: 1 probe build (748 eligible guard terms in go/internal, all in one build) and one replay of
the gap's positives (3 to 182 inputs). Charged as 1 check.

| knockout | MS-1 stage before (frozen loop) | gap triage | E proposed? | E position | dev check of E |
|---|---|---|---|---|---|
| ko-lifx (`len < 37`) | not reached (outside the cap walk) | missing_capability | yes (tight bound 36) | 1st of 9 | passes |
| ko-tacacs (`!= 0xc0`) | not reached (outside the cap walk) | missing_capability | yes (value set {0xc0, 0xc1}) | 1st of 1 | passes |
| ko-rip-version (`version != 2`) | observation | insufficient_evidence (both gaps) | yes, in both gaps | 1st of 1 | passes |
| ko-rpc-opaque-bound | observation | no gap: the dev traffic changes 0 inputs | n/a | n/a | n/a |
| ko-tplink (registration) | localization | missing_capability | no (not a threshold move; library_register's job) | n/a | n/a |

Reading: on the two gaps the loop triages as missing capabilities with a threshold-shaped fix, the true fix is now the
first candidate: probe + one dev check, instead of rank 88 of 881 (lifx, f4c) or outside the cap. For ko-tacacs and
ko-rip the probe found E in gaps where the localiser's site list did not cover it (site rank none), so the tree scope
also does location. False proposals: 9 + 1 + 2 + 1 + 1 = 14 proposals in total, every first proposal passed dev.
Still open: ko-rip is blocked by triage (2 changed dev inputs; triage needs more evidence) and ko-rpc by observation
(no dev input reaches the knockout). Neither is a candidate-generation problem; changing triage is not done here.
Descriptive only: 5 dev knockouts, not drawn by the hidden-gap rule; a count from 1 gap is not a rate.

## End-to-end dev loop (dev set 1, cap 64)
`run/dev_run.py --threshold-search tree --cand-cap 64 --base e5c0f90`, stub gate on the dev holdout (not the isolated
gate), PYTHONHASHSEED=0. The run met its stop rule after 2 gaps: **ko-lifx admitted with the true fix `len(data) < 36`
in 4 checks** (observation, probe, dev check, submission), then ko-tplink admitted by the routed registration in 4
checks. For comparison, the frozen loop on the same dev set (f4c, cap 200) ran out of budget on ko-lifx at 161 checks
with the true fix at rank 88. Stub-gate admissions are dev evidence only; the real gate was not used.
Files: project files `edv0/threshold_search/dev_loop_tree_cap64.json` and `.run.jsonl`.
