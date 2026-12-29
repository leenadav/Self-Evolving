# Rule repair and rule synthesis as learner plug-ins (UNI-REPAIR, SYNTH-B lane, 29 Dec 2026, rev 0)

Task: the PI, 20:31Z. Design rev 1.5 (462464d9); core frozen at 29df5b38 (`unified/CORE_FROZEN.txt`, `tools/freeze.py --check` passes on this branch).
**Dev only. Design and unit tests only: nothing was scored, no real traffic or oracle was read, the core is unchanged.**

## What was added
| flag | learner | hosted original (bytes of main cb935d2c, sha256 first 8) | plug-in |
|---|---|---|---|
| `repair` | EDv0 rule repair | `run/edv0.py` f9d0fc97: `Run.localize`, `Run.operator_candidates`, `Run.edit`, called unchanged; they run `run/localize.py` ea0d9e65 and `run/operators.py` d65cf0b8 | `learners/repair/plugin.py` |
| `synth_b` | SYNTH-B | `synth_b/learn.py` 87ea1fa6: `configure`, `profile`, `to_profile1` | `learners/synth/plugin.py` |
| `synth0` | SYNTH-0 | `structure/struct0.py` a51c9b4e `structure_clusters`, then `run/synth.py` 5bfa987d `synthesize` | `learners/synth/plugin.py` |
| (rule semantics) | the one profile/1 compiler | `profile1/compile.py` eefdcbdf: `canonical`, `matches` | (shared) |

"Hosted verbatim" means that no hosted file is copied or edited: the plug-in imports the original at its original path. `PINS.json` (one per
plug-in) lists the full sha256 of every hosted file, and `learners/hosting.verify` refuses a run if any of them differs.
`unified/tools/hostdiff.py` byte-compares every pinned file with `git show cb935d2c:<path>` and prints each file with its sha.
Today it reports 0 bytes differ for 15 of 15 files. `run/__init__.py` appears in both lists.

## How each learner meets the core
- **Closed list and counting.** Each learner returns `Candidate`s, so the core's closed list merges them by rule text and names every proposer.
  `emitted()` holds every distinct rule text the learner created, including the ones it pruned.
  - Repair counts every diff that `operator_candidates` emitted.
  - SYNTH-B counts every conjunction that its `select()` returned during sequential covering, plus the profile.
  - SYNTH-0 counts every document that `to_profile()` built, including any that `synthesize()` drops.
  - A profile the compiler refuses is counted, but is never a candidate.
  Counting uses `hosting.Tap`, which wraps a module name at call time, returns the original result unchanged and restores the name on exit. A test shows that the
  hosted result is identical with and without the tap. SYNTH-B's module-global `SETTINGS` are saved before each fit and restored after it.
- **Questions.** Repair asks the checker once per item of the task, with role `repair`. It keeps a diff only if the edited tree agrees with the
  checker on every item, which is EDv0's exact dev check. Both synthesis learners ask nothing: they learn from labelled rows, as in EDv0.
- **Rules fire = reject.** Repair: the edited tree does not accept the item. Synthesis: `compile.matches(profile, transport, data)` is false.
  These are the same semantics as the compiled Go.

## Not hosted (named so nothing is silently missing)
- **The EDv0 driver's own duties.** This covers its loop, charge and cap, dev check, gate and ledger. The core's closed list, budgeted Checker,
  confirmation stage and store do these jobs now.
- **EDv0 opt-ins that were off by default.** These are threshold search, route search, hook, synthesis inside the driver, widening, and M2
  templates from `adapter.candidates`.
- **SYNTH-B v3** (js atom, draft PR #509). The MANIFEST's main entry is what is hosted.
- **SYNTH-0's driver glue.** This is `synth_loop.py` (profile to Go diff) and `synth_select.py` / `synth_devb.py` (dev selection). In the
  unified engine, the core admits candidates, not a dev selector.

## Open questions (sent to the PI first; core API to the Engineer). No core change was made.
1. **Polarity of a recogniser.** A profile says "this message is family X". In the core's rejection form, the confirmation stage only tests that
   messages the profile does not match are refused. It catches a profile that is too narrow, never one that is too loose: a profile that also
   matches non-X messages never fires on them. There are two ways to close this:
   - the field's `make_changed` produces near-X messages, which needs no core change but covers only part of the gap;
   - or the core supports a rule that fires on acceptance, which is a core change and is the PI's call.
2. **What repair repairs in the protocol field.** Repair needs a Go rule tree, a localiser report and acquisition records (`RepairTask`).
   PROTOCOL_CHECKER_RULE rev 0.1 names no tree. There are two candidates: a detector copy with a knockout (as in EDv0), or the compiled Go of
   a synthesis candidate. Until one is named, repair has no input in that test and should stay OFF there.
3. **Build cost.** Repair's `tree.evaluate(diff, items)` is one Go build plus a replay per diff. The core charges checker questions only, so
   builds are reported in the learner's stats (`builds`) and are not charged. EDv0 charged one check per built candidate. Should the field's
   prereg cap builds?
4. **Labels for synthesis.** Both synthesis learners need rows labelled with the family. In the protocol checker test, should those labels be the dev
   traffic's reference labels (SUPPLIED), or labels that come from checker answers (charged questions)? This is the field prereg's decision.

## Tests (`tests/test_unified_repair_synth.py`, 13, all pass; toy fields only)
- Hosting:
  - every pinned file is byte-identical to main and to its pin;
  - a wrong pin refuses;
  - the tap returns results unchanged and restores the name.
- Repair, on a toy Go validator:
  - the construction equals the driver's fixed operator order (one_atom_replace, host_mask_refit, value_set_extend);
  - 7 diffs are emitted and 1 is kept (value_set_extend, the only one that agrees with the checker on 4 items);
  - the ledger shows 4 `repair` questions;
  - N_max = 1 raises, because the pruned diffs count;
  - K = 12 charges `confirm` questions and admits 1;
  - with the flag off, nothing is built.
- Synthesis, on STRUCT-0's synthetic rows:
  - the SYNTH-B profile equals a direct `learn.profile` call, and its settings are restored;
  - the SYNTH-B rule equals `compile.matches` on every row;
  - a TCP text family's profile is refused by the compiler, counted, and not a candidate;
  - SYNTH-0 gives at most CAP candidates, and its built documents are counted;
  - side by side with a duplicate learner, the closed list merges by text with both proposers named;
  - 0 questions are asked.
- The existing unified tests still pass: `test_unified_core` and `test_unified_adapter`.
