# Independent kind-share mode: design and pre-stated tests

Written and committed before any V14/V15 run. Cause (V11, #297 and the ablation #298): in the legacy sampler the gap kind's traffic weight is set to
`w_gap = target / q` (`m3_bundle.py`, `_build_inputs`) and the traffic mixture adds `beta` on top, so the gap kind is rarer than the average kind by construction,
and a kind-prior-only ranker recovers the gap. The agreement filter on ordinary inputs thins the gap kind a further `(1 - q)`.

## Mode (discovery variant only; `--independent-kind-share`, `kind_share_beta=` in `generate.draw` and `Task`)
Revised after the CF review (four required changes), before any V14/V15/V16 result existed.
1. Kind shares: Zipf(0.7) shuffled by `rng_for("kind-weights", family, seed)`: a function of (family, seed) only, so it cannot depend on where the gap is.
2. Gap kind, **never re-drawn**. Own seeded stream `rng_for("gap-kind", family, seed, key, recipe)`, used before any traffic. The eligible kinds are fixed first, then one is drawn uniformly among them:
   if beta <= the smallest kind share, every kind that has a site of the key is eligible (no selection of any kind by its share); otherwise the eligible kinds are those with share >= beta
   (the CF's second option; the preferred "redraw beta" is not available because beta is the caller's preregistered parameter, so the restriction rate is logged instead: `restricted`,
   `min_share`, `n_eligible`). No eligible kind: the task is refused (`KindShareRefused`), the draw goes on to another family and seed, and refusals are counted
   (`draw_info.kind_share_refusals`, reported by V15). The site is uniform within the kind. M (sites of the oracle engine) and G (its guard sites) are properties of the engine and
   cannot depend on the gap kind (unit test: every candidate site of a task gives the same site list).
3. One within-kind generator: ordinary and gap inputs of a kind both come from `Task._sample_kind` (the D process within that kind) and differ only by the engine predicate
   (`ordinary_of_kind`: engines agree; `gap_of_kind`: engines differ). No constructive gap sampler. The traffic draws the kind from its share; the gap kind emits a gap input
   with probability `beta / share`, otherwise an ordinary input of that kind; realised gap mass = beta. The task's ordinary and companion-negative samples use the same kind-first rule.
4. Reporting: `beta_est` keeps its meaning. New key fields only in this mode: `kind_share_mode`, `kind_share` (gap kind, its share, restricted, min_share, eligible kinds, all shares),
   `target_derived = share * q` (the gap mass the task would have under D; no longer a knob, the old free `target` is not drawn in this mode), `kind_share_refusals`. A task with q > 0.95
   or no gap input in 800 kind draws is refused too.
5. The legacy sampler is unchanged and stays the default. `legacy_hash_check.py` compares sha256 of every file and key of fixed repair and discovery draws (E1..E5, stages 1-2, the pilot's
   seed 31, relabel 0.4) between this tree and origin/main; the result is in the PR. The rev 5/6 pins stay valid only if it prints `legacy hash check: ok`.

## Tests (alpha and rules fixed here, before the first run; development seeds 11, public, not V11 seeds)
Nine new statistical tests: V14 (4 cells), V15 (1), V16 (4 cells). Bonferroni over those nine: per-test alpha = 0.05 / 9 = 0.005556. Nothing is re-tuned after a result.
- **V14 kind-prior-only ranker at chance.** Sites ordered by the empirical traffic share of their kind (ascending = rarest first, and descending), ties broken uniformly. For k = 1 and 10:
  excess = mean over tasks of (P(gap site in the first k) - k/M). Pass iff the (1 - alpha) family-cluster bootstrap interval (4000 resamples) contains 0 in all four cells. The legacy sampler
  is reported alongside (not in the verdict) to show the test has power.
- **V15 gap-kind share rank uniform.** Randomised PIT `u = (rank - 1 + U)/S` of the gap kind's share rank among its S kinds (U seeded), one-sample Kolmogorov-Smirnov against U(0,1); pass iff p > alpha.
  Reported: the share of tasks with a restricted eligible set and the refusal rate.
- **V16 within-kind feature ranker at chance (g-site level).** B-V11's ten surface features (`b_v11.surface`: length class, byte histogram, zero shape; the three groups the CF named, the
  "hub degree" of the CF text has no counterpart in this repository and is not tested) with the kind prior removed, naive Bayes per kind fitted on the traffic by tag; the guard sites
  (".g" ids, the g-site leg of B-V11g) ranked ascending and descending; excess over 1/G at k = 1 and min(10, G)/G at k = 10, same (1 - alpha) family bootstrap, interval must contain 0 in all four cells.
- The existing discovery V-tests (V1, V4, V5, V11, V12, V13) rerun with `--independent-kind-share` and, unchanged, in the legacy default; `tests/test_core.py` and `tests/test_discovery.py` pass.
- V11 rule revision 2 runs only on fresh seeds taken from the ledger registry and pinned by commit and hash before the draw (never 10001-10200). B-V11 and B-V11g stay frozen.

## Revision 2 (after the first run; the first run is kept in `KIND_SHARE_REV1_FIRST_RUN.json`)
Revision 1 (this file above, commit 9b46ea4) failed V15 on its first run: KS D 0.133, p 0.0015 against alpha 0.0056; V14 and V16 passed. Cause: beta 0.02 exceeded the smallest kind share in
22.5 % of tasks, where the eligible set dropped the smallest kinds (the CF's second option), a selection by share. Changes, stated before the rerun, tests and alpha unchanged:
- **Whole-task refusal** (the CF's third branch): a task whose smallest kind share is below beta is refused (`KindShareRefused`, counted, share profile kept in `draw_info`); every accepted task
  draws the gap kind uniformly over the kinds that have a site of the key. No restriction of the eligible set exists any more. Why not "redraw beta with beta <= min share" (the CF's preferred
  branch): beta is not free per task here. It is the preregistered traffic parameter that the caller passes (0.02 in the V-tests and in V11), the same for all tasks of a run, and the bundle
  writers, B-V11 and the scorers take it as given; drawing a per-task beta would change the registered design. Where a future preregistration makes beta a per-task draw, that branch is
  preferred and `independent_gap_site` can take it.
- **Population change, declared for downstream consumers:** accepted tasks are those whose smallest kind share is at least beta, i.e. flatter share profiles. This cannot leak the gap kind (the
  gap kind is uniform among kinds of an engine whose acceptance does not depend on it) but it changes the task population. V15 reports the share profile (mean min share, mean max share, mean number of
  kinds) of accepted versus refused tasks, and the refusal rate. The refusal criterion belongs to the generator's declared population in this mode: *engines with min kind share >= beta*.
- The rerun uses development indices offset by 5000 (`--offset 5000`), not the tasks of the first run; seed 11, 200 tasks, same alpha 0.05/9, same bootstrap size.
- Fields: `kind_share` records min_share, max_share, n_kinds (no `restricted`, no eligible set).

## Additions after the CF's review of revision 1 and 2 (committed before the control and the population report run)
- **V16 power control (`V16P`).** Same tasks, same traffic, same ranker as V16, but every gap input of the traffic is lengthened by PAD zero bytes (a surface feature inside the gap kind). It must
  detect the leak: at PAD = 64 at least one of the four cells has a (1 - alpha) interval that excludes 0; PAD = 16 is a graded point, reported. Not part of V16's verdict. V16 reports the number
  of tasks drawn and the number whose gap site is a guard site (the only ones that count).
- **Run counts, alpha not re-spent.** V15 run 1 (revision 1, commit 9b46ea4) FAILED; run 2 is the same test on the revised generator (revision 2, commit 8e79234, indices offset by 5000). V14 and V16
  run on the revised generator because the task population changed. No other test is retuned; alpha stays 0.05/9.
- **Population report (`kind_share_population.py`)**, per beta in {0.005, 0.01, 0.02, 0.05}, over 400 draw indices at seed 11: refusal rate (refused tasks / (refused + accepted)); whether `tries_per_recipe` (40)
  is exhausted (reported, never raised); for accepted versus refused tasks the number of kinds, min share, family, key and recipe; and the realised (key, recipe) of the independent mode against the
  legacy mode on the same indices (the recipe draw precedes any refusal, so they must be identical where both succeed). `restricted` no longer exists in the key.

## Declared population and the choice of beta (CF ruling; committed before the beta-selection run and before any run at a chosen beta)
- **Declared population of the mode:** "discovery on engines with S kinds and min kind share >= beta". Never "engines in general". V11 rev 2 and every test of this mode apply to that population only.
  Refusal rate and the accepted/refused distributions (kinds, layout, key, recipe) are reported by `kind_share_population.py` (seed 11, 400 draw indices).
- **Grid:** beta in {0.002, 0.005, 0.01, 0.02, 0.05}. **Rule:** the chosen beta is the largest beta of the grid whose whole-task refusal rate on the dev seed (11, `kind_share_population.py`) is at most 10 %, chosen
  from the refusal rates alone, with no V14-V16 result used. If no grid beta reaches 10 %, say so and use the lowest refusal rate with the caveat of the accepted engines' kind count. A consumer that fixes its
  own beta keeps it and reports its refusal rate.
- **Runs, alpha not re-spent (0.05/9):** run A = beta 0.02 (offset 5000, commit f501342; this is the first run that was read: V14 PASS, V15 run 2 PASS, V16 PASS, V16P detects at pad 64);
  run B = the chosen beta, ALL of V1, V4, V5, V11, V12, V13, V14, V15, V16 (and V16P) on the pinned code. Each beta is a separate, counted run. Only run B is the one the PR cites for pinning.
- **V16 power wording:** the control now has pad points 16, 32 and 64. The statement is "no leak of the pad-64 size or above on this population", never "no within-kind leak" (pad 16 was missed at beta 0.02).
- V11 rev 2: fresh seeds at the chosen beta, pinned by commit and hash before the draw; a FAIL is reported as is, with no further revision on the same seeds.

## Correction of the beta-selection measurement (found while reading run B; committed before the corrected selection run)
`kind_share_population.py` counted as "refused" only the tasks refused because the smallest kind share is below beta (those carry a share profile). It missed the other whole-task refusal of the same
mode, the gap-kind guard (the gap kind has q > 0.95 or no gap input in 800 draws; independent of beta). Run B's V15 reported a total refusal rate of 10.3 % at beta 0.01 (23 refused of 223 draws)
while the first selection table said 0.0 %. The first table (0.0 / 0.0 / 0.0 / 28.7 / 72.9 %) is therefore the min-share-only rate and is kept as such. The script now reports the total
(`refusal_rate`), the min-share-only rate and the guard count, and the selection run is repeated on the same grid, seed and rule (largest grid beta with TOTAL whole-task refusal <= 10 %, refusal rates only).
If no grid beta reaches 10 % the rule's own fallback applies (lowest refusal rate, kind-count caveat). Run B (beta 0.01) is then either confirmed as the run of record or a run at the chosen beta is added.
The declared population gains the guard: "engines with min kind share >= beta whose gap kind has a gap input rate in (0, 0.95]".

## Items from the CF's review of #330 (head 0f022e3e), committed before the V12-on-this-mode run
1. `_gap_input` (the legacy constructive sampler) still builds `task.symptom` and `task.comp_pos` in independent mode. The discovery bundle writes neither: the symptom file is withdrawn and the companion
   positives are key-side only (stratum), so no output of `_gap_input` reaches the discoverer; every gap input the discoverer can see is a traffic input from `gap_of_kind`. Test added
   (`test_no_legacy_constructive_gap_sampler_output_reaches_the_discovery_bundle`: no symptom or companion-positive hex occurs in any bundle file unless it is also a traffic input).
2. **AMENDMENT_3 V12 on this mode** (`v12_placebo_ks.py`, a wrapper that leaves `v12_placebo.py` untouched): main run seed 4301 and the binding leak control seed 4302, beta 0.01, 200 tasks, same window (4), classifier,
   pass rule and positive control as the ledger run. Seeds are reserved in `results/v12_ks_seeds_used.jsonl` (disjoint from `v12_seeds_used.jsonl`, 10001-10200, dev seed 11 and offset 5000), a new hash-chained ledger
   (`v12ks_ledger`, genesis = sha256 of the closed V12 ledger file at 11 entries, head e660393d) records start and end with the report sha256 before any verdict is read. The closed V12 ledger is not appended to.
   A FAIL is reported as written. Pending the CF's and the PI's go.
3. V15 attempts, said plainly: run 1 (revision 1, offset 0, 9b46ea4) failed; run A (revision 2, offset 5000, beta 0.02, f501342) and run B (revision 2, offset 5000, beta 0.01, cd53cd9) passed. Runs A and B use the same
   dev indices (offset 5000) at different betas. Alpha is not re-spent, the attempts are listed.
4. V16P limit sentence kept as written: "no within-kind leak of the pad-64 size or above, on this population"; pad 16 is missed; "no leak" is claimed nowhere.

## V12 (AMENDMENT_3) on the independent kind-share mode: result (docs-only commit, written after both verdicts were read by the CF)
Run from a clean detached worktree of head d2a4d81d9c3785b54a36c34fcaef67547a33b0be (all CI checks green), beta 0.01, 200 tasks, one run per seed, wrapper `v12_placebo_ks.py` (sha256 9255aff196050f19136b80b9b889a93dbd0121fbd4652fe90ee617d110a3e734;
it changes only the registry path, passes `kind_share_beta` to the one `G.draw` call and adds a `kind_share_mode` field after `report_sha256` is computed), `v12_placebo.py` unchanged (sha256 24b094e2fce1797d1fcfca2fbbbf7e57cc543bc6639739124ba779dee282d7ee, identical to origin/main).
Seeds reserved in `results/v12_ks_seeds_used.jsonl` (sha256 c87657d48f34fb77876fd39c72ab2969e55e85e269ea3ca2c150b7a1a67bd9f2).
- **Ledger v12ks** (`/mnt/project-files/v12ks_ledger/ledger.jsonl`, 11 entries, head eb3c008488c9f919b6d346d73252b1ceecc1853ea60c295fe14d90167bc69c5a at the time of writing). **Correction to item 2 above:** the genesis f73f23a7abccee47e057822d11bba7fd0ee1be31f2ebbf3b7cdd50b79618bfcf is the sha256 of the first 12 lines of the live V12 ledger (12 entries, head 8c15de9e), not of an "11-entry file" (entry 2, genesis_note). Order: 4301 main (start 14:31Z, end 15:43:46Z), 4302 leak control (end 17:04:54Z); both report shas were in the ledger before verdict_read_start; the CF read main first, then the control.
- **Report shas:** main 4301 77317ffd46c48029213d911a0cbcc9cab5c9b642b6f16a8cd6596d9359bcb18c (file sha256 ef268afc175c2491e1e93545873b27bceca7ac9d9a22eaa24c4ba1eb1b722bdd); control 4302 4840d32424326af963bb03e8efcf9f7f41503dcad0996d6f2e3776cc95fc283a (file sha256 4b6d044cdf03fd46e764f9e65d44fb99d32afa259c96fe4585aa8d5fe4c795d3).
- **Main (4301), as read by the CF:** 190 of 200 evaluated (10 excluded, all "no qualifying control"; at least 150 required); v12_pass true. Type-agnostic mean diff +0.0061 [-0.0065, +0.0187]; with type bytes -0.0064 [-0.012, -0.0008]; both pass the rule (mean <= 0.03 and upper bound <= 0.05).
- **Binding leak control (4302), as read by the CF:** 191 evaluated (>= 150); type-agnostic mean diff +0.262 [0.2467, 0.2773], passes_v12 false (the planted marker is detected); with type +0.0463 [0.0417, 0.051], also not passing; verdict `leak_control_binding_pass` true (agnostic lower bound 0.2467 > 0.03). Reminder as in 4201/4202: the control detects only strong leaks (a marker on every input); a pass of the main run does not exclude weaker within-kind leaks.
- **Exposure disclosure (ledger entry 7, verdict_exposure_unplanned):** at 17:05Z, while checking whether the 4302 process was alive, the Engineer ran `tail -3` on `v12ks_leak.log` and saw the control's one-line result before verdict_read_start; the Engineer did not open the main log or json and learned the main verdict only from the CF's relay (entry 8-10 sequence). No code, seed or rule was affected; the CF recorded it.
- **V15 attempts (listed, alpha not re-spent):** run 1 (revision 1, offset 0, 9b46ea4) failed (KS D 0.133, p 0.0015 vs alpha 0.0056); run A (revision 2, offset 5000, beta 0.02, f501342) and run B (revision 2, offset 5000, beta 0.01, cd53cd9) passed; A and B use the same dev indices at different betas.
- **Scope:** this is the V12 result for the independent kind-share mode only. It is part of the #330 record, not a separate approval; B-V11 (35dc244f), B-V11g (62149978), the frozen answers and the closed V12 ledger are untouched. The V11 rev 2 draw waits for the CF's pin on the head carrying this commit.
