# Plan update, 30 Nov 2026 (14:30 UTC)

This updates plan v2 (https://claude.ai/artifact/LAFxGd6BWaNcSASWA4nrRC) with today's results. It changes no
acceptance criterion, prereg or frozen arm. The source of every status below is
`research/theory/EVIDENCE_LEDGER.md` (row numbers in brackets). Where this file and the ledger differ, the ledger wins.

## 1. Today's results

| Result | Status | Limits that travel with it |
|---|---|---|
| Primitive library + frequency order on fresh sealed pools 5/6 and 7/8 [1–2] | SUPPORTED, out of sample | First sealed-data positive. Gains are bimodal [3, EXPLORATORY]. |
| Replace-atom move (H-M-18) on pools 7/8 [4] | SUPPORTED | Step 7 is a single-primitive effect [5]. |
| Jaccard similarity order [8] | Pending pools 9/10 (amendment B1) | The baselines result licenses "Jaccard" only; difflib ordering is 2.68 bits worse. The baselines also weakened the claim that ordering by similarity is what helps: it is tested, not assumed. |
| Label decomposition (H-M-19), ranges (H-M-20) [6–7] | EXPLORATORY, pending 9/10 (C1) | Step 9 coverage comes from the decomposition; RANDOM stays the null. |
| Rule induction [10], joint search [11] | FAILED | Kept as negative results. |
| Host refit (H-M-21) [12] | EXPLORATORY, pending 11/12 (D1) | |
| First cumulative-learning evidence: carry-over [14] | EXPLORATORY | 2 correct uses, 1 wrong use, guard inert. Not evidence of E-CUM. |
| Use-time guard H-M-23 [15] | Pending F | A size rule only. |
| 58 of 66 hidden atoms present in the host [16] | EXPLORATORY | |
| V12 [19] | PASS | Excludes strong leaks only; the CI allows a leak of about 0.02. |
| V11 [19b] | FAILED | Generator fix (kind-share) pending. |
| E-CUM rev 5 / rev 6 [17–18] | NOT TESTED | Rev 6 pre-fill approved by Lee (card, 12:12 UTC), merged #311. |

## 2. E-CUM run timeline

Times are estimates in UTC; each step waits for the one before it.

1. **~16:00** M3 pilot (12 chain-A runs) seals (IE).
2. **~16:00–17:00** CF audits the pilot against `/mnt/project-files/ecum_audit/PILOT_AUDIT_CHECKLIST_CF.md`.
3. **After the audit** IE names the D2 pick; the #301 pre-freeze gate runs (#301 merges only when Lee merges it).
4. **In parallel** Engineer lands the kind-share V11 fix; CF reviews it; fresh-seed V11 rev 2 runs. V11 must PASS before step 6.
5. **Then** Engineer builds taskgen/2 and its V-tests.
6. Fill commit (classifier hash and attestation only); CF diff-checks it and records V's hash.
7. Manifest regenerated with rows for pools 5–14 and signed off.
8. **T-chain run.** E-CUM success still needs 4 consecutive cycles that use only self-acquired knowledge; no
   criterion is relaxed if any step above slips.

Earliest realistic T-chain start: tomorrow (1 Dec), because steps 4–7 depend on V11 passing.

## 3. Next experiment for each lane

| Lane | Next experiment | After that |
|---|---|---|
| Integration engineer | Finish the M3 pilot (12 runs) and name the D2 pick after the CF audit | Run the #301 gate |
| Contract falsifier | Pilot audit; review the kind-share PR | Custody for amendment F; fill-commit diff check |
| Engineer | Kind-share V11 fix and fresh-seed V11 rev 2 | taskgen/2 and its V-tests |
| Key holder (protocol falsifier) | Release chains in order: 9/10 (B1, C1) → 11/12 (D1) → 13/14 (E1) | #310 secondary on pools 5–8, #324 B/C secondary on 9/10, then draw F |
| Theorist | Commit blind predictions before each release; score 9/10, 11/12, 13/14 | Close ledger row 21 (R6 c/p) |
| Baselines | B/C sealed secondary on 9/10 (deterministic, no LLM) | Register seeds after V11 is pinned |
| Math lane | Pipeline matrix (~14:40) | End-to-end amendment once B–E are released |

Release rule unchanged: the key holder releases no pool totals until the Theorist's predictions are committed
(sha logged) or a timeout passes; anything written after a release is labelled "post-release, not scored".
