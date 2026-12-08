# E7: from recognising missing knowledge to constructing it. Pre-registration

Written on 2026-11-30, before any evaluation run. Development runs are allowed only on what is marked "dev".
After any amendment, the sha256 of this file is recorded in `LOG.md` before the first evaluation run.

## Six questions, each with its own part

- **Part A:** concept construction, generalisation, controls and certificates (directions 1, 2 and 6).
- **Part B:** shared blind spots (direction 3).
- **Part C:** research economics (direction 4).
- **Part D:** diagnosis of the failed cumulative memory, and its replacement (direction 5).

## Substrate supplied by the researcher (stated before running)

**A-S1, the residual-slice extractor.** Given the inputs the current model gets wrong:
- fields whose value is constant across the errors define a *slice*;
- the remaining fields with many distinct values are the *argument*.

The target concept is then c(arg) = the engine's label on the slice.

**A-S2, the concept constructors** (all generic over integer arguments):
- **C0 lookup:** memorise the queried values. This is the null constructor.
- **C1 periodic table:** find the smallest P ≤ N/2 with s(y) = s(y+P) on all queried pairs. The concept is
  s(y0 + ((y − y0) mod P)).
- **C2 residue partition:** feature L(y) = (Σ_i a_i·((y+o) mod m_i)) mod k, together with up to 3 divisibility flags
  [y mod m = 0]. The search space is:
  - m_i taken from M = {2,3,4,5,7,8,10,25,100,400}, with |{m_i}| ≤ 3;
  - k a prime in {2,3,5,7,11};
  - coefficients a_i in 1..k−1;
  - offset o in {0, −1};
  - flags from {y mod m = 0 : m ∈ M}.

  The concept is the label table over the joint cells, and it is accepted only if every cell is pure on the
  training data.

  **Declared:** the family "linear combination of residues, reduced mod a small prime" is supplied. M contains
  calendar-relevant round numbers (4, 100, 400), and that is an acknowledged leak toward calendars. The system
  chooses moduli, coefficients, k, offset and flags.

**A-S3, MDL acceptance.**
- L(C0) = N bits.
- L(C1) = log2(N/2) + P.
- L(C2) = log2(#C2 candidates searched) + #cells.
- The label baseline is N·H(s).
- A concept is accepted if L ≤ N·H(s) − 16 bits. The full search size enters through log2(#searched)
  (a Bonferroni-equivalent cost).

**A-S4, the certificate** attached to an accepted concept. It is a JSON object holding:
- the slice;
- the argument range trained;
- the constructor and its parameters;
- the training N;
- the MDL margin;
- n_v independent verification queries drawn uniformly from the *verification range*. Verification years are
  drawn only after construction.
- error bound: with 0 errors, the error rate is ≤ 1 − 0.05^{1/n_v} at 95 %;
- the applicability test: "on a new engine, draw n_check = 30 arguments in the engine's domain. The concept applies
  iff it predicts all 30."

## Part A: engines and data

**Engines:**
- **Source engine:** V1 (`date.fromisocalendar`). The slice must be *found* by A-S1 from E6's model errors: refit
  axd-fresh at seed 1 and take its boundary-set errors.
- **Training arguments:** years 1..1000, all queried (1,000 queries, counted).

**Generalisation tests:**
- G-near: years 1001..3000.
- G-far: years 7000..9999.
- G-transfer: the structurally different engine `date(y, 12, 28).isocalendar().week == 53`. It returns the ISO
  week count and has no slice to find.
- G-unrelated: `calendar.isleap(y)`. The concept must be *rejected* by the applicability test.
- G-unrelated2: `date(y, 1, 1).weekday() == 3`. Related but different, and it must be rejected.

**Controls**, each with the same constructors, search and acceptance rule:
- K1 random labels: 30 Bernoulli label sets over years 1..1000, with the same base rate as the 53-week set.
- K2, structured but misleading:
  - (a) digit sum of y ≡ 0 (mod 7);
  - (b) a regime change: the 53-week rule for y < 600 and its complement for y ≥ 600, so it is structured only
    piecewise;
  - (c) LCG bits with period 4096 > N: x_{t+1} = (1103515245·x_t + 12345) mod 4096, label = bit 11.

**Predictions:**
- **PA1.** C2 is accepted for the 53-week concept. Accuracy on G-near and G-far is ≥ 0.999.
- **PA2.** C1 is also accepted (P = 400) and generalises equally well. MDL prefers C2 (fewer bits).
- **PA3.** On K1, 0 of 30 sets are accepted by any constructor. On K2a and K2c, nothing is accepted.
  - On K2b, either nothing is accepted, or the accepted concept is caught by G-far (accuracy < 0.9) and by the
    certificate verification (≥ 1 error in n_v = 60).
- **PA4.** Added as a new atom (a feature of argument y), the concept brings V1's boundary accuracy to ≥ 0.999
  with no more than the E6 query budget (320 queries plus the 1,000 construction queries).
- **PA5.** The applicability test accepts the concept on G-transfer (where it predicts perfectly) and rejects it on
  G-unrelated and G-unrelated2.
- **PA6, mechanism versus explanation.** The accepted C2 concept is *not* the CPython mechanism. CPython computes
  `ordinal(y,1,1) mod 7` and `is_leap`, while C2 uses a residue combination. They are reported as behaviourally
  equivalent on the tested range only.
  - Additionally, the mechanism's own form (the day count mod 7) lies *outside* A-S2, because it needs floor
    division. So equivalence is all that can be claimed.

## Part B: shared blind spots

**Engines:** one integer argument each. All are real standard-library code.
- **Dev:**
  - B1 `bytes([n])`, n ∈ [0, 256] (fails only at 256).
  - B2 `date(y, 1, 1)`, y ∈ [0, 10000] (fails at 0 and 10000).
- **Eval:**
  - B3 `chr(n)`, n ∈ [0, 1114112] (fails at 1114112).
  - B4 `date.fromordinal(n)`, n ∈ [0, 3652060] (fails at 0 and 3652060).
  - B5 `struct.pack('>H', n)`, n ∈ [0, 65536] (fails at 65536).
  - B6 `chr(n).encode('utf-8')`, n ∈ [0, 1114111] (fails on [55296, 57343]: surrogates, an *interior* region of
    mass 0.18 %).

**Protocol:**
- 10 uniform initial queries, then a budget of 40 more.
- Model: a 1-field tree (the axd vector learner).
- Discovery = at least one query lands in a failing region.

**Arms:**
- `qbc`: pure EIG.
- `eps`: EIG plus 25 % uniform.
- `coverage`: the max-min-distance point.
- `edges`: query the domain ends ±1 first, then EIG. This is the generic heuristic, with no data.
- `landmark`: 25 % of the queries are drawn from landmark types (domain edge, power-of-two neighbourhood,
  decimal-round neighbourhood, multiples of 2^k with k ≥ 8) in proportion to their surprise rates *learned on the
  dev engines*; the rest is EIG.
- `landmark-shuffled`: the same, with the learned rates permuted.

**Metric:** discovery rate over 20 seeds per engine, and the queries needed to discover.

**Predictions:**
- **PB1.** `qbc` discovers ≤ 10 % of the edge blind spots (B3, B4, B5). `edges` and `landmark` discover ≥ 95 %.
- **PB2.** On B6 (interior), *no* arm exceeds 20 %, which is the fundamental limit predicted by T3 for tiny-mass
  interior regions. If `landmark` exceeds 50 % on B6, that is a positive surprise for process knowledge.
- **PB3.** `landmark` ≥ `edges` on every engine, and `landmark-shuffled` < `landmark` on at least one engine.

## Part C: research economics

Arms on V3 (FIFO, data-rich) and V4 (ip_address):
- `random-only`;
- `active-only` (axd);
- `econ`: per round, a bandit chooses random or active. The reward is the number of mispredicted labels in the
  batch divided by the batch's total cost, cost = queries·c_q + ops·c_op. The ops are counted by the system
  itself.

**Two regimes:**
- cheap engine: c_q = 10^4 ops-equivalent;
- expensive engine: c_q = 10^8.

**Budgets in total cost:**
- V3: cheap 4·10^8; expensive 1.6·10^10.
- V4: cheap 3·10^7; expensive 3.2·10^10.

5 seeds each.

**Metric:** final accuracy at budget exhaustion (V3: independent sequences; V4: the boundary set).

**Prediction PC1:** in every (engine, regime) cell, `econ` is within 0.01 of the better of the two fixed arms, and
strictly better than the worse one where they differ by ≥ 0.02.

## Part D: why the cumulative memory failed, and what to keep

**D1 diagnosis**, from `results/e6_eval.jsonl` (no new runs):
- For each input type, the per-engine operator success rates.
- Spearman correlation of operator rankings across engines (transfer signal) and across seeds within one engine
  (reliability).

**Prediction PD1:** within-engine reliability ≥ 0.5, and cross-engine correlation ≤ 0.2. That would mean operator
value is engine-specific, so it is the wrong thing to retain.

**D2: replacement memory**, tested by Parts A and B.
1. Certified concepts, with applicability tests: PA5.
2. Surprise-location statistics over landmark types: PB3.

Retention is judged by *verified applicability before use*, not by how often an item was used.

## Seeds and execution

- Seeds: 1..20 for B; 1..5 for C.
- Part A is deterministic apart from the K1 sets (seeds 1..30) and the verification draws (seed 7).
- All runs use `nice` on local CPU. Search counts and wall time are reported per part.

## Amendment A1 (2026-11-30, after the development runs, before any evaluation run)

**Part A, compute:**
- k ∈ {2, 3, 5, 7}: 11 is dropped, which keeps 13.16 M partitions at about 15 s on 4 cores.
- **Declared leak:** 7 (the weekday modulus) stays in the set. The flag subsets keep |F| ≤ 3.
- The development timing run used a random-label set (seed 999), not the target.
- A-S1 ran during development. It found the slice autonomously from E6's 39 model errors: argument = field 0
  (year), slice = field 1 = 53, other fields fixed to the modal value (d = 7).

**Part C, redesigned after the development runs:**
- *Development finding:* with sequence queries of length 8, an LRU of capacity 7 is unidentifiable. Every arm got
  stuck at 0.8485 on the length-60 evaluation sequences. That is an input-design limit on identifiability, recorded
  as N12.
- The engines are now:
  - V4, with target boundary accuracy 0.97;
  - V3s: FIFO-5, alphabet 16, query length 20, with target 0.99 on the independent Zipf sequences of length 60.
- Metric: total cost to reach the target, censored at the budget, or at a query cap of 400 (vector) or 120
  (sequence).
- **PC1, restated:** for each (engine, regime), econ's mean cost-to-target is ≤ 1.25× that of the better fixed arm.
  Where the two fixed arms differ by ≥ 1.5×, econ is also strictly cheaper than the worse one.
