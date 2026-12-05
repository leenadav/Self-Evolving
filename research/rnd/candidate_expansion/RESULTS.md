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

## Follow-up: the other open dev knockouts, probe triage and widened coverage (4 Dec, evening)
dk3, dk4 and dev sets 1-2 are burned construction sets; results here are construction-set findings (R, dev-derived), not blind evidence.
Same settings (`dev_run.py --threshold-search tree --cand-cap 64 --base e5c0f90`, stub gate, PYTHONHASHSEED=0). Files in
project files `edv0/threshold_search/dev_loop_*.json` and `.run.jsonl`. Checks per gap: observation, probe, dev check,
submission = 4.

| dev set | gap | frozen loop | threshold search (tree) | + probe triage | + widened traffic (2b) |
|---|---|---|---|---|---|
| dev_knockouts_3 | dk3 gap A | inverse at position 51; 673 checks (frozen order) | **admitted, 4 checks**, value 8 (the true fix) | | |
| dev_knockouts_3 | dk3 gap B | true bound never generated | **admitted, 4 checks**, value 249 (tight bound; not the true bound) | | |
| dev_knockouts_2 | ko-rip-version | triage: insufficient evidence | triage: insufficient evidence | **admitted, 4 checks**: `(version != 1 && version != 2)`, the true fix | same |
| dev_knockouts_2 | ko-rpc-opaque-bound | no gap (0 dev inputs change) | no gap | no gap | **admitted, 4 checks**, tight bound (not the true bound) |
| dev_knockouts_4 | ko-4 | triage: insufficient evidence / abstain | same | 64 checks, 61 built, all dev-invalid (a route fix, not a guard) | |

dk3 note: the first attempt was cut by the job time limit after gap A was admitted; the rerun resumed on the same clone,
where gap A's fix was already admitted, and closed gap B. The stub gate for dk3 and dk4 has no separate holdout (it
replays the dev traffic), so those admissions say less than dev set 1's and dk2's.

**Probe triage** (`--probe-triage`, opt-in): waives only the triage sample floor (8), and only when the probe certifies a
suspect guard. ko-rip's gap had 1 sample; the waiver let it reach construction, and the true fix was the first candidate.
**Widened coverage** (`dev_gaps/len_mutate.py`): ko-rpc changes no classification in the parity fixtures (only the
malformed reason of `stream/messaging-44-onc-sys-gids`). Growing length-prefixed fields of the 21 ONC RPC dev inputs gave
564 mutants; 99 are identified as onc-rpc by the base detector and kept; 9 of them (3 dev, 6 holdout) flip under the
knockout, so a gap forms. Traffic: project files `edv0/dev_traffic_2b/` (dev_traffic_2 + the kept mutants).
Tight bounds differ from the true constants: they fix every dev input and are the first candidate. Checked as the real
gate checks (dev, local): 0 of 7,474 frozen cases change against the base, and the parent-relative go test shows no
regression, because the reference boundary tests they still fail already fail on the parent. So the gate does not tell a
tight bound from the true one; the Gate lane is confirming on its real gate. Admission is unchanged here.

## Route search (opt-in, 4 Dec, night)
dk4's knockout makes a dispatcher return the wrong family, which no guard edit expresses. `--route-search` (with
`--threshold-search`, run/route.py) reads the probe's suspect guard sites, takes the family literals their functions name
that some route line returns, and proposes each such route line swapped to the gap's family (supplied label). No extra
check: the probe is shared.

| dev set | gap | threshold search + probe triage | + route search |
|---|---|---|---|
| dev_knockouts_4 | ko-4 gap 1 | 64 checks, 61 built, 61 dev-invalid, not admitted | **admitted, 12 checks** (5 built; the 3rd route proposal is the true fix; tree equals the base), gap 2 closed with it |
| dev set 1 | ko-tplink (registration) | already admitted by `operators.library_register`, routed first, 4 checks | same (no route proposal) |

## Dev scorecard: every new opt-in flag vs the frozen loop (5 Dec)
All open dev knockout sets, construction-set / R, dev-derived (dk3 and dk4 are burned blind sets used as dev data; route
search was written after dk4's failure, for its knockout shape). Same base e5c0f90, cap 64 checks per gap, stub gate,
PYTHONHASHSEED=0, `--need 99` so every gap is tried (new `dev_run.py --need`, default 2 unchanged). Frozen = no new flag,
original traffic. All flags = `--threshold-search tree --probe-triage --route-search`, with dev set 2 on dev_traffic_2b
(field-length generator). Checks = binding checks charged to the gap. Gap labels only.

| gap | frozen: outcome (checks) | all flags: outcome (checks) | fix admitted with all flags |
|---|---|---|---|
| S1-a | admitted (42) | admitted (4) | true fix |
| S1-b | admitted (41) | admitted (4) | true fix |
| S1-c | dev-invalid, 62 built (63) | admitted (4) | true fix |
| S2-a | triage stop (1) | admitted (4) | true fix |
| S2-b | no gap formed | admitted (4) | tight bound, not the true bound |
| S3-A | cap reached, 48 built (49) | admitted (4) | true fix |
| S3-B | dev-invalid, 62 built (63) | admitted (4) | tight bound, not the true bound |
| S4-1 | triage stop (1) | admitted (12) | true fix (a second S4 gap closes with it) |

Totals over the 8 knockouts: gaps observed 7 -> 8; admitted by the stub gate 2 -> 8; checks 260 -> 40 (stub gate,
cap 64). The 2 tight bounds (S2-b, S3-B) are false admissions by criterion v2, so correct admissions are 2 -> 6 of 8.
"True fix" means the tree after admission equals the base (dev-derived, R), not a real-gate result.
After all flags, every tree equals the base except the two tight bounds (and a blank line where a registration returns).
The stub gate admits on the dev check; none of this says what the real gate would admit (holdout gain over frozen cases is
not measured here).

## Observation reach and an edge-seeking input generator (5 Dec)
`reach.py` builds one probe of the BASE tree over all 747 eligible rejecting guard terms and replays every dev input. A
knockout that tightens a bound is visible only if some accepted input sits on the new edge. On dev_traffic (711 inputs):
464 bound terms, 309 reached, the edge hit at 58 and the halve band at 94. dev_traffic_2/2b and the field-length generator
applied to every family move these by at most 1.
`dev_gaps/edge_mutate.py` rewrites inputs that reach an un-hit edge: the term's observed value, found in the input as a
1/2/4-byte integer, is set to the edge (or the middle of the halve band); a `len(...)` term pads or cuts the input. A mutant
is kept only if the base detector still identifies it as its own family (`len_mutate.py keep`). Two rounds on dev_traffic
(2,116 mutants, 423 kept, 213 on the dev split): edges hit 58 -> 78 -> 89 of 309 reached bound terms, halve bands
94 -> 108 -> 112. Reached terms stay at 309: reaching new guards needs inputs of new shapes, which this does not make.
## Full-coverage dev traffic (5 Dec, morning)
Why 247 of 747 guard terms are never reached: make_traffic.py keeps every case of the dev families but only a 1/4 control
sample of the other families' parity cases, so 3/4 of those families' inputs are left out (whole families such as TLS
and DTLS are absent from dev_traffic). `make_traffic.py CASES OUT - BASE all` (new, opt-in; the default and `by-label`
outputs are byte-identical to before) takes every stream/datagram case of the same frozen parity file, with the same
deterministic dev/holdout split: 2,526 dev rows, 2,519 holdout (1,681 distinct dev inputs after the adapter's dedup).
Project files `edv0/dev_traffic_full/` (with SHA256SUMS).

| dev traffic | terms reached (of 747) | bound terms reached (of 464) | bound edges hit | halve bands hit | `!=` values hit |
|---|---|---|---|---|---|
| dev_traffic (1/4 sample) | 500 | 309 | 58 | 94 | 188 |
| + 2 edge-mutation rounds | 500 | 309 | 89 | 112 | 188 |
| full | 608 | 376 | 88 | 128 | 229 |
| full + 2 edge-mutation rounds | 608 | 376 | 120 | 153 | 229 |

So a boundary knockout on 120 bound terms is now visible on dev traffic (58 before), and any knockout at all can be
seen on 608 terms (500 before). Still unreachable: 139 terms. 1,374 parity cases need a hint or a non-default config
(the adapter replays with the default config), and 9 families appear only there; the 1,055 session cases are not
replayed either. Reaching those needs an adapter change, so it is not done here.

## Scorecard on wider dev traffic (5 Dec, midday)
Each set's own dev traffic + full-coverage traffic + 2 edge-mutation rounds (dedup by input id; ~2,830-2,860 rows), holdout
= the set's own holdout + the full holdout; all flags, cap 64, stub gate, `--need 99`. Gap labels only; R, dev-derived.
- Full-coverage traffic ALONE (without each set's own targeted inputs) observes fewer knockout gaps (the length-grown and
  blind-set inputs are not in the parity file), so wider traffic is an addition, never a replacement.
- With the union: 7 of 8 knockouts admitted by the stub gate as before; dk4's inputs split into two M1 gaps (5 + 2
  inputs), each under the triage floor, and each gap's probe counted the other gap's broken inputs as correct, so no
  guard was suspect and the waiver never fired. With PR #406's fix: dk4 admitted (48 checks; the tree equals the base),
  so 8 of 8 admitted by the stub gate (the 2 tight bounds remain false admissions by criterion v2: 6 of 8 correct).
- 3 further gaps appear on the wider traffic in every set, including the knockout-free dev set 1 tree: they are base-tree
  disagreements, not knockouts, and stop at triage (insufficient evidence) in 2 checks each.
- With the union holdout, the tight bounds are still admitted: the holdout gain check does not separate them either.
