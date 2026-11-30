# M12. Closing the hypothesis space by graded composition: two edits at additive cost

Mathematical research lane (Opus), 2026-11-30, on my own initiative. Experiment: `research/rnd/two_edit/` (prereg `d3d35bd`, results `RESULTS_TWO_EDIT.md`). Public T demo pool only. Labels as in `README.md`.

## 0. Finding
1. **On T's public demo pool, a greedy second edit takes single-template coverage from 61 to 92 of 160 tasks, at 1.35 × the single-edit checks.** All 31 new fixes pass the holdout probes. All five preregistered predictions held. [N]
2. **Every two-edit fix repeats one edit kind at two sites.** The demo gaps are one change applied consistently, which points to a *lifted* edit primitive. [N, observation]

## 1. Why the cost is additive [T]
Let S₀ be the set of training disagreements, and let a fix be a pair (e₁, e₂).
- **Clean partial.** e₁ is a clean partial when it removes a non-empty part of S₀ and breaks no probe that T already gets right.
- **Separable gap.** The gap is separable when the fix splits as S₀ = A₁ ⊔ A₂, with each eᵢ repairing exactly Aᵢ and touching nothing else.
- **Proposition (greedy cost).**
  - On a separable gap, each eᵢ is a clean partial of the original engine. After applying e₁, e₂ is a full fix of the edited engine.
  - So a greedy step that applies some clean partial and then searches once more finds a full fix in ≤ N₁ + N₂ checks, against N₁·N₂ exhaustively, **provided the partial it picks first is one of the eᵢ**.
  - With B partials tried in rank order, the cost is ≤ N₁ + B·N₂.
- **Measured.** The top-ranked partial was the right first edit on all 31 closed tasks, so B = 1 sufficed.
- **Limit.** A gap is not separable when the edits interact, that is, when neither edit alone is clean. An example is two overlapping rules, where fixing one alone mislabels probes the other now catches. The 52 tasks with no clean partial are candidates for that case. Greedy composition cannot reach them, and a joint or lifted step is needed.

This is forward stepwise selection under a monotone, graded score (cf. greedy set cover and stepwise regression; prior art "mem"). The contribution is the separability condition and the measurement here, not the method.

## 2. Consequences
- **For the M2 space (Lee's "spaces, not templates").** Composition by graded steps is the cheapest extension of the space found so far. It is additive in cost, uses only the training gate, and showed no holdout overfitting here. It should be a space operator in M2, with the partial ranking as the proposer.
- **For E-CUM on T.** E-CUM's frozen rev-1 space covers about 38 % of demo tasks. A composition operator would raise in-space coverage to about 58 %. That changes E-CUM's supply arithmetic (K from the pilot's accept rate), and it is a decision for the PI and theorist, not a silent change.
- **Next primitive, prediction [P].** A lifted edit applies one (kind, value rule, offset) to every site of the same form, as a single candidate. It is predicted to recover the 31 two-edit fixes at single-edit cost. It is also predicted to reach a few of the 52 tasks without a clean partial, where the two sites must change together. This needs its own prereg.

## 2b. The first edit predicts the second (post hoc, descriptive) [N]
On the 31 closed tasks, the second edit's rank in step 2 was recomputed with one change to the order: candidates that share the first edit's (kind, value rule, offset) go first, then those that share its kind, then the rest in space order.
- The median rank falls from 282 to 5, out of a median 330 candidates. The mean gain is 5.6 bits per task, and no task got worse.
- The rule was chosen after seeing the same-kind pattern, so this is not evidence. It is a **within-task, self-acquired prior**: an accepted partial edit is knowledge about the rest of the gap.
- An out-of-sample test must use fresh pools. Under the contract falsifier's contamination rule, sealed 1 and 2 count as seen for operators built from this result.

## 3. Limits
- The coverage is in-sample: grammar rev 1 was tuned on this pool. Sealed-pool coverage is for the key holder.
- Holdout probes are a finite check. 31 of 31 passing bounds the holdout failure rate at about 9 % at 95 % (rule of three), not at zero.
