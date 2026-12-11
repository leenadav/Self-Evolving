# GUARD_CENSUS: the 3 DK5 guard terms that no dev input reached (Engineer, 11 Dec 2026). Report-only, dev, R; counts only; no lever.

Rules: GUARD_CENSUS_RULES.md sha256 47edc574 (fixed, CF-amended, before any per-guard value was read). Subject: R2 guard set on the DK5 D0 tree 0b52fb42 (13 guards, 10 reached, 3 never reached; #433). By gap label (g..) and a per-gap index; n = 3 guards in all, counts only.
Labels: Q1 static class and Q2 counts are R (dev traffic, the D0 tree of a burned knockout set); Q3 mutants are D (the existing generator grammar, no supplied knowledge, no keep rule, no label); the Q3 SEED choice comes from Q2 (R, dev).

## Neutrality check (rule add. 1): PASS
Probe build with function-entry lines vs the guard-only build of R2 / #433, same D0, every dev input: n = 2,304 inputs, 0 differing statuses, 0 differing per-guard printed-value sets. Guard-only build counts 269 hit / 2,035 no-hit / 0 TIMEOUT / 0 CRASH (the same as #433); its artifact sha 9522998d equals the R2 probe artifact. With entry lines: the same counts. The census is not void.

## Q1: input field or path (static, classes as fixed; n = 3)
| guard | gap | class | rejecting guards dominating it in its function (path number) |
|---|---|---|---|
| 1 | g02 | 1 | 5 |
| 2 | g02 | 1 | 3 |
| 3 | g02 | 1 | 4 |
All 3 are in the same class (class 1 of the 5 fixed classes), all in gap g02. Classes are labels, not meaning. Guards 2 and 3 sit in the same enclosing function (one entry probe, shared); guard 1 is in another; 2 functions in all.

## Q2: does any dev input reach the enclosing function (n = 3 guards, 2 functions; 0 unresolved inputs, so these counts are exact for dev traffic)
| guard | inputs reaching the enclosing function (of 2,304) | direct callers (same package, by name) | direct callers reached |
|---|---|---|---|
| 1 (function 1) | 143 | 0 | 0 |
| 2 (function 2) | 4 | 1 | 1 |
| 3 (function 2) | 4 | 1 | 1 |
Inputs reaching the guard itself: 0 for all three (by construction of the subject).

## Q3: guard-directed inputs from the existing grammar (seeds = the inputs that reached the function, first 8 by id; mutants = floor_acquire candidates len / pad / splice, no keep rule; n = 3; TIMEOUT 0 and CRASH 0 for every guard, so the counts are not lower bounds)
| guard | seeds | mutants built | reach the enclosing function | reach the guard |
|---|---|---|---|---|
| 1 | 8 | 233 | 222 | 0 |
| 2 | 4 | 61 | 39 | 0 |
| 3 | 4 | 61 | 39 | 0 |
Not constructed by this grammar on these seeds: 3 of 3 guards (0 of 294 distinct mutants (233 + 61; the 61 of function 2 are replayed once and listed for both of its guards) reached a guard line). A mutant that prints the guard line would say nothing about gate admission or correctness under criterion v2; none did.

## Reading rule
These are counts for dev traffic and one fixed grammar on 8 or fewer seeds per function: not a statement about reachability in the detector, no statement about any gap or family, no lever. Any use goes through a separate plan and the CF's clearance.

## Provenance and custody
- One run, the run-once ledger: guard_census/ledger.jsonl (start 09:33:35Z, end 09:35:51Z, 136 s), rc 0 at 09:35:51Z (guard_census/rc.txt); no earlier run produced a result.
- Probe builds: D0 tree 0b52fb42 plus the R2 guard probes, and for the second build the function-entry lines; artifacts 9522998d (guard-only) and d6a5e1af (with entry lines). Code head: main 6de964b9 + #433 (a7aa0475); research/evo/edv0/run/threshold.py sha8 08a37c82.
- Scripts: guard_census.py sha8 c59ab8c7 (runner and reader in one file), run.sh sha8 3e17f863. The run directory with mutant bytes and the internal names file are NOT shared.
- Custody (DK5 names): the run read only the dev traffic file of the set (step8/harness/inputs/dk5.jsonl), the R2 guard file, and the recorded dev detail for gap labels; holdout, hidden and sealed folders were not opened; this report holds no file, line, function, constant or family name, and no printed value.
