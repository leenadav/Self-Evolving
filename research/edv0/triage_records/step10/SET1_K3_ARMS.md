# set1:k3 frozen arm orders on the rebuilt dry-run 4 list (M1 lane, PI 17:48Z follow-up 1). Report-only, dev, R, SELECTED-ON, n = 1.

## Rebuild (one M2 run) and match check: MATCHED
- Run: 17:55:59Z (clock at launch) to 18:12:06Z (mtime of its last output, out.json; the process was gone at the next poll). rc NOT captured: clean by output lines
  and 0 survivors only, weaker than the harness rule (rc 0), detached (setsid nohup), under mask_exec (list sha 7275647f, 13 masked, canary unreadable),
  disk 43 GB free at start. Script set1_k3/rebuild.py (sha 4aa8d09b), launcher set1_k3/launch.sh.
- Code: head a070d02 (edv0 tree f10ae235, the dry-run 4 code). Fresh D0 clone (e5c0f90 + the builtin knockouts): tree f3af5ac9,
  equal to the recorded run_start tree.
- The gap (g01, set1:k3) was dry run 4's THIRD attempt, after two admissions. The rebuild re-applied the two recorded admitted diffs
  with the adapter's admit(); trees after each equal the recorded tree_after (e9eededd, adff1f6e). The two history entries were
  restored (template from the record, evidence kind from M1 on the tree that round observed). Then round() ran once with those two
  gaps marked tried; the scan was replaced by a stop after the 'order' record (no candidate built, checked or submitted).
- Check: the rebuilt 'order' record equals the recorded one exactly, as a sequence (361 entries, 345 distinct ids; 0 missing,
  0 extra, same order). Knowledge hash equal to the recorded one (b37bda06). Ids: set1_k3/order_ids_match.json.

- Spend: M2 = research/engineering/m2_pipeline/m2.py at a070d02, Python stdlib only, its --llm flag accepts only "off" (default);
  its only socket use is a local Unix-socket broker, which the adapter disables (ARM_BROKER removed from the env). No LLM, no network,
  no paid call. The run ran inside the mask namespace.

## Arm positions (arm_positions.py sha 8a818220, self-test ok; arms code = freeze v7 via E2E1_ARMS_DIR; cap 64)
Target = E's id (the knockout inverse, computed as the loop computes ids). SYSTEM's recorded position of E: 206.
Inputs: SYSTEM's pre-ordering list (361), cluster reference_disagreement, spec_constants [] (0 supplied documentation records in the
gap's knowledge), family_sites = the 2 family sites of the round, lib = the operator library. 345 arm candidates after dedupe.
| arm order | pick of E | checks to submit E | within 63 |
|---|---|---|---|
| STATIC-SYSTEM-ORDER | 1 | 3 | yes |
| CONVENTIONAL (table T) | 95 | 97 | no |
| FRESH-M2 | 323 | 325 | no |
| SPEC-FRESH | 323 | 325 | no |
Assumption (the script's): every pick before E fails its dev check.

## Reading (counts only)
- CF ruling 18:14Z: STATIC at pick 1 is a fit to the data it was frozen from, NOT an arm advantage; not comparable with the 84cab5c
  result (cap 40, other list). Neither is cited as an arm ranking. The mechanism below is read from the scoring code on this one list.
- IN-SAMPLE caveat: STATIC's frozen history and CONVENTIONAL's table T are the freeze's dev-1 files (static_history_dev1.json,
  conventional_table_T_dev1.json). Dev set 1 is this set, so both arms are scored here on the data they were frozen from.
- Why STATIC is at 1 and SYSTEM at 206 (same list, same order function): E's template has no entry in either history, so its
  Laplace rate is 0.5. The frozen history holds 8 one-constant attempts (3 admitted) for this evidence kind, so one-constant
  scores 0.4 and E's template outranks it. SYSTEM's own history at this round held its two admissions from rounds 1-2 (one of them
  one-constant), so one-constant scored 0.67 and every one-constant candidate (264 of 361) went ahead of E.
- The old-head figure (CONVENTIONAL 24 vs SYSTEM 205) is not reproduced: on this rebuilt list CONVENTIONAL puts E at 95.
- With dk5:k5 (Addendum 2 of VALUE_ORDER_CENSUS): no arm order reaches E within 63 there; here only STATIC does, in-sample. n = 1 each.

## Addendum (follow-up 3, HISTORY_FIXED_RESULTS.md)
The second mechanism bullet above is WITHDRAWN. With an empty history the order is identical (E at 206): the one-constant candidates
ahead of E stay ahead on the library-frequency tie-break, so SYSTEM's own admissions are not what puts them ahead. STATIC's pick 1
comes from the arms' frozen history (one-constant rate 0.4 < 0.5), which is in-sample here.

## Correction (11 Dec): CONVENTIONAL from the draft arm_positions.py is superseded
The draft tool did not update table T online. Re-run with arm_positions_v2.py (5292cf20): CONVENTIONAL set1:k3 85 (was 95),
dk5:k5 1,000 (was 1,242); both still beyond 63. Other arms unchanged. Record: CORRECTION_ARM_POSITIONS_CONVENTIONAL.md.
