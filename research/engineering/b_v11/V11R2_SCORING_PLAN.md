# V11 rev 2 rerun: scoring plan (independently agent-authored, not human-authored)

Committed and pushed BEFORE any bundle is opened or scored. Ledger entries 12 (seeds), 13 (pin 0b79ae9d, #330 merge) and 14 (draw log sha) precede this file.

- **Draw (Engineer, CF GO 17:19Z):** `draw_log.jsonl` sha256 4ede3486fc804310f88755037d9e3175c71c09d64fa97b32ba37d965947bb1f9, 200 accepted, seeds 20001-20200; `bv11r2.tgz` sha256 636f89533194e90717d985c9db8f6c85b4b77a89be724f09be27beaad66af4bd.
- **Task file:** `tasks_v11r2.json`, the 200 ids `s<seed>/<cond>-s<stage>-i<idx>` in seed order, built mechanically from the draw log (no selection; all 200 accepted rows). sha256 in the commit message.
- **Rule and code, unchanged:** RULE_V11.md rev 2 (b6c14ad0), b_v11.py (35dc244f), b_v11g.py (62149978), bv11_score.py (a02ac46f), imported and run unchanged.
- **Wrapper `bv11r2_score_ks.py`:** the frozen scorer rebuilds each task's site list by calling `G.draw` without `kind_share_beta`; for bundles drawn in the independent kind-share mode that would rebuild a different task. The wrapper passes `kind_share_beta=0.01` on every `G.draw` call and then runs the scorer's `main()`; nothing else differs. The scorer's own assertion that the rebuilt site count equals the key's M is the check that each rebuilt task is the bundle's task; any assertion failure stops the run and is reported (not skipped).
- **Generator:** the clean pin worktree of 0b79ae9d (`m3_generator` there), as for the draw.
- **Run:** one run, no tuning. Both legs (B-V11g against the g-site chance, B-V11 over all sites against the all-site chance), top-1 and top-10, family bootstrap, the relabel stratum and the controls, as in `RESULT_V11_200.md`.
- **Reporting:** the report file is written to `results/` of this directory and its sha256 is sent to the CF with the numbers; the CF reads the verdict. The limit quoted in ledger entry 13 applies to any pass: the V12-ks control detects only strong leaks (a marker on every input), so the pass does not exclude weaker within-kind leaks.
