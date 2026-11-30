# taskgen/2 spec (E-CUM rev 6), Plan A. PROPOSAL, not frozen. Engineer, 30 Nov.
Status: assembled from the Theorist's spec text (`ecum_harmstop_drafts/TASKGEN2_SPEC_PLAN_PARAMETERS_TEXT.md`) and the CF's two sentences, copied verbatim where marked. The CF hashes the final file; the PI says when it is frozen. The machine-readable parameters are in `spec_params.json` (the code reads them, never hard-codes them).

## 1. Plan (Theorist, verbatim in substance)
- K = 4 cycles of 32 tasks; |P_t| = 1 for every task; each task plants its primitive at one site.
- Hubs h = 12, decoys d = 8, 2h + d = 32 (the planner refuses other values). Cycle 1 plants each hub exactly twice and each decoy exactly once. Every task of cycles 2 to 4 plants one hub; no primitive enters after cycle 1, so **decoys occur only in cycle 1**. At least 48 of V (|V| >= 64) are never planted.
- A task's best primitive has at least 2 distinct EARLIER-cycle plantings; same-cycle plantings never count. The planner reports min, median, best-constant share, distinct primitives and plantings; a plan with a minimum below 2 is not emitted.
- Parameters and the plan seed are fixed in this file (`spec_params.json`: `plan_seed` is null until fixed, and the generator refuses to run while it is null), before any dev draw; no pilot output changes them. (h, d) = (12, 8) so that the decoy report has something to read.
- V >= 64 declared primitives; the planted set is reported by the key holder as a count with the declaration. Never-planted names count in |V| and not in the best constant guess.

## 2. (c)(i) clarification (CF, verbatim)
"For (c)(i), the best constant guess is the single primitive of V with the highest share of the plantings in the n >= 200 test tasks, and its share is computed from the declared sets P_t of those test tasks by the key holder. Chance is the larger of that share and the mean over test tasks of |P_t|/|V|, with |V| the declared vocabulary. Primitives that are declared in V and planted in no task are counted in |V| and never in the best constant guess."
Plan A 12/8 value: top hub 11 of 128 plantings = 0.0859 (all four cycles, every plan seed tested; the Engineer's count agrees with the CF's recount). The Theorist's note uses max(mean |P_t|/|V_used|, top share) with V_used the planted set; the two readings give the same number here (0.0859 is the larger term either way), and the CF's wording above is the one in force.

## 3. Tier R claim text (CF, verbatim; goes into the prereg claim text, not only here)
"Tier R tests whether a store of earlier fixes reduces the cost of a later task that re-plants a primitive that at least 2 earlier tasks planted. It tests reuse of single primitives only. It makes no claim about joint structure, pairs of primitives, ordering or composition under any outcome, and no later reading of a result may add such a claim."

## 4. What the V-test (i) classifier sees
The multinomial naive Bayes of rev 6 (c)(i) reads the MF9 FORM tokens of the SHOWN engine and of probes_train, nothing else (no probe provenance tags, no task id, no file names, no claims). Its code hash is filled by the filling commit only. Hit = its top-1 label is in the task's declared set P_t.

## 5. Reports required in the dev run (public seed only)
Plan statistic (min, median, best-constant share, distinct planted, plantings); per-label recall for decoys versus hubs; the classifier hit rate for hub tasks and for decoy tasks separately, each against chance by (c)(i); (d0) and (d) also on the hub tasks as a separate line; conformance (section 6); the V11 rule rev 2 traffic-leak check and the MF4 id-kind disjointness by hash.

## 6. Conformance test (CF requirement)
Every task's oracle is built from rule objects. The test evaluates those rule objects directly on every probe message (train and holdout) and requires the label to equal the label in the probe file, and the executed oracle source to give the same label as the rule objects; it fails on any mismatch. The primitive-free tasks of the same run pass the same test.

## 7. Custody and roles (unchanged)
I write code and this spec; the key holder fills V's selection and opaque names, the seeds and the declared lists after the code is hash-committed; the CF records V's hash; the reference solver for (d)/(d0) is the frozen harness solver or the Baselines owner's, never mine; nothing here is drawn until the PI freezes.

## 8. Collision redraw (CF, 30 Nov; to be fixed here before any draw)
A task whose eng, gap or site MF4 id equals one already taken in the chain is redrawn with a fresh TASK seed under the SAME declared set. Maximum 50 redraws per task; exceeding it makes the generator refuse (AssertionError), not emit. The redraw count per task is returned by the generator (`redraws`) and the key holder reports the per-chain total with the draw. This conditions the task distribution on no MF4 collision, which is declared here. Audit point 9b (hash check of the four MF4 id kinds across the drawn chain, by the frozen mf4_ids.py) still runs on the drawn chain.

## 9. What the numbers in the repo mean (CF, 30 Nov)
Any leak-test, V-test or conformance number in the repository was obtained on a DEV vocabulary (`make_dev`) and a made-up test plan seed that is not a dev draw. The real run uses the key holder's V, fresh seeds and the frozen, hashed code. A planted-marker check shows detection of strong leaks only (a marker repeated 60 times); weaker leaks are not excluded. Decoy-versus-hub hit rates rest on 8 of 128 tasks per chain and are not findings.

## 10. Seeds and refusals in the code (CF review of d401c921, items 1-3)
- `plan_seed` in `spec_params.json` is always null in the repo. The key holder's draw seed is SECRET, passed at run time (`spec.load(mode="frozen", seed=...)`) and must differ from `dev_plan_seed`. `dev_plan_seed` = `taskgen2-dev-public-1` is a separate PUBLIC value for public dev draws, each logged in `v12_seeds_used.jsonl` before it is run. Unit tests use mode "test" with made-up seeds that are not dev draws. For plan A the top share 11/128 does not depend on the seed, so the public dev seed does not leak the real one.
- Every refusal (null or equal seed, short V, bad plan, frozen-file hash mismatch, n < 200, redraw cap) is an explicit exception from `errors.py`, never an `assert`; a test runs the modules under `python -O` and requires the refusals.
- The production `leak_test` has no tokenizer parameter and writes `"tokenizer": "mf9-form-tokens.v1"` into its output; the audit checks that string and the classifier name `taskgen2.vtests.NaiveBayes.v1`. The tokenizer override exists only in the private `_leak_test` for the power check in tests.
- Freeze: `vtests.py` (the classifier's code hash is its file hash) and `tests/test_conformance.py` are hashed after this commit and before the dev draw; a later edit, even a comment, changes the hash.

## 11. CF review 2 of 02622270 (partial; 30 Nov)
- **Seed commitment:** the plan seed stays null in the repo; the key holder commits the sha256 of the secret draw seed to the ledger BEFORE the draw, which is the "fixed before any draw" step. (h, d) = (12, 8) stays in `spec_params.json`.
- **MF4 redraw check is weaker than the audit on purpose:** `pool._quick_ids` omits the hidden-set id (it needs the probes), so the redraw's collision test is weaker than `mf4_ids`; this is acceptable only because the audit runs the frozen `mf4_ids.py` on the drawn chain (audit 9b), which covers the hidden-set id too.
- **Probe stream on redraw:** redrawn tasks use `:re<n>` task seeds while the probe generator is seeded from the base seed, so a redrawn task and its first attempt share the probe random stream. Harmless; stated here.
- **Probe provenance fix after the diagnostic:** every part of every task now starts with the same number (12) of site-rule witnesses; the old "extra witnesses when too few disagree" fallback remains but did not trigger in 2000 parts per kind (dev vocabulary, made-up seeds). Before this change (12 sites witnesses absent) the fallback triggered in 2.3 % of lt_field parts and in no other kind, i.e. the kind showed in the probe count; and the lenrel wrong literal was `(L - c)` XOR a power of two, i.e. always within one bit flip of L - c by construction; it is now a uniform draw. After: near-length rate per atom kind 0 to 0.7 % (chance for a uniform draw is 192/65535 = 0.29 %).
- `diagnostics.py` is DEV-ONLY (not a gate); its output on the dev vocabulary is quoted in the message to the CF, not as a finding about the real V.
