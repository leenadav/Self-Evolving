# Independent kind-share mode: design and pre-stated tests

Written and committed before any V14/V15 run. Cause (V11, #297 and the ablation #298): in the legacy sampler the gap kind's traffic weight is set to
`w_gap = target / q` (`m3_bundle.py`, `_build_inputs`) and the traffic mixture adds `beta` on top, so the gap kind is rarer than the average kind by construction,
and a kind-prior-only ranker recovers the gap. The agreement filter on ordinary inputs thins the gap kind a further `(1 - q)`.

## Mode (discovery variant only; `--independent-kind-share`, `kind_share_beta=` in `generate.draw` and `Task`)
1. Kind shares: Zipf(0.7) shuffled by `rng_for("kind-weights", family, seed)`. A function of (family, seed) only, so it cannot depend on where the gap is.
2. Gap kind: uniform over the kinds that have a site of the key (seeded `rng_for("gap-kind", ...)`), the site uniform within the kind. A drawn kind with share < beta is re-drawn
   (never capped: a cap would change beta); `repicks` = draws rejected before the accepted one. No kind with share >= beta: the task is refused (`KindShareRefused`), the draw
   goes on to another family and seed, and the refusals are counted per accepted task (`draw_info.kind_share_refusals`; the rate is reported by V15).
3. Traffic: draw the kind from its share; if it is the gap kind, a gap input with probability `beta / share`, else an ordinary input drawn from that kind by rejection within the kind
   (no cross-kind thinning). Realised gap mass = beta. The ordinary and companion-negative samples of the task use the same kind-first rule.
4. Reporting: `beta_est` keeps its meaning (mass realised on the traffic). New key fields: `target_derived = share * q` (the gap mass the task would have under D; no longer a knob;
   the old free `target` is not drawn in this mode), `kind_share_mode`, `kind_share` (gap kind, its share, repicks, first-draw kind, all shares), `kind_share_refusals`.
   A task with q > 0.95 (no ordinary input in the gap kind) is refused too.
5. The legacy sampler is unchanged and stays the default (the repair variant and every existing bundle hash are untouched); the mode is opt-in per call.

## Tests (alpha and rules fixed here, before the first run; development seeds 11, public, not V11 seeds)
- **V14 kind-prior-only ranker at chance.** Sites ordered by the empirical traffic share of their kind (ascending = rarest first, and descending), ties broken uniformly. For k = 1 and k = 10:
  excess = mean over tasks of (P(gap site in the first k) - k/M). Pass iff the 95 % interval of a family-cluster bootstrap (2000 resamples) contains 0, for all four (direction, k) cells. The legacy sampler
  is reported alongside (not in the verdict) to show the test has power.
- **V15 gap-kind share rank uniform.** Randomised PIT `u = (rank - 1 + U)/S` of the gap kind's share rank among its S kinds (U seeded); one-sample Kolmogorov-Smirnov against U(0,1);
  pass iff p > 0.01 (alpha = 0.01). Reported: mean re-picks, tasks with a re-pick, the refusal rate.
- All existing discovery V-tests (V1, V4, V5, V11, V12, V13) rerun with `--independent-kind-share`, and the default (legacy) run is rerun unchanged.
- V11 rule revision 2 runs only on fresh seeds the baselines author registers after the commit is pinned (never 10001-10200).
