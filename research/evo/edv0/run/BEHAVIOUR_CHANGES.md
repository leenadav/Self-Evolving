# EDv0 driver: behaviour changes since 3d00b88 (for the CF's freeze read)

Each row changes what SYSTEM does, so each one moves the import-closure hash. Rows that only add tests or docs are left out.

| Commit | File(s) | Change | Arms affected? |
|---|---|---|---|
| 12e397a | run/edv0.py, run/dev_run.py | The per-gap cap is a required run parameter counted in checks. A mismatch with expect_cand_cap refuses to run. Every check becomes a `charge` ledger event with a running check_n. A candidate starts only if its whole cost fits. Witnesses are deduped. | Unit table shared with the arms (CF F1) |
| aef7542 | run/edv0.py | The gate submission is charged. The reservation is 2·(current witnesses)+2 and is re-read per candidate. A dev-VALID candidate whose own witnesses no longer fit ends the gap as budget:exhausted. | Unit table shared |
| 7f9b84c → 92f1d7f | core/triage.py, run/edv0.py | `encrypted` needs an explicit encryption_indicator, so high entropy alone never labels a gap. Since 92f1d7f this rule lives in core triage and is shared by every arm. Run.evidence only logs a `triage_guard` record. | Yes, through the shared core (CF F6). The Theorist restates the abstain-on-decoy wording. |
| 77422ff, fd8ca60 | run/edv0.py, run/localize.py | Family-aware localization. Each gap's family comes from a supplied label or from the detector's own answer. Its registration and validator functions are added as sites first, ordered by site rank. `--localize reorder` is a dev-only ablation. | No. This is a declared SYSTEM capability (PI 21:17Z). plan_compare reports the difference. |
| 3d00b88 | run/operators.py | parse_lit reads Go legacy octal ("02") instead of crashing. | Yes. The arms call the same operators. |
| fa50173 | run/edv0.py | A witness that is one of the gap's own inputs is not stored (`witness_in_gap`). The dedupe key is (input id or bytes, expected). | RECHECK-WITNESS uses the same key (F4) |
| 92f1d7f | run/operators.py | library() counts tokens in sorted order, so candidate order no longer depends on PYTHONHASHSEED. | Yes. The arms use the same library order. |
| (next) | run/edv0.py | run_end reports per-gap checks: binding (one witness input = 1) and sensitivity_batch_as_1; the attempt tally counts witness_in_gap. Reporting only. | No |
| 1cbc32b | run/edv0.py | ADDED AFTER THE ko-lifx DEV FAILURE (seen the fix). Generic rule, no family-specific code: acquire adds acquired traffic knowledge, the first-payload lengths of the gap's own inputs (traffic_field). On ko-lifx this supplies 36, which one_atom_replace needs; M2 and the operators had only 0 and 67. | Yes, if the arms take knowledge through Run (shared driver) |
| (next) | run/edv0.py | Submit to the gate on a clean dev replay (dev_verify replay_pass, adapter #379/#380): with local go test "off" a clean replay is UNKNOWN plus replay_pass and is submitted; INVALID never is. run_start logs adapter.run_meta(). | Yes: the shim must use the same submit rule (CF freeze item) |
| 05eefce | run/contract.py | MIN_N = 2 distinct witnesses opens a gap, and smaller groups are held. A missing replay is classed `stage_failure`. | Contract ranking only. It orders and never drops. |
| da69f90 | run/contract.py, run/sidecar.py, core/store.py | A runner parse fails closed. Store kind `contract`. The sidecar translator is added (not yet called by the loop). | No |
