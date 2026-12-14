# REGRESS-2: the dev loop on main 5f6c6b96 on two more runs (dk3 supplied; set1 withheld)

Dev, R, report-only, zero spend. Main 5f6c6b96 (edv0 subtree 464fc47b, the same as REGRESS-1), clean export, default flags,
the harness loop_cmd (cand-cap 64, need 99, base e5c0f90), mount mask MASK_SHA 7275647f, one process at a time, no strace.
Pre-run record PRE_RUN.md sha256 a75f109c and addendum sha256 370ca7bc, written before the runs; they stay in the project folder
because they name the knockouts. IDENTICAL means byte-equal ledger_norm CLI output on the two ledgers named; it does not mean main
has no behavioural change elsewhere.

## (b) dk3 patch set, supplied: IDENTICAL to the recorded baseline
| | Baseline | New |
|---|---|---|
| Store ledger | ledger 22e18948 (dk3 harness run 2, supplied_dev; head a070d02c, edv0 f10ae235) | ledger fb60b4d0 |
| Knockout patches | 2, sha256 65ebc319..., 8e25dcd8... | the same 2 |
| D0 tree check | 3bb8da0e... | 3bb8da0e... (equal) |
| Records | 686 | 686 |
| Normalised sha256 (ledger_norm CLI) | 6b6460c9691787a2... | 6b6460c9691787a2... (byte-identical) |
| Admitted | 0 | 0 |
| Wall time (not comparable: different concurrency and load; no performance claim) | about 45 min (4 processes) | 53 min (13:48:05Z to 14:41:32Z), rc 0 |
Classes A 0, B 0, B? 0, C 0. Dropped keys, identical and timing only: acquisition_cost 90, acquisition_cpu_s 2, cpu_s 5,
discovery_cpu_s 2, wall_t 5 (plus entry_sha256, prev). dk3 is a drawn set: counts only, no gap ids, no patch names.

## (a) set1 withheld: main equals the REGENERATED old-code run (not a recorded baseline)
No set1 withheld ledger was ever recorded (LEDGER-1). Per the CF's ruling, the old code a070d02c (edv0 f10ae235) was run again
with the same command and --labels withheld (ledger 31ed895b, regenerated, not recorded; 14:42:10Z to 14:49:01Z), then main
(ledger c8e920be; 14:49:09Z to 14:56:33Z). The regenerated run's run_start tree (f3af5ac9...), base commit, Go version and key set
equal the recorded set1 supplied run for that code. Result: 27 = 27 records, ledger_norm CLI sha256 5c19c2ab68f21f21... on both
(byte-identical), classes A/B/B?/C 0; on both sides all 5 gaps stop at triage:abstain and 0 are admitted. Dropped keys: cpu_s 5,
wall_t 5 (plus entry_sha256, prev).
Weak consistency note, not a fidelity proof: the recorded dry-run-4 rows file shows classifier stage S1 on the withheld arm for
all 3 knockouts, consistent with every gap stopping at triage.
Limit: this arm stops every gap at triage, so it exercises very little of the loop; identity here says little about the search.
The verdict is only "main equals the regenerated old-code run", never "equals the recorded baseline".

Custody (all three runs): mask canary unreadable, 13 of 13 masked paths unreadable, 0 opened-path lines name a sealed or hidden
folder; holdout files passed by path only. Free disk 33 GB before the first run, 30 GB after the last.
Files: compare.py, launch_a1.sh, launch_a2.sh, regress_2_result.json (counts and shas only). The dk3 launch script (sha256
fc87f2d0...) stays in the project folder because it names the patches. Ledgers stay in the internal store.
