# UNI-WAF declaration, rev 0: the WAF adapter and the WAF loop as a plug-in (declared BEFORE any run)

Synthesis lane, 29 Dec 2026. PI task UNI-WAF (20:31Z). Design rev 1.5.1 (UNIFIED_ENGINE_DESIGN.md 7dfffe70). Replay spec REPLAY_WAF.md
rev 2 (c519a2c7). **DEV ONLY, DEV-BURNED, REGRESSION ONLY. Nothing has been run on real data, and nothing can be run today.** The vyykaaa
collection cannot be rebuilt, so the replay is PARTIAL. "No regression on WAF dev" is NOT shown, and the WAF adapter does not count as
verified (design rev 1.5.1). Nothing is substituted for the collection.

## Label (word for word, on every result)
**replay mode: confirmation off, so this does not show no-harm for the K>0 config**

## Core (unchanged)
research/evo/edv0/core at PR #546 head b26da7cf. `unified/tools/freeze.py --check unified/CORE_FROZEN.txt` prints
"core identical to the freeze, sha 29df5b38…". The 12 file shas equal ADDENDUM_CORE.md rev 1. The core diff is empty, and no core need arose.

## Files (sha256, first 8 hex)
| file | sha | what |
|---|---|---|
| adapter/waf/adapter.py | a57196dc | reading + SUPPLIED segmentation, the checker transport with WAF-8's controls; no copy maker, no rule kinds |
| adapter/waf/config.py | 1ef093cf | Config (flags, combine, K, N_max …) and the loop's settings STEP/ROUNDS/FPR/CAP/EPS with origins |
| adapter/waf/__init__.py, learners/waf/__init__.py | e3b0c442 | empty |
| learners/waf/plugin.py | a326502d | the WAF loop's learner: top(), fit(), job() **byte-identical to newhost/waf10/run.py (12b82309)** |
| unified/replay/waf10_replay.py | 2df6cf4f | the replay harness: waf10/run.py with the learner moved into the engine; full diff in HARNESS_DIFF.txt (63598429) |
| unified/waf/waf_bytediff.py | ff4dcca6 | prints the plug-in's diff against waf8, waf10 and waf12; exit 0 only if plug-in == waf10 |
| tests/test_waf_plugin.py | 1e6b5bc5 | plug-in vs the old job() text, synthetic data, all six arms |
| tests/test_waf_adapter.py | 42595efa | adapter with a fake checker: answers, budget, failed control stops |
| tests/test_unified_adapter.py | 73e69061 | the allowlist test, extended with the field "waf" (see D1) |

Config sha (core.engine.Config over adapter/waf/config.py CONFIG): **cb17f24c**. Flags: waf_loop ON; every other learner OFF (none is
wired here). K = 0, N_max = None, combine = rules_first (no rule learner is on, so the fallback decides every item), tolerance 0.0, min_fire 1,
check mostly_accepted (unused). Budget per job 200 (= STEP 100 × ROUNDS 2); the "all" arm is unbudgeted, as in WAF-10.

## Byte-diff (waf_bytediff.py output, summary)
- vs waf10/run.py (12b82309): top, fit and job are all IDENTICAL.
- vs waf8/run.py (c0cdc9df): top identical. fit differs in its docstring only. job differs in one string only, the seed tag "waf8r" vs "waf10r".
- vs waf12/run.py (e2d891e1): top identical. fit has the same code, line-wrapped differently and without the docstring. job differs: waf12's
  jobs are (seed, way) over a fixed OLD/STREAM, its confirm() takes one argument, and it returns "seen" instead of "called_ordinary".
  The learning steps (doubt order, STEP/ROUNDS, refit weights, line) are the same text.
- The one change of behaviour: confirm() asks the core Checker (counted, ledgered, role "propose") instead of reading the HIT table.

## Tests (run here, synthetic only; Python 3.13.18, numpy 2.6.0, scikit-learn 1.10.0, scipy 1.18.1)
- test_waf_plugin: **on all six arms (before, judge, ordinary, silent, random, all) the plug-in's result dict and model file bytes equal those
  of the old job() text** run with the old confirm(). The plug-in's charged questions equal the old "asked" (0 for before and judge). Nothing
  is admitted by the engine's check. Only role "propose" appears. The budget raises. Flag off runs nothing. 4 of 4 pass.
- test_waf_adapter: 4 of 4. test_unified_adapter (allowlist, with the waf field): 6 of 6. waf_bytediff: exit 0.

## Declared points for the CF (each needs a ruling; none is a change to the core)
- **D1 Allowlist extension.** The WAF items are JSON-lines records whose values are base64. The adapter's segmentation (U3, SUPPLIED) imports
  json (loads, dumps) and base64 (b64decode). The test gets a per-field FIELD_EXTRA entry, and "waf" joins UNIFIED_FIELDS. Everything else in
  the list is unchanged, and the 15 planted bad adapters still fail. The checker is started with subprocess.Popen and communicate (no
  subprocess.run, no sys). The runner passes the argv [python, -I, checker.py].
- **D2 Ordinary learner hosted as a Learner.** core.learners.FallbackLearner has no checker, and UnifiedEngine runs only Learner specs. So the
  loop is a Learner with kind = "fallback" and candidates() = []: it is never admitted, and it decides every item through its own predictions.
  This is the same pattern as the fable plug-in, which returns its own scoring. The Engineer has been asked whether this is the intended hook.
- **D3 Answer type.** bool: True = the checker saw the value attack a target; False = UNCONFIRMED, not "ordinary". The "unconfirmed = no answer"
  handling stays inside the learner, as in WAF-8 (the silent arm drops unconfirmed values, the ordinary arm trains on them as ordinary). The
  checker's message text is dropped, and its error count is kept.
- **D4 Each job asks the checker itself.** The old script ran the checker once over every stream value before the jobs (check_all) and
  answered from that table. In the engine, each job asks its own values through its own Checker, because no answer is shared across runs (U4).
  The same values may therefore be run through checker.py several times. The checker runs commands with sleeps and has timing-dependent
  answers (the WAF-10 notes: silent-new wanders 0.429-0.443 across identical runs). This is a declared source of difference, read against the
  old-path spread (REPLAY_WAF rev 2, CF 6). It also costs more checker runtime.
- **D5 Ordinary values from the frozen file (option).** The old path answered ordinary values from CHECKED_ORDINARY.jsonl, a file of the same
  checker's output. `--ordinary-from-file` reproduces that by answering those values from the file. That is a local answer, which U4 forbids
  outside a declared replay mode. Proposal: the replay runs with the flag, so both paths read the same file (CF 5, "both run on that same one
  rebuilt file"), and every answer still goes through the core Checker's count and ledger. Without the flag every value is asked live. The
  CF chooses.
- **D6 "Verified" readout.** The old scoring reads the checker's answer on each test attack's own value. The harness asks those through a
  separate, unbudgeted evaluation Checker that is not a learner's question and is not charged to any job.
- **D7 Ablated score (U6).** The adapter supplies no rule kinds and no field-aimed copy makers, so ablated() is the same adapter. What it does
  supply is the checker (targets we wrote), the controls and the segmentation. These cannot be removed without removing the field, and they are
  reported as SUPPLIED.
- **D8 Coraza.** Coraza is not the checker. It runs the learned models in the harness (wafrun match, newhost/waf8/wafrun main.go 47971b7a,
  learned.go 7a7fba63), in isolation as before. The parity check "rule matches inside Coraza equal the lab's" is the old text.
- **D9 The harness still holds the old ask() function text, now unused** (left as-is so that HARNESS_DIFF lists only real changes).

## Match criterion
REPLAY_WAF.md rev 2 as written (verdict line and bar outcomes, Coraza parity, per-number bands from the old-path spread + 0.005, the S2 miss
stays a miss), with the D4 and D5 rulings applied. **It cannot be applied today**: the collection is missing.

## Outcome rule
No run is made under this declaration until (a) the CF has read it and ruled on D1-D6, and (b) the collection is available under a licence.
Until then the WAF adapter is "built, synthetic tests pass, not verified".
