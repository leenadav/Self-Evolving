# #443 set-1 flag-off identity, real runs (dev, R, flag off, no counted use)
- Runner: arms_rtb_runs.py 5173c28d, mode set1id, cleared by the CF.
- Ledger: one line in ledger.jsonl (file sha f4c97cfd).
- Heads: OLD e391f2c4 and NEW afa330b1 (arms code). The edv0 tree is the same in both: fecab10b.

## Custody
- rc 0 in all 4 runs; void none; survivors 0; forbidden opens 0 in all 4.
- Mask confirmed in all 4: the canary is unreadable, list 7275647f.
- Free space: 47.7 GB at start, 42.8 GB at end.

## Clock and load (CF condition b)
- Wrapper clock: 14:19:20Z to 15:09:34Z (50.2 min) for all 4 runs together.
- Run wall_s:
  - CONVENTIONAL: OLD 3,012.4 s, NEW 3,012.4 s;
  - STATIC-SYSTEM-ORDER: OLD 2,766.9 s, NEW 2,774.6 s.
- Load: the 4 runs shared 4 cores, with the 1-minute load average at about 28–31 when sampled at 14:40Z and 14:51Z. Wall times are not compared as a claim.

## Result (pass condition fixed in the runner before the run)
| arm | ledger events OLD vs NEW | search_log | normalised out.json (sha16 OLD / NEW) |
|---|---|---|---|
| CONVENTIONAL | equal (227 events) | equal | equal (2b52c6cf193a3263 / 2b52c6cf193a3263) |
| STATIC-SYSTEM-ORDER | equal (73 events) | equal | equal (09554fa17d0c1d8f / 09554fa17d0c1d8f) |

- There is no differing index, so nothing was retried.
- Admissions are the same in OLD and NEW: 3/3 for each arm.
- STATIC-SYSTEM-ORDER's first-gap admission is the known stub-gate wrong admission recorded in LOGO_TABLE_v2's correction. This run reproduces it unchanged; it has nothing to do with this PR.

## Correction to a runner field
- The ledger field `timeouts_in_ledger` (4 and 3) is misnamed: it counts dev events with verdict UNKNOWN.
- With local go test off, a clean replay also gives UNKNOWN: in NEW, 3 of 4 (CONVENTIONAL) and 3 of 3 (STATIC-SYSTEM-ORDER) are submittable replay passes.
- **Replay timeouts in these runs: 0.** No adapter `replay` cost entry reached 290 s, against the 300 s timeout.
- So set 1 never exercises the timeout path, as the plan expected. The stop itself is covered only by the unit tests.

## Coverage (CF condition a)
- Real-run identity: CONVENTIONAL and STATIC-SYSTEM-ORDER only.
- The other 6 searching arms are covered by the golden toy ledgers (all 9 arms) and are NOT CHECKED in a real run.

## Rule for the DK5 OFF runs (fixed now, before they run)
A replay timeout is a dev event with verdict UNKNOWN and submittable false, cross-checked against an adapter `replay` cost entry of 290 s or more. The two counts are reported side by side, and the conditional N3 rule uses the smaller of the two.

## Erratum (11 Dec, about 23:30Z; agreed with the CF)
- The plan (ARMS_PARITY_PLAN_RTB §2 step 2) said the normalisation removes only cpu_s, elapsed_s and gate_cpu_s. The cleared runner (5173c28d, as its docstring says) dropped every key containing "cpu" or "elapsed", and so also `acquisition_cpu_s`. The CF's acceptance read the plan's wording, not the runner's.
- **as_cleared reading** (the runner's rule): equal for both arms, as in the table above.
- **strict reading** (only cpu_s, elapsed_s and gate_cpu_s dropped), measured on the same out files: both arms differ ONLY in acquisition CPU timing keys. That is `acquisition_cpu_s` in the ledger events, from index 6, and `per_item_acquisition_cpu_s` and `items[].acquisition_cpu_s` in the readout.
- So the identity claim is "**equal apart from acquisition CPU timing**", not "byte-equal". A strict-only equality cannot hold for runs that measure CPU time, so this is not a defect of the flag-off identity.
