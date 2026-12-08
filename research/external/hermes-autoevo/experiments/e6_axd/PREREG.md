# E6: Domain-agnostic active experiment design (AXD), pre-registration

Written on 2026-11-30, before any run of the evaluation engines. The development engines may be run freely while
debugging. The evaluation engines, the metrics and the thresholds below are frozen by the sha256 of this file,
recorded in `LOG.md` before the first evaluation run.

## Question

Can one mechanism, with no domain-specific modification, choose its own experiments on an unfamiliar black-box
engine, and do four things?
1. Learn the engine's behaviour with fewer experiments than strong baselines.
2. Detect that its current representation is insufficient, and expand it.
3. Accumulate experience about *the discovery process* that lowers the cost on later, unfamiliar engines.
4. Do all of this without being misled by experience from unrelated engines.

## What the researcher supplies (substrate, stated explicitly)

**S1. An input-type adapter. This is the only per-domain information.** It is one of:
- a `vector` of bounded integers (the field ranges); or
- a `sequence` of tokens (the alphabet size and the sequence length).

The output is a label in a finite set.

**S2. A generic atom grammar per input type.**
- **Vector, level 0:** f_i ≤ c, f_i = c, f_i = f_j, f_i ≤ f_j.
- **Vector, level 1:** (f_i mod c) = 0.
- **Vector, level 2:** f_i + f_j ≤ c.
- **Sequence:** features are compositions agg(filter(slice(history))).
  - Level 0: slices {since last occurrence of the current token, whole history}; filters {all}; aggregates {length,
    distinct count, count of the current token}.
  - Level 1 adds the output-conditioned pieces: filter {steps whose output was label 0}, and slice {since the last
    step at which the current token produced label 0}.
- Atoms are feature ≤ c and feature = ∞ (never seen).

**S3. The model class:** decision trees over atoms, with depth ≤ 12.

**S4. The proposal operators**, generic per input type:
- vector: uniform, mutate-one, mutate-two (coordinated), step-walk (±1 along one field from an observed point),
  recombine;
- sequence: uniform, mutate-one, splice, periodic(p), recent-reuse.

**S5. The expansion rule.** A minimum description length (MDL) comparison, with family cost = 8 bits plus
log2(#atoms added). A level is admitted when total description length (tree plus residual errors) drops by ≥ 16
bits.

**What the system decides by itself:**
- which experiments to run;
- which thresholds and constants to use (parameters);
- which *compositions* of S2 primitives matter (structure, within S2);
- when to expand to the next level;
- how to re-weight its proposal operators, and which levels to try first on the next engine (process experience).

**What it cannot do, by construction:** invent a primitive outside S2. Every "new structure" it finds is a
composition within S2, or a level of S2 that was supplied but not yet active. The write-up must say so.

## Engines

All engines are real, unmodified Python 3.14 standard-library code, except where marked.

**Development:**
- D1 `date(y, m, d)`: valid or invalid. Vector, y ∈ 0..10000, m ∈ 0..13, d ∈ 0..32.
- D2 `functools.lru_cache(maxsize=7)`: hit or miss per access. Sequence, alphabet 16, length 40.

**Evaluation** (frozen; not run until this file's hash is in `LOG.md`):
- V1 `date.fromisocalendar(y, w, d)`: vector, y ∈ 1..9999, w ∈ 0..54, d ∈ 0..8. Unfamiliar stateless engine with a
  calendar dependency.
- V2 `functools.lru_cache(maxsize=13)`: shifted parameter, alphabet 24.
- V3 FIFO cache of capacity 5. **Researcher-authored**: a `collections.deque(maxlen=5)` plus a membership test.
  The structure is unfamiliar (it needs output-conditioned history).
- V4 `ipaddress.ip_address` over 4 octet fields. Each octet is in 0..300, so the vector is unfamiliar and has range
  violations. A distribution shift.

## Arms (equal query budgets, equal candidate counts per query, equal compute per round)

- `random`: uniform proposals, no selection.
- `fixed`: a deterministic sweep. For vectors, one-field sweeps around observed points. For sequences, periodic
  patterns with increasing period.
- `qbc`: a committee of 5 bootstrap trees; pick the candidate with maximum vote entropy, from 64 proposals drawn
  uniformly over the operators. Conventional active learning.
- `axd-fresh`: qbc plus operator credit (bandit), plus the MDL expansion rule. Starts with uniform operator weights
  and the level order 0, 1, 2.
- `axd-exp`: axd with process experience carried over from the earlier engines in the order D1, D2, V1, V2, V3, V4:
  operator weights, plus the expansion priors per input type.
- `axd-shuffled`: axd with the same experience, with operator weights permuted and level priors inverted.
- `exhaustive`: reported only where the input space is small enough (never here, so it is a reference count only).

## Metrics (frozen)

- **Implementation accuracy:** the accuracy of the learned model on independently generated inputs.
  - Vectors: 4,000 uniform inputs plus a boundary set.
    - date and fromisocalendar: every (y, m or w, d) with y in a fixed list of 120 years (including centuries and
      400-year multiples), m or w in its full range, and d near the upper limits.
    - ip_address: octets in {0, 1, 254, 255, 256, 299} in all positions.
  - Sequences: 200 independent sequences from a different generator (a Zipf token distribution, length 60).
- **Q99:** the queries needed to reach ≥ 0.99 on the boundary set (vector) or on the independent sequences.
  Censored at the budget.
- **Expansion decisions:**
  - correct: the needed level is admitted;
  - false discovery: an unneeded level is admitted (D2 and V2 need only level 0; V3 needs level 1; D1 needs
    level 1 for the leap-year rule);
  - missed: needed but not admitted.
- **Compute:** atom-evaluation count, tree-node evaluations and wall time, for **all** work, proposals included.
- **Semantic gap (D1 and V1):** model and engine agreement on years 0 and 10000, against the proleptic Gregorian
  calendar written from the rule (implementation behaviour versus calendar semantics).

## Predictions (falsifiable)

- **P1.** qbc and axd reach Q99 with ≤ 0.5× the queries of `random` on D1 and V1.
- **P2.** On V3 (FIFO), axd admits level 1 and reaches ≥ 0.99. qbc, restricted to level 0, plateaus below 0.95.
  On D2 and V2, axd admits no level-1 family (no false discovery).
- **P3.** axd-exp needs ≤ 0.8× the queries of axd-fresh on the evaluation engines (geometric mean of Q99), and
  axd-shuffled is ≥ axd-fresh.
- **P4 (limit).** V1's week-53 rule depends on the weekday of 1 January, an accumulation over all earlier years.
  It is not expressible as a small tree over the S2 atoms. axd plateaus below 0.99 on the boundary set, and its
  representation-insufficiency signal (residual errors that no admissible level removes) fires.

Seeds 1 to 5 per arm. The budget is 320 queries for vectors and 160 sequence queries.

## Amendment A1 (2026-11-30, after the development runs on D1 and D2, before any evaluation-engine run)

**Development observations that motivated it:**
- D2 (LRU) is solved by every arm in the first round, at 4 queries (160 labelled steps). The learner finds
  `distinct(since last occurrence) ≤ 6`, so D2 does not discriminate between the arms.
- On D1, at 320 queries:
  - Q99 is censored for every arm.
  - Boundary accuracy: random 0.939, fixed 0.930, qbc 0.974, axd-fresh 0.990 (one seed, development).

**Changes, all fixed before evaluation:**
1. `random`, `fixed` and `qbc` get all levels from the start, the full substrate, as strong baselines. A new arm,
   `qbc-L0` (level 0 only), tests P2.
2. The representation-insufficiency signal is defined as: the final model's description length ≥ 0.5 × n·H(Y) (no
   compression of the labels), **or** residual training errors > 0 with every level admitted. P4 is judged by this
   signal.
3. Also reported, at a fixed budget: accuracy at Q = 80 and Q = 160 (vector), and Q = 8 (sequence). This is needed
   because Q99 is often censored.
4. The "conventional coding agent" arm requested by Lee is **not run**: it needs paid model calls (zero-spend
   authorisation). It is recorded as missing.
