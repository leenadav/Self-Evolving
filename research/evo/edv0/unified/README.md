# Unified engine, step 1 (UNI-1): core extension + format adapter + engine 2 as a plug-in

Design: UNIFIED_ENGINE_DESIGN rev 1.5 (462464d9). **Dev only; no new capability claimed.** Built ON `research/evo/edv0/core` (main cb935d2c): the six original core files and the gate tree are byte-identical to main (`tools/freeze.py --protected`).

| path | what |
|---|---|
| `core/questions.py` | budgeted, counted, cached Checker; roles propose/repair/confirm/fenced; fence; declared answer type; QuestionLedger (in memory + hash-chained Store) |
| `core/contradict.py` | the contradiction check (engine 2's `mostly_accepted`), and a hook for probe-and-prune (raises until it has its own CF gate) |
| `core/scoring.py` | Verdict, rules-first and averaging combine modes, multi-label metrics, the three-way report with shares, ablation report (U6) |
| `core/learners.py` | Learner interface and loop (guess, ask, check, correct), Candidate, FallbackLearner interface |
| `core/engine.py` | learners side by side behind flags, closed candidate list with proposers, N_max over distinct rule texts, confirmation stage (K fresh questions, off at K=0), Config sha |
| `learners/composition/` | engine 2 (FORMAT-2) moved in as the `composition` plug-in; emits rule texts, counts pruned ones |
| `adapter/format/` | the format adapter (read, parser checker, copy makers, supplied menu with origin table, config, `ablated()`) under the import allowlist |
| `unified/wire.py` | wires an adapter to the plug-ins (not part of any adapter) |
| `unified/replay/` | `format2_replay.py`, `compare.py` (per-build identity + judge2 re-run), `ablation_smoke.py`, `judge2.py` (f48ad076 unchanged), `dev_makers.py` |
| `unified/DECLARATION_REPLAY_FORMAT2.md`, `ADAPTER_ALLOWLIST.md`, `CORE_FROZEN.txt`, `tools/freeze.py` | declared before the replay; allowlist; core freeze |
| `tests/test_unified_core.py`, `tests/test_unified_adapter.py` | 8 + 3 tests |

Not in step 1: Fable's learner, rule repair, synthesis, I1 (stubs to plug in next); fallback learner implementations; the protocol / FILETYPE / WAF adapters; U1 literal count; U2 (the byte copy maker is in the adapter); sandbox hardening of the checker from the I1 note (the fence exists and is tested, the gc canary and the plain-build re-check are not built).
Note: engine 2 needs numpy; the core and the adapters use the standard library only.
