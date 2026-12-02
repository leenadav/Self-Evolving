# EDv0 economics gate and gap priority: spec (math lane draft, 30 Nov 2026, rev 2)

Draft for `research/evo/core/economics.py`. The code is `economics.py` in this folder (Python 3.9, standard library,
`--self-test` ok, ruff clean). Rev 2 uses the Codex Phase III formulas as the PI relayed them (18:36Z). There is no
other theory: M17's p, s, c, h and the CPV lesson of #368 are reused.

## 0. Scope: four quantities kept apart (Lee, 30 Nov 18:37Z)
**This gate governs only the recurring reuse of a mechanism. A newly admitted capability is valued by its verified
coverage and its false-positive and false-negative rates, and it is never rejected because its discovery was
expensive.**

The ledger keeps four fields apart. They are never summed into one number.

| Field | What it is | Used by |
|---|---|---|
| `acquisition_cpu_s` | one-time cost of acquiring a mechanism or knowledge item (D) | this gate, amortised as D/H |
| `discovery_cpu_s` | recurring cost per gap of finding and building a fix (search, construction, verification) | this gate (inside cost_with / cost_baseline) and gap priority (C_k) |
| `dataplane_perf` | the admitted detector's own CPU, allocation and latency on the budget benchmarks | the verification gate's budgets only, never this gate |
| `capability_value` | the admitted change's verified coverage, FP rate and FN rate | admission and reporting only, never this gate |

## 1. Default-or-off, per mechanism, against a named baseline
**Input: paired development runs only.** For each dev task t, one record per mechanism m:
`{mechanism, task, cost_with_s, cost_baseline_s, valid_with, valid_baseline, wrong_with}`.

- **The baseline is named** (e.g. FRESH-M2, or the current default configuration) and reported with the verdict.
- **The cost** is charged CPU seconds to a VALID fix (the post-run validity check, not the dev accept), and the cap
  Q_s when there is none. It includes m's overhead and its exhaust on tasks it does not cover. Every task of the
  stream counts.
- **Shared verification** cancels only if both arms actually ran it. Any extra audit observation m runs is charged
  to m.

**Terms.**
- g_t = cost_baseline,t − cost_with,t.
- h_t = W·wrong_with,t, where W is the declared cost of one wrong admission (default Q_s).
- Δ_t = g_t − h_t.
- NetSaving over H uses = p·Σg − D − Σh = H·mean(Δ) − D, where D is m's measured acquisition CPU.

**Rule.** m becomes DEFAULT only if
- mean(Δ) − D/H − M·√(2 ln(1/δ)/n) > 0, and
- there was no wrong admission on dev.

Here δ = 0.05 and n is the number of dev pairs. M bounds |Δ_t| a priori: by default Q_s + W, because costs are
censored at the cap. Otherwise m is OFF, which is also the default.

Reported beside the verdict:
- the bound's radius;
- the NetSaving;
- the M17 decomposition, mean(Δ) = p·s − c − h;
- the n that this mean would need, n > 2 ln(1/δ)·(M / (mean − D/H))².

**What the bound costs in runs.** This bound is distribution-free and conservative. With M = 200 s (Q_s = W = 100 s)
and a true saving of 30 s per pair, it needs 267 dev pairs. A smaller declared M needs fewer: with M = 50 s, 20 pairs
suffice. M must be justified by the cap and W, never fitted to the data. **M is therefore the gate's main
parameter.**

**Declared before any dev run (PI, 18:39Z).** The gate config records cap_s, W, M (= cap_s + W unless a smaller
bound is justified from the cap and W), δ and the named baseline. Its sha256 goes in the ledger before the first dev
pair runs. A verdict computed under a config whose sha differs from the recorded one is void. The n needed is
reported beside every verdict.

## 2. Applicability audits and rollback
- **Applicability.** After n applicability audits with 0 errors, 1 − δ^(1/n) is reported as an empirical upper bound
  on the error rate at confidence 1 − δ. For example, 59 audits give about 0.05. It is never a correctness guarantee.
  With any error, no bound is reported.
- **Rollback.** A rollback check every k uses bounds the extra regret of a bad default at about k·M + D.

## 3. Gap priority
Only gaps triaged "missing capability" are eligible. Every other label is recorded and abstained. For an eligible gap
of mechanism class k (constant refit, new rule, dispatch, …):
- score = P_k / C_k: expected verified gain per CPU second;
- P_k = (closed + 1) / (attempts + 2);
- C_k = the class's mean charged CPU per attempt (Q_s when none is logged).

**Exploration.**
- Untried gaps go first.
- A fixed exploration share of 0.2 (every 5th pick) goes to the least-tried gap.

Ties go to the oldest gap. It is deterministic, with no learned scheduler.

## 4. What the ledger must log
- Per task and configuration:
  - CPU per stage;
  - the valid-fix bit;
  - the wrong-admission bit;
  - which verification and audit observations ran.
- Per gap: family and mechanism class.
- Per mechanism: acquisition CPU.

The paired baseline runs are the gate's main cost.

## 5. Limits
- W and M are declared, not measured. The verdict is conditional on them.
- There is one test per mechanism with no multiplicity correction. With 4 mechanisms the family-wise rate is at most
  about 0.19.
- Class-level close rates assume gaps of a class are exchangeable.
