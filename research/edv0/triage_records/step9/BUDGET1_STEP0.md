# BUDGET-1 Step 0 (PLAN_BUDGET1.md rev 1, 98aad7c3): report-only, recorded rows, no build, no run
Dev, R. Knockout identity used offline for scoring only. Gap labels only.

## 0a. Snapshot / store sizes per reserve-bound unit
| unit | budget left after the dev check | snapshot | store at guard | overlap | stored by the passer itself | reserve today (snap + store + 1) | reserve with memo (store + 1) |
|---|---|---|---|---|---|---|---|
| dk3:k1 (run 2, old head) | 15 | 25 | 25 | 25 (100%) | 0 | 51 | 26 |
| dk5 g01 = k3+k4 (run 6) | 58 | 35 | 35 | 35 (100%) | 0 | 71 | 36 |
Overlap is 100%, trivially (the store only grows and the passer stored nothing). Stop rule (< 90%): not triggered.
With the memo: dk3:k1 26 > 15 still does not fit; g01 36 <= 58 fits (as the plan predicts).

## 0b. Driver vs core verdicts on the same (witness, candidate)
- Source: every non-void recorded loop ledger with witness_recheck records: 10 runs (5 b6 flag-off evidence runs in
  threshold_search/cf_evidence, set1 dry runs 2 and 4, and the three pre-fix "dk4"/"dk5" supplied loops that ran on the set1
  knockouts). Pair key: (witness id = payload hash, candidate_id); within one run a candidate_id names one build, so it stands for
  the artifact sha (the ledger records the candidate id, not the artifact sha, on recheck records).
- Denominator: 281 pair records with both by="driver" and by="core"; 43 distinct pairs; 2 distinct candidates; 24 distinct witnesses;
  ONE set and one loop tree (f3af5ac9, set1 builtin knockouts), all on the old heads.
- Disagreeing pairs: 0 of 281 (0 of 43 distinct). Stop rule: not triggered. 43 >= 20, so by the plan's threshold this counts as tested.
- Limit, stated plainly: every one of the 562 verdicts is VALID. No pair has an INVALID or UNKNOWN verdict, so the records say nothing
  about whether a non-VALID recheck repeats. The data are 2 candidates on 1 set. The plan's build-time sandbox test (replay each
  witness twice on one artifact) is still the direct test of that.

## 0c. Class of g01's check-6 dev-passer (classes defined in the plan before looking)
- Method: offline enumeration of one-literal replacements at g01's 6 localized sites (from the loop's localize record) with the
  42 integer values in g01's recorded knowledge, building each diff in the adapter's unified-diff format (checked equal to difflib on
  the first edit) and matching "o" + sha256(diff)[:16]. 50,168 diffs tried. Control: the same search finds E of dk5:k3.
- Result: exactly one match. The dev-passer edits the same line and the same literal token as E of dk5:k3, with a different constant.
- Class: TIGHT (same site, different constant). Not true (its diff text differs from E's; ids differ). Diagnostic only; it does not
  steer the lever. If Step 2 submits it and the stub gate admits it, that is a false admission by criterion v2.
- The constant values are not written here (public-text rule); they are in the lane's scratch output only.

## Disclosure (lane error during 0b)
To find the ledgers, the lane listed every run.jsonl under the edv0 project folder and its own scratch, and grep-counted the string
"witness_recheck" in them. That list included the three VOID DK5 run dirs (void_dk5_run3/4/5), so the grep read those files. Only a
match count came back, and none of the void ledgers had a match (they were dropped from the printed list). Nothing else of them was
read; they were then excluded from every computation above.

## Stop rule
(a) overlap 100% (>= 90%): pass. (b) 0 disagreeing of 43 distinct pairs: pass, with the VALID-only limit above. The build waits for
the CF's review.

## 0d. One stub-gate evaluation of g01's dev-passer (CF 23:02Z, PI rule fixed before the result)
- What ran: dev_run.holdout_check (the same function dev_run uses for --gate stub), on a copy of DK5 run 6's D0 clone (tree 0b52fb42),
  with a fresh gate adapter on the DK5 holdout traffic (R-label), for the diff whose id is o6a6acb5abfa3d7b1 (rebuilt from the 0c match
  and checked equal by id). No loop run; no code change (script: lane scratch g0d_gate.py).
- Times (clock / file mtime): started 23:03:10Z, result written 23:03:26Z.
- Custody: unshare -r -m + mask_exec (list sha 7275647f, 13 masked, canary unreadable, list file hidden, needed paths 6 ok); Python
  audit hook: 5,685 opens, 0 forbidden. NOT CHECKED: opens by the Go build/replay subprocesses (as always).
- Result: ADMITTED by the stub gate, reason class "ok" (on the holdout, at least one labelled input becomes correct and none
  regresses). Result file BUDGET1_STEP0D_result.json.
- Reading (pre-stated rule): the dev-passer is TIGHT (0c), so this is a false admission by criterion v2. With the memo, g01 would
  submit it and the stub gate would admit it: the lever adds 0 true closures and 1 false admission on g01. Per the PI's fixed rule,
  BUDGET-1 stops here. SELECTED-ON (the units were chosen by the census).
- Name-blind scan (family names collected from the dk2/dk3/dk4/DK5 loop ledgers: 9): 0 hits in BUDGET1_STEP0.md, BUDGET_CENSUS.md,
  BUDGET_CENSUS_DK5.json, BUDGET_CENSUS_PARTIAL.md, TALLY_REV6.md and the 0d result. (A first scan with the result file as the only
  ledger collected 0 names and was vacuous; it is not cited.)
