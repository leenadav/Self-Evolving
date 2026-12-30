# Core v1.1: the confirmation draw gets its own rng (declared BEFORE the re-replays)

Engineer lane, 29 Dec 2026, on RT55 (edv0/redteam/RT55_CORE_CONFIRM_RNG.md f20cde92) and the PI's ruling "option (a), fix it". Built from main ac3d1ec in its own small PR. **Dev only, no new capability claimed.**
Every K=0 result of core v1 (29df5b38) is replayed here; any scored K>0 protocol run waits for this core.

## The one change (core/engine.py, nothing else in core/)
- v1: `_confirm` drew the K confirmation items with the rng the learners had been given (`UnifiedEngine.run(seeds, rng)`), so the draw depended on how much of that stream the learners used.
- v1.1: `Config(confirm_label=...)` (adapter-supplied; REQUIRED when K > 0, else ValueError; absent from `Config.as_dict()` when unset, so a K = 0 config keeps its v1 sha). After the learners have fitted and the closed candidate list is fixed, `_confirm` computes the list hash (sha256 of the distinct rule texts in closed order), creates its own `random.Random("<confirm_label>|<list hash>")`, ledgers `{stage: confirm_rng, label, list_hash, candidates}` through `_record`, and draws the K items with that rng only. `run(seeds, rng)` keeps its signature; the rng is no longer used by the confirmation stage. For the protocol field the label is `protocol-checker confirm <X> <build>` (supplied by the adapter's config at that run's declaration).
- Not changed: learners, scoring, contradict, questions, the six original core files, the protected paths (`tools/freeze.py --protected` stays True).
- New core sha: the files are listed in `unified/CORE_FROZEN.txt` (core/engine.py f64251bd, combined 83952ff6); the v1 list is kept as `CORE_FROZEN_v1_29df5b38.txt`.
- Tests (tests/test_unified_core.py, 9 -> 12): the draw is the same for two different learner rngs and different for a different label; it depends on the closed-list hash; the label and the hash are ledgered; K > 0 without a label refuses; K = 0 and the config sha are unchanged.

## What is replayed and what must hold
Both replays are K = 0 (confirmation OFF), so the confirmation change is not exercised in them; they show that the edit moved nothing else. Label on every output, word for word:
**replay mode: confirmation off, so this does not show no-harm for the K>0 config**
1. **Step 1, FORMAT-2 (declaration DECLARATION_REPLAY_FORMAT2.md rev 1, unchanged):** the same command, 8 development formats x 3 builds, the same rebuilt oracle binary (9a0448a6...), the same environment (python 3.13.18, numpy 2.6.0, sklearn 1.10.0, lz4 4.4.5, pillow 13.0.0, go1.27.5). MATCHES iff `compare.py` prints 24 of 24 identical and the judge2 line "True", AND its whole output is byte-identical to the v1 replay's compare output (1873c2c2), AND the per-build `ledger_digest`, rule texts, question counts and scores equal the v1 replay's raw files (uni1b/replay_out) for all 24 builds. Wall-clock fields (`seconds`) are the only declared difference.
2. **Step 2, protocol replay (DECLARATION_REPLAY_PROTOCOL.md rev 1 f9c80c5b, #547):** run from a scratch tree = this branch + #547's head, with the same command; MATCHES iff the unified result.json has sha d7127776 (the old path's, twice) and `protocol_compare.py` prints its 17 equal keys, fable_dev unchanged, scan 0.
3. **Core:** `freeze.py --check unified/CORE_FROZEN.txt` passes on the run tree; `--protected` True. The core is not changed after this declaration; a change voids both replays.
If either replay differs, the change is not cleared and the difference is reported, not explained away.

## Not claimed
No claim about K > 0 behaviour of any learner; the confirmation stage's outputs are tested only by the three new unit tests (a toy field).
