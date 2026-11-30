# B-V11T: seed registration (independently agent-authored, not human-authored)

Written, committed and ledger-registered BEFORE any draw. Nothing is generated, drawn or scored by this file. Requested by the PI (30 Nov 18:20Z) for the B-V11T freeze of E-CUM rev 6.1 section 10.

- **Main-run seeds: 50001 to 50240 (240 seeds). Control-draw seeds: 60001 to 60240 (240 seeds).** Public development seeds only, never a sealed seed.
- **Checked by script before registering** (against `m3_generator/results/v12_seeds_used.jsonl`, 452 lines, seeds 3 to 20240): none of the 480 seeds is in the registry; the two blocks are disjoint; no seed +/- 5000 of any registered seed is in the registry; none is 2026120101 to 2026120104 (the seeds rev 6.1 section 10 excludes).
- **What this entry registers and what it does not.** It registers the seed blocks only. The draw order, the stop rule, the task count (N >= 200 fresh tasks), the constants and the marker spec are those of the CF-hashed `bv11t_constants.json` and the hashed specs (ledger entry 2); this plan sets none of them and no draw happens before that entry.
- **Ledger.** A separate hash-chained ledger for B-V11T (`ledger.jsonl` here, live copy `/mnt/project-files/bv11t_ledger/ledger.jsonl`), the same tool and format as the V12 ledger (`engineering/v12_ledger/v12_ledger.py`), with its own genesis (sha256 of the string `B-V11T-v1|ledger genesis`). Entry 1 (`bv11t_seeds_registered`) is this registration; entry 2 will hold the shas the CF gives me after it has read the constants file, `b_v11t.py`, the scorer, the per-task chance script and the marker spec. No draw before entry 2.
- **Rev 6.1 order.** (1) a ledger entry holding the shas, BEFORE the main run; (2) the main result in a second entry, before the control draw; (3) the control result in a third.
- **Seeds are reserved, not used.** Registration is not a use: a seed becomes used when its draw is logged.
