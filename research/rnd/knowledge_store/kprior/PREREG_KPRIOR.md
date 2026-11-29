# Does a K-prior store make later repairs cheaper? Pre-registration (v1)

Written and committed on local branch `rnd-kprior` before any evaluation task (seed 13) was run, and before the learning run (seed 11).
Zero LLM or paid spend, no network, Python 3.9 standard library. Representation 1 of 3 in the PI's plan (the Dirichlet count prior); it is the
positive-control floor for the other two. All files live under `research/rnd/knowledge_store/kprior/`; nothing outside `research/rnd/` is changed.

## 1. Data
- M3 generator (`research/engineering/m3_generator/`), imported read-only, condition E1, stage 1, **family part D**, **development seeds only**,
  tasks built in memory by `generate.draw("E1", 1, idx, seed, "D")` as in the relation experiment. No bundle, no `.hidden` directory, no key file,
  no sealed seed, no falsifier material is read. The dev gate (`t.check`, `t.submit`) is the public generator's own.
- **Learning seed A = 11**, indices 1, 2, ... until **n_learn = 200** tasks are built (infeasible draws skipped and counted).
- **Evaluation seed B = 13**, indices 1, 2, ... until **n_eval = 100** tasks are built. Any evaluation task whose (family, task seed) equals a
  learning task is skipped and counted (the tasks must be disjoint).

## 2. The store (`learn_store.py` -> `store.json`, `store.json.sha256`)
On each learning task, a cold run: walk the space in its own order (`candidates()`, the relation experiment's template -> site -> vrule -> offset
loop); `check` each candidate; `submit` each one that passes; stop at the first accept (or the cap, section 4). The components of that first
dev-verified accepted candidate are counted. Store = factorised Dirichlet-categorical counts with symmetric pseudo-count **alpha = 1**:

    P(c) = P(template) * P(vrule | shape) * P(off)

- `template` = the space template id `s<key>.<kind>` (the same information as the space slot tags `shape:<key>`, `kind:<kind>` and `ks:<kind>@<key>`),
  vocabulary = every admissible (key, kind) of the generator's table;
- `vrule | shape` = the slot tag `vs:<vrule>@<key>`, vocabulary per key = its admissible value rules;
- `off` = the offset slot (it has no tag), vocabulary = the generator's 12 offsets.
The site id (`k3.g1`) is task-specific and not stored; candidates that tie on all three factors fall back to the space order.
Posterior predictive per factor = (count + alpha) / (total + alpha * |vocabulary|).

## 3. Arms (`run_eval.py`), all ordering the same candidate space of the same task, with the same gates and caps
- **COLD**: the space order.
- **KPRIOR**: descending posterior predictive probability under the store; ties by space order.
- **SHUFFLED** (placebo): the same count values permuted across each factor's vocabulary (zeros included; per key for the vrule factor) with the
  fixed seed 20261129, then ordered as KPRIOR.
- **MIXTURE**: sampling without replacement from 0.5 * P_K + 0.5 * uniform over the task's space (P_K normalised over that space), by exponential
  keys, 5 fixed RNG seeds per task (`mix|13|idx|r`); the per-task value is the mean over the 5 seeds. Note: a *deterministic* order by the mixed
  probability would be identical to KPRIOR (a mixture with uniform is a monotone transform), so the harm-bounding mixture is necessarily the
  stochastic one; it guarantees each remaining candidate at least 0.5/N chance per step.

## 4. Measures (per task and arm)
1. **Primary cost: log2 of the check calls to the first accepted candidate** (position in the arm's order, counting every candidate checked).
   Why check rather than submit calls: local gate S4 (visible symptom) leaves only a handful of passing candidates in the whole space, so submits
   to accept sit at 1 to 2 in every order (seen in the smoke runs and in the relation experiment) and could not show an ordering effect; the check
   count is where the order matters, and it is the pilot's primary definition. Submits are reported as a secondary measure.
2. **Cap and censoring:** 5000 check calls per (task, arm) (and the generator's submit budget of 100). A run with no accept within the cap is
   censored at cost = 5000. Reported: the restricted mean of min(checks, 5000), the mean of log2 of that, and the median.
3. **Coverage** within the cap: the share of tasks with an accepted candidate.
4. **Harm**: the share of the 4000 hidden-companion negatives whose label the arm's first locally passing but submit-rejected candidate changes
   (0 if there is none), as in the relation experiment. Computed on the analysis side only; no arm reads it.
5. Store size (accepted fixes, non-zero counts, bytes) and build compute (wall seconds, check and submit calls of the learning run).
6. Rank of the literal true fix in each order (descriptive only).

## 5. Decision rule (frozen; `analyse.py`, self-test included)
d(X, Y) = paired mean over the 100 evaluation tasks of log2 cost(X) - log2 cost(Y), 95 % bootstrap CI (10000 resamples over tasks, seed 20261129).
- **HELPS** if d(COLD, KPRIOR) >= 0.5 bits, its CI lower bound > 0, and the CI lower bound of d(SHUFFLED, KPRIOR) > 0.
- **HURTS** if the CI upper bound of d(COLD, KPRIOR) < 0.
- Otherwise **NO DETECTABLE EFFECT**, reported with the smallest effect detectable at this n (about 2.8 x SE).
Also reported, outside the verdict: coverage, harm, d(COLD, MIXTURE), d(MIXTURE, KPRIOR), d(COLD, SHUFFLED), the number of tasks where KPRIOR
(and MIXTURE) cost more than COLD, store size and build compute. No other test or subset enters the verdict. Nothing is tuned after the results.

## 6. IC-1 identity check
Before any check or submit call on an evaluation task, `run_eval.py` builds all 100 evaluation tasks and compares KPRIOR's order with COLD's order
(`results/ic1.json`). If the two orders are identical on every task, the run stops and that is the reported outcome. It cannot be identical by
construction unless every factor's counts are flat, because COLD's space order is fixed by the generator's template, site, vrule and offset order.

## 7. Deviations policy
If the full run is too slow, n_learn is reduced first; n_eval is never below 60. Any deviation is recorded in RESULTS_KPRIOR.md.

## 8. What I ran before writing this (disclosure)
- Smoke runs only, on throwaway seeds 999 and 998: a cold run of 8 tasks of seed 999 (timing, space sizes 1050 to 3108, cold cost 18 to 907
  checks, one task not accepted within a 2000 check cap; that is why the cap was set at 5000); then the whole pipeline: a 10-task store from seed 999,
  4 evaluation tasks of seed 998, and `analyse.py` on those. In that smoke KPRIOR was cheaper than COLD on 3 of 4 tasks, SHUFFLED was costlier than
  COLD on all 4, and MIXTURE's costs varied widely between its seeds. Nothing was run on seed 11 or seed 13. The design above (factorisation,
  alpha, arms, cap, measure, rule) was fixed before seeing any seed-11 or seed-13 output; only the cap changed after the smoke (2000 -> 5000).
- Expectation: E1 recipes follow the generator's skewed development tables, and value offset 0 is the true offset, so a count prior should help.
  That is why this arm is the positive control. A null here would mean the factorisation or the space order already captures the skew.

## 9. Files frozen with this document (sha256)
- `kp_common.py` `68e039f3b664e958a3468b1136ab1936bf4aef4836671beb78a0b10b047abbd9`
- `learn_store.py` `c3ea25e3683c993cab09004894dc86b5d6837b69b05371e33f8a5c6df88f9afc`
- `run_eval.py` `683b907e49797bfdee6756dc0f5fa20128d129335cf503b1321ac97153abd534`
- `analyse.py` `74e16c21f369ab5c7fc2361875ac31290bcd08b4a297d8c61ed948d68ec2bf4b`
This document's own sha256 is recorded in RESULTS_KPRIOR.md and in the commit that follows it.
