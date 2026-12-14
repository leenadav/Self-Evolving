# REGRESS-1: the dev loop on main 6b803b79 equals the recorded set1 baseline

**Verdict: IDENTICAL.** Dev, R, set1 supplied, one run, report-only. IDENTICAL means byte-equal after ledger_norm on these two
ledgers; it does not mean main has no behavioural change elsewhere. Default flags, 3 builtin knockouts.

| | Baseline | New |
|---|---|---|
| Store ledger | ledger 45cbbfb1 (set1 harness dry run 4, supplied_dev) | ledger dfbee7c1 |
| Code | head a070d02c, edv0 tree f10ae235 | main 6b803b79 (tree e7d00503, edv0 subtree 464fc47b), clean export |
| Command | harness loop_cmd, arm supplied | the same command (launch.sh): cand-cap 64, need 99, labels supplied, base e5c0f90 |
| Records | 426 | 426 |
| Normalised sha256 (stdout of the ledger_norm.py CLI at 6b803b79, sha 907d4a2d; the reproducible figure) | 771f64aeaa3da410… | 771f64aeaa3da410… (byte-identical) |
| Admitted (closures) | G40745e2c3b64c823, Ga7d0f865a28cc123 | the same (closed 2) |
| Go / gate / LLM | go1.27.4 / stub / none | go1.27.4 / stub / none |
| Wall time (not comparable: different concurrency and load; no performance claim) | about 53 min (4 processes concurrent) | 31 min (13:00:08Z to 13:31:01Z, 1 process), rc 0 |

Differences by the pre-run classes (pre-run record PRE_RUN.md sha256 9770c644, written 12:59Z before the run; it stays in the project folder because it names the knockouts): A 0, B 0, B? 0, C 0, run_start and adapter_meta included.
Keys dropped by the normaliser, identical on both sides and timing only: acquisition_cost 30, acquisition_cpu_s 7, cpu_s 8,
dataplane_perf 4, discovery_cpu_s 7, wall_t 8 (plus entry_sha256 and prev, 426 each).

Custody: mount mask (MASK_SHA 7275647f) with canary unreadable and 13 of 13 masked paths unreadable; 0 opened-path lines name a
sealed or hidden folder; the holdout file is passed by path only, as in the baseline. Free disk 35 GB at start, 33 GB at end.

Limits: one set and one arm. It shows the default-off PRs merged since the baseline leave this loop byte-identical on set1
supplied; it does not show it for other sets, the withheld arm, or any flag turned on. The new run's normalised output was
compared by compare.py (in this folder) and by ledger_norm's own CLI with cmp; both agree. regress_1_result.json also
carries compare.py's own hash (086998077399…, a different serialisation, equal on both sides); the CLI hash above is the reproducible one.
The CF re-derived the CLI result independently (426 records each, byte-equal); it did not re-check how the run was made. Ledgers stay in the internal store.
Files: launch.sh (the command), compare.py, regress_1_result.json (counts and shas only).
