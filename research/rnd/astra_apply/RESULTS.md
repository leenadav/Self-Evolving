# Applying Astra's results to EDv0's check budget (dev data only)

2 Dec 2026. Research code only: the frozen EDv0 code (`research/evo/edv0`, freeze f0de126) is imported read-only and
nothing in it changes. Data: `dev_knockouts_3` dev traffic and knockouts (no gate, gate holdout never read). Every
mailbox result cited here is labelled EXPERIMENTAL ONLY by Astra; nothing below accepts a conclusion of Astra's.

## Assumption check

| Astra result (issue #392) | Assumption it needs | Holds in EDv0? |
|---|---|---|
| Cost-variance stopping events, 7330669230 | random outcomes; estimating a rate difference | No. A witness recheck is a deterministic replay with a pass/fail verdict. There is no variance to trade. |
| Adaptive intervention design, 7336005417 / 7336058391 / 7336131224 | upstream multiplicative actuation of triangle weights; calibrated edge means | No. The detector has no such actuator, and verification needs no causal decoding. |
| Optimal attempt cap with unknown frequency, 7329182150 | iid Bernoulli successes; failures carry no information | No. Candidates are a ranked list with one inverse at a fixed rank, not exchangeable draws. |
| General lesson (7330669230): a pilot pays for what it observes; selection data is not independent evidence | — | Yes. The adaptive policy below learns kill rates only from rechecks it has already been charged for. |

## What the code says

`_scan` rechecks every stored witness on a candidate before its dev check. `dev_verify` replays every dev input
against the same anchor, and a witness is one of those inputs. When no admission has happened since the witness was
stored, a witness recheck fails only if the dev check also fails, with one exception: a witness on an input that the
anchor itself gets wrong. In that case the recheck rejects candidates for an input outside the gap.

## Dev evidence (verdict table, 64 candidates per gap, 49 witnesses x 116 builds)

- The table reproduces SYSTEM's order exactly: 3615 candidates for gap A and 717 for gap B, identical to the dk3 ledger.
- The frozen policy replayed on the table at cap 200 gives 174 checks with 160 rechecks for A, and 144 checks with 140
  rechecks for B. That is exactly the dk3 run.
- Subsumption, measured: a witness rejected 43 of 116 builds, and every one of those 43 was also dev INVALID.
  No witness rejected a candidate that passed the dev check. All 49 witnesses pass on the inverse.
- The gap A inverse (the knockout's one-literal edit reversed) is at position 51. Its dev verdict is UNKNOWN with replay pass, so it is
  submittable under the frozen rule. Gap B's inverse is not in SYSTEM's list.

Checks to reach the first submittable candidate in gap A (CF unit table; core recheck kept unless stated):

| policy | cap 64 | cap 200 | uncapped |
|---|---|---|---|
| frozen (witnesses first) | stops at rank 8 | stops at rank 18 (dk3) | 673 checks (640 rechecks) |
| dev check first, witnesses only on a dev pass | stops at rank 51 (the core recheck of 48 witnesses does not fit) | 100 | 100 |
| cost-aware adaptive order (kill rate per unit cost, paid estimates only) | same as dev-first | 100 | 100 |
| dev check first, no driver or core recheck | **52, reaches the inverse** | 52 | 52 |

Gap B finds no submittable candidate in its first 64 under any policy. Its problem is acquisition, not budget.

Costs: the table took 116 builds plus dev checks (332 s wall), plus acquisition (3248 s and 3890 s CPU for A and B),
which is paid once, as in the run. The reordering policies add no observations and no pilot.

## Gap B (the true constant)

The dev traffic does not contain the true constant or any input close to it, so no observation-only construction can
identify that bound from this data. In the clone, the true constant appears only (a) in the error string beside the
knocked-out literal, which is a knockout residue, and therefore a generator leak until the falsifier rules on it, and
(b) in an unrelated sentence of PROTOCOLS.md. None of Astra's measurement-construction results remove that
limit: they assume controlled inputs that EDv0's passive dev traffic does not provide.

Files: `verdict_table.py`, `policy_sim.py`. The table contains input bytes, so it is not in git. It is at
`/mnt/project-files/astra_apply/verdict_table.json` (sha256 dec6bb1849e45aa3...), with the replay output in `sim.jsonl`.
