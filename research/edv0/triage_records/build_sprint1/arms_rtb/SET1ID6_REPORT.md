# Arms parity for --replay-timeout-budget: set-1 flag-off identity for the 6 remaining arms (dev, R, flag off, no counted use, no lever)
- Plan REMAINING_ARMS_PLAN fb39f9c8, part A. Runner arms_rtb_runs6.py 5a7c7e71, mode set1id6, CF-cleared (option b, NEW = current main).
- Heads: OLD e391f2c4, NEW 035f8f77 = origin/main at every launch.
  - The edv0 diff is only research/evo/edv0/study/value_source.py, study/value_source_run.py and tests/test_value_source.py.
  - The arms diff covers 11 paths: README, accounting, arm_runner, check_setup, dev_run, evo_shim and 5 test files, all on the CF's reviewed list.
- Provisional: NEW carries #444 and #445, which merged before the KH's falsifier OK. Void if the KH finds a defect.
- Ledger: the set1id6 lines in ledger.jsonl. Outs in out/s1id_<arm>_{old,new}.out.json.

## Launches (each line: window, arms, concurrency, custody)
| launch | window (UTC, 12 Dec) | arms | processes | result |
|---|---|---|---|---|
| batch 1 | 23:24:40 (11 Dec) – 00:06:55 | FRESH-M2, SPEC-FRESH | 4 | void none |
| batch 2 | 00:10:10 – 00:49:40 | FRESH-STRONG, CONVENTIONAL-0u | 4 | void none |
| batch 3, attempt 1 | 00:50:41 – killed | CONVENTIONAL-FLAT, RECHECK-WITNESS | 4 | **VOID**: container restart about 01:16–01:21Z, no output, nothing read |
| batch 3, attempt 2 | 01:22:15 – killed | same | 4 | **VOID**: container restart about 01:53–01:57Z, no output, nothing read |
| batch 3 split (CF 01:58Z) | 01:58:57 – 02:23:27 | CONVENTIONAL-FLAT | 2 | void none |
| batch 3 split | 02:24:57 – 02:43:27 | RECHECK-WITNESS | 2 | void none |
- Container restarts tonight: 3 (about 00:07Z, after batch 1 had finished; and the two VOIDs). Cause **not established**. Memory or load is suspected: both kills hit 4 runs at load about 30. From the split launches on, MemAvailable was logged each minute; its lowest value was 15.30 GB of 16.0 with 2 processes.
- Custody on every non-VOID launch: rc 0, forbidden opens 0, survivors 0, mask confirmed. The load averages per run, at launch and at exit, are in the ledger.
- Disk: batch 1 ended at 29.4 GB free, under the 40 GB guard (the guard is checked at start only). The work dirs were deleted after each launch, once the outs were copied. Every launch started at 43 GB or more.

## Result (two readings side by side, no single PASS)
| arm | d0_tree OLD = NEW | ledger events | search_log | as_cleared (sha16) | strict |
|---|---|---|---|---|---|
| FRESH-M2 | equal f3af5ac90b43ac40 | equal (349) | equal | equal b0ba8b759e1c1656 | differs only on acquisition CPU timing keys (from index 5) |
| SPEC-FRESH | equal f3af5ac90b43ac40 | equal (349) | equal | equal 03330194f8952493 | same (from index 5) |
| FRESH-STRONG | equal f3af5ac90b43ac40 | equal (239) | equal | equal e81748e0f324d072 | same (from index 5) |
| CONVENTIONAL-0u | equal f3af5ac90b43ac40 | equal (257) | equal | equal 11b0520290aa3557 | same (from index 6) |
| CONVENTIONAL-FLAT | equal f3af5ac90b43ac40 | equal (349) | equal | equal 9eab4f3e2ce7ed62 | same (from index 5) |
| RECHECK-WITNESS | equal f3af5ac90b43ac40 | equal (235) | equal | equal dca844dfb78bcf47 | same (from index 6) |
- "Acquisition CPU timing keys" means `acquisition_cpu_s` and `per_item_acquisition_cpu_s`; no other key differs. So every arm is **equal apart from acquisition CPU timing**, not byte-equal.
- d0_tree is f3af5ac90b43ac40… on both heads for all 6 arms, the same as SET1ID's. That is the real-run check of #444's build_d0 refactor on set 1.
- RECHECK-WITNESS got --witnesses (v7 sha aed03c95) on both heads, and its ledger has 189 witness events. Without that argument, which the earlier runners lacked, it would have run with none.
- Out shas, OLD / NEW:
  - FRESH-M2 23a9280b / a7748c94;
  - SPEC-FRESH ca088646 / 7e0febb5;
  - FRESH-STRONG f0015a9f / 0c3f3d66;
  - CONVENTIONAL-0u 7a1553bf / 3045c6f4;
  - CONVENTIONAL-FLAT 5d1eee27 / def2c0fb;
  - RECHECK-WITNESS 7c49149e / cbc1cbb8.

## Not checked
- The timeout path itself. Set 1 has no replay timeouts; only part B (DK5) and the unit tests reach it.
- Wall time as a claim.
- NULL (no search), any set other than set 1, and withheld mode.

## CF
Accepted 12 Dec 02:47Z after re-deriving all 12 out files and the 4 set1id6 ledger lines (ledger 38f17a7c). With SET1ID (CONVENTIONAL, STATIC-SYSTEM-ORDER, same wording after its erratum), the 8 searching arms are covered on set 1 for the real-run flag-off identity.
