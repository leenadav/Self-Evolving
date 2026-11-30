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
