# Research log

## 2026-11-29: E1 (reason-labelled membership probing) and E2 (cross-family transfer)

**Host:** protocol-detector `e5c0f90`, `go/internal/engine.Datagram.Inspect`, default config.
- Harness: `experiments/e1_probe/zz_probe_test.go`, copied into a throwaway worktree.
- Input: the 321 identified datagram fixtures in `migration/fixtures/cases.json`, across 32 families.

**E1 method:**
- For each fixture, offsets 0 to 63, all 256 values, `Inspect(mutated, hint=family)`.
- Cost: 3,330,816 host calls, a few seconds of CPU.
- Each offset's accepted set is classified as free, const, mask (bitfield), range, or set.
- Results: `results/e1_summary.json`.

**E1 observations:**
- **Host structure becomes visible without reading code.** wireguard has 32 const offsets, 480 free and exactly one
  rejection reason (type plus reserved bytes only). ntp has 0 const offsets and only 4 distinct reasons, the
  quantitative form of the product's "weak header" decision (`README.md:968`). tuya-lan is all-const (magic
  framing).
- ikev2 (37 reasons) and snmp (40) have the richest checks.
- The reason labels give a per-offset map of which check guards which byte.

**E2 method:** leave-one-family-out over the 23 families with at least 4 fixtures.
- The learner sees k positives of the held-out family and **no oracle access to it**.
- Knowledge = P(offset constrained | the k samples agree or differ, position bucket), learned from the probes of the
  other 22 families.
- Rule: at constrained offsets, keep the bits common to all samples.
- Each configuration has 20 draws.
- Negatives: every fixture from other families, plus 2,000 random datagrams.

**E2 results** (`results/e2_transfer.json`), at k = 3:

| arm | recall | FPR on other families | FPR on random |
|---|---|---|---|
| none (seen values) | 0.191 | 0.0017 | 0 |
| prefix signature (deterministic baseline) | 0.282 | 0.0071 | 0.0004 |
| generic heuristic, no data (agree ⇒ constrained) | 0.558 | 0.0593 | 0.0401 |
| **knowledge, from 22 other families** | **0.397** | **0.0032** | **0** |
| wrong knowledge (inverted prior) | 0.323 | 0.0260 | 0.0116 |
| oracle-upper (the family's own probes) | 0.377 | 0.0048 | 0.0035 |

**Reading:**
- Against the deterministic baseline, knowledge gives 1.4× the recall at 0.45× the cross-family FPR.
- Against the generic heuristic, it gives about 19× lower FPR at 0.7× the recall. These are different operating
  points, so a matched-FPR comparison (ROC) is still owed.
- Wrong knowledge shows negative transfer: at k = 1 the FPR is 0.51.
- **What was actually learned:** a single structural fact. The first 4 bytes are constrained even when the samples
  differ there (P = 0.73), so the learner keeps their common bits. Offsets 4 to 15 are constrained only when the
  samples agree. That fact is real and transferable, but it is about 1 bit of knowledge, and the *type space*
  (positional bitfields) was mine. **This is statistical prior learning inside a researcher-defined space, not
  genuine knowledge acquisition.**

**E2 negative (important):** the oracle upper bound reaches recall of only 0.38. A per-offset independent grammar
can't represent conditioning: kerberos AS-REQ and AS-REP, or the IKE exchange types, constrain different bytes.
This is the same wall the Self-Evolving relation learner reports ("conditioning is not learned"). Two independent
methods hit it, so I rank it as the central open problem. That leads to Q2 and E3.

**Next:** E3, pairwise dependency probing (running in the background, output in `results/e3_pairs.jsonl`; analyse it when it finishes). Then the ROC for E2, and motif extraction for Q4.

## 2026-11-29: E3 (pairwise dependency probing)

**Method:**
- Host `e5c0f90`, harness `experiments/e1_probe/zz_pairs_test.go`.
- For byte i < 12, take up to 3 alternative values that the host accepts at i, then re-measure the acceptance set
  of every byte j < 24.
- Each i→j edge is recorded when j's acceptance set changes.
- Run time: 16 s wall. Results: `results/e3_summary.json`.

**Found** (437 edges, 12 families), all real when checked by hand against the RFCs:
- **DNS, LLMNR, mDNS, NetBIOS-NS: byte 2 → byte 3.** The flags (QR/opcode) condition the rcode byte.
- **STUN: 0 ↔ 1.** The message class and method bits are interleaved across the two bytes.
- **RTP: byte 0 → 14 to 23.** The CSRC count changes where the header ends, a count/length conditioning.
- **RADIUS: code → byte 20.** Attributes start at byte 20.
- **RTCP: 0 → 1.**
- **CoAP: token-length region.**

**Not found:** zero edges for ikev2, kerberos, snmp, dtls and the others, which are exactly the families where E2
suffered most from conditioning.

**Mechanism (N4):** the discriminators that matter (IKE exchange type, Kerberos ASN.1 application tag) have **no
locally valid alternative value**. Switching message kind needs coordinated edits to many bytes, so a single change
is rejected and the dependency is never observed. Single-mutation probing sees only conditioning by *flags and
counts*, not by *message kind*.

**Next (E4):** discover message kinds *across* fixtures instead of by local mutation.
1. Cluster each family's fixtures by their E1 acceptance profiles (which offsets are constrained).
2. Find the bytes whose values separate the clusters: a minimal decision tree with an MDL score.
3. Learn per-cluster grammars.

**Falsifiable prediction:** E2 recall with the oracle at k = 3 rises from 0.38 to ≥ 0.6, with the cross-family FPR
staying ≤ 0.005. If it doesn't, kind conditioning is not the main cause of the recall ceiling, and N1's diagnosis is
wrong.

## 2026-11-30: E4 (is message-kind conditioning really what caps the E2 recall ceiling?)

**Pre-registered before running (03:0x IST).**

A design check before building the E4 kind clusterer: the E2 oracle arm already takes the *union* of the accepted
sets of the k sampled fixtures at each offset. A kind-conditioned grammar built from the same k samples (a
disjunction of per-kind grammars) accepts a *subset* of that union. So kind conditioning built from the samples alone
cannot raise recall above 0.38. It can only lower FPR. The E3 prediction ("oracle recall rises to ≥ 0.6") is
therefore incoherent as written. The real question is what the oracle's false negatives *are*.

**Hypothesis H4 (from N1):** most oracle false negatives at k = 3 are kind mismatches. The rejected positive's
constraint profile differs from every sampled fixture's.

**Rival hypotheses:**
- R1, length gate: the rule requires `len(x) >= min(len(samples))`, and the corpus pairs each "whole" fixture with
  a "half" fixture.
- R2, value variation: x is constrained at the failing offset too, but it holds a different legal value. That covers
  length fields, counters, and the kind byte itself when x's kind isn't in the sample.

**Falsifiable prediction for H4:** among the oracle false negatives at k = 3, at least 50% fail *only* at offsets
that are unconstrained in x's own probe profile (that is the conditional-constraint signature), and fewer than 25%
fail because of the length gate. If R1 or R2 dominates, N1's diagnosis is wrong and the direction changes.

**Arms for the follow-up learner:**
- none (seen values);
- prefix signature (deterministic baseline);
- generic heuristic (no data);
- oracle with the length gate removed;
- oracle with kind dispatch, using profile clusters of the family's whole corpus (an upper bound);
- wrong kinds (a random cluster assignment of the same sizes).

### E4 results (revision: host `e5c0f90` via the existing E1 probe data; 0 new host calls; about 8 s CPU in total)

**Commands:**
- `nice python3 experiments/e4_kinds/e4.py` → `results/e4_diagnosis.json`
- `nice python3 experiments/e4_kinds/e4b.py` → `results/e4b_value_failures.json`
- `nice python3 experiments/e4_kinds/e4c.py` → `results/e4c_relational.json`

All three use seed 20261130, k = 3 and 20 draws per family over 23 families. The reproduced E2 oracle recall is
0.394, against 0.377 in E2 with a different seed.

**A. Diagnosis of the 2,253 oracle false negatives.**
- VALUE (x is itself constrained at the failing offset and holds another legal value): 56.7%. Counting the cases
  that also hit the length gate: 78.3%.
- MIXED: 16.1%.
- LEN-only: 4.4%. Any length-gate involvement: 30%.
- **COND (the kind-conditioning signature): 1.2%.**

**H4 is falsified.** The prediction was COND ≥ 50%; the result is 1.2%. R1 (length) is a minor contributor; R2
(value variation) dominates.

**Kind dispatch does not help.**
- Profile clusters of the whole corpus, k samples per kind: recall 0.432, FPR 0.011.
- Random clusters of the same sizes: recall 0.475, FPR 0.012.
- Removing the gate alone gives recall 0.421, FPR 0.010. Kinds add nothing beyond extra samples.

**B. What the VALUE failures are** (12,190 failing offset instances):
- 69.6% are offsets where every sample accepts **exactly one** value: consistency bytes such as lengths, nested BER
  lengths, counts and echoes.
- 3.1% are total-length correlated (the FieldHunter-style test on the corpus).
- 27.3% are other. Mostly tplink-smarthome@14 to 25 (an XOR-chained body) and coap@0.
- Half of the failing positives fail **only** at consistency bytes.
- Top cells: kerberos@0/1/2/3/15/17 (BER tag and length chain) and ikev2@19/27/31/35/60 (payload lengths).

**C. Counterfactual arms** (no length gate; FPR on other families / on random input):

| arm | recall | FPR fam | FPR rnd |
|---|---|---|---|
| seen values (no knowledge) | 0.211 | 0.0016 | 0 |
| oracle union | 0.430 | 0.0102 | 0.0121 |
| skip all singleton bytes (upper bound of "relations solved") | 0.668 | 0.183 | 0.171 |
| relational: total-length relation fitted on the k samples, other singletons dropped | 0.572 | 0.033 | 0.036 |
| wrong relational (c + 1) | 0.412 | 0.033 | 0.036 |
| **relational-keep** (relation only, other singletons kept) | **0.455** | **0.0102** | **0.0121** |
| wrong relational-keep | 0.316 | 0.0102 | 0.0121 |

**Reading:**
- The recall ceiling is set by **relational consistency bytes**, not by message kind. Freeing them lifts recall to
  0.67, but per-offset sets can't express them without FPR exploding (0.18).
- Simple total-length relations recover only +0.025 at equal FPR, and wrong relations cost 0.11 (a real, but small,
  effect).
- The bulk are *nested* lengths (BER, IKE payload chain). They are relative to a sub-element, not to the datagram.
- The deterministic prefix baseline from E2 (0.28 / 0.007) and the generic heuristic (0.56 / 0.059) are not
  re-run. The no-gate arms are not directly comparable to their gated numbers.

**Next (E5): active relation discovery for singleton bytes (Q2 revised).**
- For each singleton offset o, apply coordinated two-point edits: x[o] += d together with inserting or deleting d
  bytes at position j.
- If the host accepts, o is a length covering a region that contains j. That yields the TLV/nesting tree from
  behaviour alone.
- Also learn the "length-of(region)" motif from 22 families and transfer it to the held-out family.

**Prediction:** nested-length relations recover ≥ +0.10 recall over relational-keep, at FPR fam ≤ 0.012.

## 2026-11-30: E6 (domain-agnostic active experiment design, AXD), pre-registration frozen

- Pre-registration: `experiments/e6_axd/PREREG.md` (with amendment A1), **sha256
  d8e8d8713b2761e9024ba0829fdbf60f4fe37007f296fe47bd7cd1d99a54c796**. It was frozen before any run on the
  evaluation engines V1 to V4.
- Development runs (D1 and D2, seed 1) are in `experiments/e6_axd/dev/`.
- Runner: `nice python3 experiments/e6_axd/eval_e6.py` → `results/e6_eval.jsonl`.

### E6 results (frozen evaluation; 160 runs; 15 m 42 s wall on 4 cores; `results/e6_eval.jsonl`, summary in `results/e6_summary.json`)

Boundary-set accuracy at the final budget: mean over 5 seeds, worst seed in brackets.

| engine | random | fixed | qbc (all levels) | qbc-L0 | axd-fresh | axd-exp | axd-shuffled |
|---|---|---|---|---|---|---|---|
| V1 ISO calendar | 0.969 | 0.854 | 0.933 | 0.950 | **0.984** (0.979) | 0.969 (0.903) | 0.985 |
| V2 LRU-13 | 1.0 @4q | 0.895 | 1.0 @4q | 1.0 @4q | 1.0 @4q | 1.0 @4q | 1.0 @4q |
| V3 FIFO-5 | 1.0 @4q | 0.876 | 1.0 @4q | **0.892, plateau** | 1.0 @4q | 1.0 @4q | 1.0 @4q |
| V4 ip_address | 0.843 | 0.596 | 0.924 | 0.891 | **0.972** (Q99 reached 5/5, mean 253) | 0.972 (Q99 293) | 0.944 (Q99 267) |

**Predictions:**
- **P1 is falsified as stated.** No arm reaches 0.99 on V1 within 320 queries, and D1 has only the experience
  arms. What the data does show:
  - Plain QBC is *worse than random* on V1 (0.933 against 0.969). That is the sampling bias predicted by T3.
  - AXD, which adds operator credit, is better than both on V1 and V4.
- **P2 holds.**
  - AXD admitted the output-conditioned history family (level 1) in 5/5 FIFO runs and 0/15 LRU runs (V2; also
    D2 0/10).
  - qbc-L0 on FIFO plateaus at 0.892, and the insufficiency signal fired in 5/5 (DL 3,876 bits; 497 residual
    errors).
- **P3 is falsified.** Process experience (operator weights plus level order) did not lower cost:
  - V1: exp 0.969 against fresh 0.984.
  - V4: Q99 293 for exp against 253 for fresh.
  - Shuffled experience is about the same as fresh.
  - On the sequence engines everything ties at 4 queries.
  - So there is mild negative transfer and no positive transfer.
- **P4 holds.**
  - Every arm plateaus below 0.99 on V1.
  - Error analysis (axd-fresh, seed 1): 38 of 39 boundary errors are week-53 cases.
  - The model *memorises specific years* (f0==156, f0==1756, …), which is the compression-failure signature.
  - The signal fired in 4/5 axd-fresh runs. It is **not specific**: it also fired in 3/5 qbc runs, whose trees are
    larger.

**Other findings:**
- **F5. MDL admission is not semantic discovery.**
  - On V4 (ip_address, where no mod rule exists) level 1 was admitted in 2/5 fresh, 3/5 exp and 4/5 shuffled runs.
  - The admitted atoms are compression tricks. For example, `d % 8 == 0` within 0..8 is `d ∈ {0, 8}`: valid, but
    not a property of the engine.
  - So "the right representation" is not identifiable from compression alone for vector engines.
- **F6. Total cost reverses the ranking on data-rich engines.**
  - On the sequence engines each query yields 40 labels. Random reaches 1.0 at 4 queries with 53 M ops; AXD needs
    291 M ops for the same result.
  - Active design pays only when an experiment is expensive relative to model computation. A real system needs a
    cost model of its own thinking.
- **F7. Implementation versus semantics, again.**
  - D1 models follow the calendar on years 0 and 10000 (agreement 0.98 to 1.0), not the implementation, which
    rejects those years.
  - The learner acquired the *intended semantics* and missed the *implementation limits*. That is T3's agreement
    blindness.

**Reading.** In a supplied composition grammar, an autonomous mechanism can:
- choose its experiments;
- decide by MDL when a supplied representational level is needed;
- detect, by compression failure, that *no* supplied level is enough (V1 week 53).

It did **not**:
- invent the missing concept (weekday arithmetic);
- transfer process experience usefully;
- distinguish semantic structure from compression tricks;
- spend compute wisely on cheap engines.

The open problems, in order of priority:
1. **Concept invention from compression failures** (E7).
2. **What process knowledge actually transfers** (E8: surprise-location priors instead of operator weights).
3. **A cost-aware stopping and selection rule.**

**Missing arm:** the "conventional coding agent" arm was not run, under the zero-spend authorisation.

**Next (E7): concept invention from residuals.**
- When the insufficiency signal fires, take the memorised exception set (here, the years with 53 ISO weeks) as a
  new learning target.
- Search an *enlarged but generic* expression space for a compact generator of that set: affine combinations of
  residues, mod k, over the field values.
- Test whether the discovered concept, added as an atom, removes the residual on held-out years.
- Pre-register:
  - Control 1: the same search on a random year set of equal size, which must fail.
  - Control 2: a search budget equal to the enumerative baseline's.
  - Prediction: a rule equivalent to the Gauss weekday rule is found for 53-week years, and the random set yields
    no compact rule.

## 2026-11-30: E7 (concept construction, blind spots, economics, memory), pre-registration frozen

- `experiments/e7_concepts/PREREG.md`, with amendment A1, sha256 eb23366232fbd30775aa76f9c142ab89456ea2e8d27b04bf1636f5dc3ded69fd.
- Frozen before any evaluation run.

### E7 results (evaluation; prereg sha256 eb233662…; total wall about 5 min on 4 cores; `results/e7a.json`, `e7b_eval.json`, `e7c_eval.json`, `e7d.json`)

#### Part A: concept construction from residuals

**A-S1 extracted the slice by itself** from E6's 39 errors: argument = year, slice w = 53, d fixed at 7.

**Construction** over 1,000 training years (1,000 engine queries; 13.16 M C2 partitions searched in 15 s):
- **C2 accepted:** L(y) = (3·(y mod 4) + (y mod 100) + 5·(y mod 400)) mod 7, with flags [4 | y] and [100 | y].
  - 18 cells, 41.6 bits, against 673.5 bits for the labels alone. The search size is charged at log2(13.16 M)
    = 23.6 bits.
- **C1 accepted as well:** P = 400, 409 bits. MDL chose C2. → **PA1 and PA2 hold.**
- **Generalisation:**
  - G-near (1001..3000) and G-far (7000..9999, never queried): 1.000.
  - 60 post-construction verification queries: 0 errors.
  - G-transfer (`date(y,12,28).isocalendar().week == 53`, a different engine): 1.000 on all 9,999 years.

**Applicability certificate:** it accepted G-transfer, and rejected `isleap` and "1 January is a Thursday".
→ **PA5 holds.**

**PA4 holds only partly.** With the concept as an atom, V1 boundary accuracy was 0.9996 in 3/5 seeds (Q99 at 104,
208 and 240 queries), but 0.916 and 0.987 in the other two. Without the concept, every seed was below 0.99.
- The two failing seeds lack the atom `f1 ≤ 0`: the learner's other boundaries are not found within the budget.
- So the constructed concept removes the *conceptual* gap, not the *sampling* gap.

**PA6, mechanism versus explanation.**
- CPython computes `ordinal(y,1,1) mod 7` plus `is_leap` (`_pydatetime._isoweek_to_gregorian`).
- C2 found a different but behaviourally equivalent residue form, verified on the whole domain 1..9999 through the
  transfer test.
- So behavioural equivalence on the domain is established, and the mechanism is not.

**Controls:**
- K1 random labels: 0/30 accepted. ✓
- K2b (regime change) and K2c (LCG): not accepted. ✓
- **K2a (digit sum ≡ 0 mod 7) was ACCEPTED**: C2 with 7 cells, 30.6 bits:
  (y mod 7 + 6·(y mod 10) + 2·(y mod 100)) mod 7 = 0.
  - This is an **exact identity for 3-digit numbers**: it reduces to 2·digitsum (mod 7).
  - It fails for 4-digit years: accuracy 0.715 on G-near, 0.810 on G-far.
  - → **PA3 is falsified**, and the failure is instructive. The explanation was correct on the whole training
    domain, compact, and survived the full-search MDL charge. Only verification *outside the training range* exposes
    it.

#### Part B: shared blind spots (discovery rate over 20 seeds; budget 10 + 40 queries)

| engine | qbc | eps 25 % | coverage | edges (hand heuristic) | landmark (learned) | landmark-shuffled |
|---|---|---|---|---|---|---|
| B3 chr | 0 | 0 | 0 | **1.00** | 0.65 | 0.05 |
| B4 fromordinal | 0 | 0 | 0 | **1.00** | 0.95 | 0.15 |
| B5 struct H | 0 | 0 | 0 | **1.00** | 0.85 | 0.35 |
| B6 utf-8 surrogates (interior, 0.18 %) | 0.05 | 0.10 | 0 | 0.10 | 0.10 | 0.10 |

- **PB1:** qbc finds 0 % of the edge blind spots ✓. edges 100 % ✓. landmark 65 to 95 %: the ≥ 95 % prediction
  fails (only 1 of 3 engines).
- **PB2 holds:** no arm exceeds 10 % on the interior blind spot. Uncertainty sampling, random exploration and every
  landmark type are equally helpless, which is T3's bound.
- **PB3:** learned landmark beats shuffled on all 3 edge engines ✓, which is **positive transfer of process
  knowledge**. But it is *worse* than the hand edge heuristic on all 3 ✗. The learned rates are edge 0.35 and
  mult256 0.25, so it spends part of its budget on landmarks that are rarely useful.

#### Part C: research economics (mean cost-to-target; censored runs counted at the budget)

| cell | random-only | active-only | econ (fraction active) |
|---|---|---|---|
| V4, cheap c_q | censored 5/5 (3e8) | **1.27e7** | 1.28e8, reached 3/5 (0.27) |
| V4, expensive | censored (3.2e10) | **2.70e10** | 3.02e10, reached 3/5 (0.51) |
| V3s, cheap | **7.2e4** | 6.5e5 | 2.0e5 (0.17) |
| V3s, expensive | **4.8e8** | 9.6e8 | 6.4e8 (0.17) |

**PC1 is falsified.** econ is within 1.25× of the better arm in only 1 of 4 cells.
- It does correctly lean to random on V3s, where random is cheaper.
- But it **leans to random on V4 too** (73 % random in the cheap regime), where active is 10× cheaper.
- **Mechanism:** its reward, *surprises per unit of cost*, is misaligned. Random queries in an unlearnt region
  produce many "surprises" that don't move accuracy on the target. Surprise is not information about what matters.

#### Part D: why the old memory failed (E6 data)

**PD1 is falsified, in an informative way.** Operator rankings are **not reliable even within one engine**:
- Spearman across seeds: V1 −0.05, V4 0.42, V2 0.10, V3 0.10.
- The success-rate spread is tiny: 0.07 to 0.10 for vectors, 0.004 for sequences.
- Across the vector engines the correlation is −0.5: what helps on V1 (walk) hurts on V4.

So the old memory stored mostly noise, and the little signal it had was engine-specific. **Do not retain a
quantity whose within-task reliability has not been measured.**

**Replacements tested:**
- (1) Certified concepts with applicability tests transferred correctly and were rejected correctly (PA5).
- (2) Landmark surprise statistics transferred beyond shuffled (PB3), but did not beat a one-line hand heuristic.

#### Reading

The system progressed from *recognising* missing knowledge (E6) to *constructing* it.
- Starting only from its own errors, it isolated the slice, actively queried it, and built an executable concept.
- The concept generalises to 9× unseen distant years and to a different engine.
- It carries a certificate that accepts and rejects new engines correctly.

That is real, inside a supplied constructor family (A-S2, with the declared leaks: moduli 4, 100, 400 and the prime
7).

The digit-sum control shows the central danger: a compact, exactly-correct-in-range explanation that is not the
mechanism, and is not valid outside the range. Compression plus the search charge cannot detect it. **Range
extrapolation in the certificate is necessary.**

Process knowledge transferred only weakly. The economics controller failed because its value signal was wrong.

**Next (E8):**
1. A value-of-information economics controller whose reward is the reduction in *held-out predictive
   disagreement* (not surprise), with a calibration check.
2. Constructors outside residue arithmetic: does the same pipeline construct state concepts (counters, windows) for
   sequence engines, and a nested-length concept for the Protocol Detector's BER/IKE singleton bytes (E5)?
3. Certificates with range-shift tests as a mandatory gate. Measure how often in-range-exact concepts appear under
   random structured targets (the false-concept rate as a function of the training range).

## 2026-12-03: E8 (= the deferred E5): active discovery of nested lengths, and does it lift the recall ceiling?

- Pre-registration `experiments/e8_nested/PREREG.md`, frozen before any run (commit ca6e303), plus amendment A1
  written after the frozen Phase-1 run and before any Phase-2 or A1 run. sha256 in `PREREG.sha256`.
- Previous two scheduled runs (01/12, 02/12) died on HTTP 429 before doing anything; nothing was lost.
- Prior art: DYNPRE (NDSS 2024, active message rewriting against live servers) is the closest; taint-based
  Tupni/AutoFormat/Polyglot are white-box. No minimal-repair-set nesting recovery or matched-control transfer seen.

**Host and cost:** protocol-detector `e5c0f90`, throwaway worktree (removed). Harnesses `zz_nested_test.go` (frozen
method), `zz_guided_test.go` (A1), `zz_dev_test.go` (one dev look). Frozen Phase 1: 11.18 M host calls, 5.7 s.
A1 guided + blind: 4.42 M calls, 2.6 s. Phase 2 and diagnostics: under 10 s each, offline. Total < 1 min CPU.

Commands:
- `E8_OUT=results/e8_nested.jsonl go test ./internal/engine -run TestE8Nested` (copied as `e8_nested_frozen.jsonl`)
- `E8G_OUT=results/e8_guided.jsonl go test ./internal/engine -run TestE8Guided`
- `python3 experiments/e8_nested/summarize.py`, `summarize_guided.py`, `e8_eval.py <jsonl> edits|guided`, `diag.py`

### Phase 1: can coordinated insert/delete + length repair find length bytes? (`e8_phase1_summary.json`, `e8_guided_summary.json`)

Ground truth: BER length bytes of 29 kerberos + 10 snmp fixtures (offline decoder), offsets < 64.

| method | kerberos P / R | snmp P / R | pooled P / R |
|---|---|---|---|
| frozen: exhaustive subsets ≤ 4 of nearest 12 singletons | 0.33 / 0.03 | 1.00 / 0.47 | 0.75 / 0.15 |
| **A1: reason-guided beam (novel reason label = progress)** | **0.88 / 0.58** | **0.89 / 0.42** | **0.88 / 0.54** |
| A1-blind: same beam sizes, children kept at random | 0.44 / 0.04 | 1.00 / 0.25 | 0.71 / 0.10 |

- Kerberos repairs found: guided 1,282 edits vs blind 24 (546 k vs 265 k calls; blind got about half the calls
  because its beam follows guided's kept-counts, a caveat, but the gap is ~50×).
- **P1: precision holds (0.88 ≥ 0.8), recall fails narrowly (0.54 < 0.6).** The frozen method fails P1 outright:
  deep BER chains need more than 4 simultaneous repairs and the outer lengths fall outside a nearest-12 window.
- **First controlled evidence for README candidate (a):** the reason label used as a multi-class oracle turns an
  exponential repair search into a guided one. Example: kerberos "Trailing bytes after Kerberos message" →
  "wrapper must contain one SEQUENCE" after fixing the outer length.

### Phase 2: E4c protocol, k = 3, 20 draws, 23 families (`e8_eval_guided.json`; frozen-input run `e8_eval_edits.json`)

| arm | recall | FPR fam | FPR rnd |
|---|---|---|---|
| A0 seen-values | 0.190 | 0.0013 | 0 |
| A1 oracle-union | 0.404 | 0.0093 | — |
| **A2 relational-keep (E4c, passive total length)** | **0.435** | 0.0093 | — |
| A3 active-own (guided Phase 1 on the k samples) | 0.413 | 0.0093 | — |
| A4 transfer (P(length \| passive features) from 22 families) | 0.413 | 0.0093 | — |
| A5 generic (every in-range singleton is a length) | 0.384 | 0.0092 | — |
| A6 wrong transfer (inverted) | 0.387 | 0.0092 | — |
| A7 active-own, constants c+1 | 0.355 | 0.0092 | — |
| A8 active-own, shuffled length labels | 0.406 | 0.0093 | — |

(The frozen-input run is the same picture: A2 0.462, A3 0.433, A4 0.436, A7 0.380, A8 0.427.)

- **P2 falsified:** A3 is *below* the passive E4c arm (−0.02), not +0.10 above it.
- **P3 falsified** (A4 not above A2). A6 < A4 holds. **P4 half:** c+1 costs 0.058 ✓, shuffled labels only 0.007 ✗,
  so the active labels carry almost no recall value at this representation.
- Why: A3 found only 160 length offsets over 460 draws. A length must be a length *at the same offset* in all 3
  samples, and nested structures shift between fixtures.

### Diagnostic (exploratory, not pre-registered; `e8_diag.json`)

For every oracle-union false negative, are the failing offsets length bytes that guided Phase 1 found in x itself?
- All failing offsets are x's own lengths: 241 / 2,179 (188 of them kerberos). Some: 530. **None: 1,408 (65 %).**
- Non-learnable upper bound (relax exactly x's own discovered lengths): recall 0.414 → **0.479 (+0.065)**, below
  the +0.10 target even with perfect per-x knowledge (Phase-1 recall caveat: 0.54 on BER).
- The "none" mass is tplink-smarthome (369, XOR-chained body), ikev2 (240, profile allow-list values), mdns (160),
  coap (146), tftp, netbios-ns, stun: shifted variable-length names and enumerated values, not lengths.

### Reading

1. Active discovery of length bytes works and is the first real win for the reason-label oracle (guided ≫ blind).
2. But E4's diagnosis ("the cap is mostly nested lengths") was **over-stated**: singleton bytes are mostly *not*
   lengths outside kerberos. The cap is the **positional representation**: per-offset grammars over structures
   whose fields move (variable-length names, nested elements, payload chains).
3. Knowing lengths only pays if it is used to **re-anchor offsets** (parse x by its lengths, then compare fields at
   structure-relative positions), not as extra positional relations.

**Next (E9):** structure-relative grammars. Use the guided repair output to segment each fixture into
length-delimited elements; align fixtures by element path instead of byte offset; learn per-element constraints;
evaluate under the same E4c protocol and controls. Pre-registered prediction to set then: recall ≥ 0.50 at FPR fam
≤ 0.012 on the families where Phase 1 finds lengths (kerberos, snmp, dns-like, radius), no change elsewhere.

## 2026-12-04: E9: structure-relative grammars (re-anchor offsets by discovered lengths)

- Pre-registration `experiments/e9_struct/PREREG.md`, frozen before any evaluation run (commit 3e13c3c). The
  L-subset (bacnet, dns, kerberos, lifx-lan, llmnr, mdns, snmp) was fixed from Phase-1 data only
  (`famstats.py`, `results/e9_famstats.json`).
- Prior art: passive TLV/hierarchical format inference (FieldHunter, He et al. 2014, MDIplier, Netzob/NEMESYS);
  DYNPRE is the closest active one. None uses oracle-found lengths to parse unseen messages for a union grammar
  with matched wrong-knowledge controls and host-verified near-miss negatives.

**Host and cost:** no new host calls (E1 probes + E8 guided Phase 1, protocol-detector `e5c0f90`). No worktree
needed. Primary run 61 s CPU, 0.9 GB RSS; exploratory run (S-truth, gate, pairwise diag) about 70 s.

Commands:
- `nice python3 experiments/e9_struct/e9_eval.py` → `results/e9_eval.json`, `e9_eval.log`
- exploratory: `E9_GATE=1 E9_EXTRA=S-truth nice python3 experiments/e9_struct/e9_eval.py` → `e9_eval_extra.json`
  (primary file verified unchanged by `cmp`)

Method: each sample's lengths define a tree of length-delimited elements; a held-out x is parsed by walking a
sample's tree with x's *own* length values (no host access for x), and bytes are compared at structure-relative
positions. New metric: **near-miss FPR** = acceptance of host-verified single-byte rejects of the held-out x.
Sanity: S-empty equals B1 bit for bit (0 mismatches).

### Results (k = 3, 20 draws, 23 families)

| arm | L recall | L FPR fam | L near-miss | all recall | all FPR fam | non-L recall |
|---|---|---|---|---|---|---|
| B0 seen-values | 0.145 | 0.0025 | 0.009 | 0.203 | 0.0014 | 0.235 |
| B1 positional union | 0.312 | 0.0042 | 0.094 | 0.422 | 0.0101 | 0.483 |
| B2 E4c relational-keep | 0.330 | 0.0042 | 0.101 | **0.448** | 0.0101 | 0.513 |
| **S-active** | **0.350** | 0.0111 | 0.110 | 0.431 | 0.0127 | 0.476 |
| S-shuffled (wrong) | 0.263 | 0.0168 | 0.083 | 0.409 | 0.0152 | 0.489 |
| S-c+1 (wrong) | 0.249 | 0.0038 | 0.069 | 0.400 | 0.0102 | 0.483 |
| S-generic (heuristic) | 0.141 | 0.0071 | 0.025 | 0.245 | 0.0205 | 0.302 |
| S-transfer | 0.312 | 0.0042 | 0.094 | 0.419 | 0.0101 | 0.478 |
| *S-truth (expl., BER ground truth)* | 0.350 | 0.0111 | 0.092 | 0.431 | 0.0127 | — |
| *S-gated (expl.)* | 0.349 | 0.0132 | 0.108 | 0.440 | 0.0133 | 0.490 |

FPR on random datagrams ≤ 0.00064 on L for every arm.

- **P1 falsified:** S-active gains +0.038 over B1 on the L-subset (target +0.08), within the FPR bounds.
- **P2 holds:** near-miss FPR +0.016 (≤ 0.02). **P3 holds:** both wrong-knowledge arms *lose* recall (−0.05,
  −0.06). **P4 holds:** the generic heuristic halves recall. **P5 holds:** non-L −0.007.
- **P6 falsified:** transfer finds 10 lengths in total; with k = 1 passive features the table cannot separate
  lengths (zero gain).

Per family (B1 → S-active): kerberos 0.11 → 0.25, snmp 0.19 → 0.31, bacnet 0.58 → 0.78, radius 0.24 → 0.37,
lifx-lan 0.72 → 0.80; but **mdns 0.27 → 0.00**, dns 0.62 → 0.55, dtls 0.65 → 0.40, netbios-ns 0.59 → 0.43.

### Falsification and diagnostics (exploratory, not pre-registered)

1. **Perfect lengths do not help more.** S-truth (BER ground truth on kerberos/snmp) gives kerberos 0.253 vs
   S-active 0.247. Phase-1 recall (0.54) is no longer the limiter.
2. **Pairwise maps:** on kerberos, structure lifts single-sample pair acceptance 0.046 → 0.19, but 31 to 35 % of
   pairs have *incompatible trees* (different message types/optional elements), even with ground truth. On mdns 68 %
   of pairs fail to map: the Phase-1 "lengths" there are name labels and compression pointers, which the span model
   does not express.
3. A self-consistency gate (use structure only if all k samples map onto each other) protects mdns/dns but closes on
   most kerberos draws (0.25 → 0.13); net L recall unchanged (0.349).
4. Near-miss FPR is a new and uncomfortable baseline fact: the positional union accepts **12.8 %** of host-verified
   single-byte rejects overall (B0 2.4 %). Family-negative FPR (1 %) hides this looseness.

### Reading

Structure-relative alignment is the right representation for real TLV families (kerberos recall doubles; wrong
lengths actively hurt, so the gain is knowledge, not loosening). But it does not lift the overall cap: (i) DNS-like
families need label/pointer semantics, not spans; (ii) even with perfect structure, k = 3 samples cover too few
message shapes: the residual cap is **sample coverage of message variants plus value constraints**, not length
discovery or alignment. Four experiments (E2, E4, E8, E9) have now moved the k = 3 recall cap by at most +0.04 each.
Further representation work on this metric has low expected value.

**Next (E10, direction change → Q3):** use the reason-labelled oracle to find *precedence collisions* and
*unreachable validators* without code reading: cross-family probing of each family's accepted near-miss space against
the other validators' hints, controls = random mutants, shuffled reasons, and a code-derived ground truth list read
only after the run.

## 2026-12-05: E10: black-box precedence collisions and shadowed validators (Q3)

- Pre-registration `experiments/e10_precedence/PREREG.md`, frozen before any run (commit 7640280). Amendment A1
  (identity bug: dtls/openvpn/quic/wireguard report `encryption`, not `application_protocol`) frozen after the v0
  run and before v1; v0 kept as `results/e10_prec_v0_invalid.*`, not interpreted.
- Prior art: dMAP (Xue et al. 2026, differential fuzzing of DPI ambiguities across devices); "The Price of Auditing
  a Firewall" (2026), Lemma 1: shadowed rules are invisible to any action-only black-box observer. This host has an
  extra side channel (the per-validator hint) plus reason labels, which is what E10 exploits.

**Host and cost:** protocol-detector `e5c0f90`, throwaway worktree (removed). `zz_prec_test.go` (primary),
`zz_falsify_test.go` (exploratory). Primary v1: 99.2 M counted host calls, 88 s wall, 110 s CPU, 137 MB RSS
(v0 the same). Exploratory < 1 s.

Commands:
- `E10_OUT=results/e10_prec.jsonl go test ./internal/engine -run TestE10Prec` → `e10_prec.jsonl`, `e10_prec.log`
- `python3 experiments/e10_precedence/summarize.py` → `results/e10_summary.json`
- `E10F=1 go test ./internal/engine -run TestE10Falsify` → `results/e10_falsify.log`

### Collision search (H_A ∧ H_B witnesses; 992 ordered pairs × 20 k calls per arm)

| arm | unordered pairs | witnesses |
|---|---|---|
| R0 fixtures cross-checked (deterministic) | 3 | 16 |
| R1 random mutants | **27** | 6,042 |
| R2 crossover (generic) | 17 | 1,460 |
| K0 blind beam | 22 | 18,913 |
| **K1 reason-guided beam** | 23 | 94,147 |
| Kw wrong reasons (other validator) | 19 | 66,616 |

Union 31 pairs. Only K1 found mdns/openvpn and ntp/rtp; nothing else is arm-specific.
- **P1 falsified:** K1 / best control = 0.85 (target ≥ 1.5). Reason guidance gives 5× more witnesses *within* a
  pair (depth) but not more pairs (breadth). Random multi-byte mutants are the best breadth explorer.
- P2 formally holds (Kw −3 vs K0) but is uninformative because K1's gain over K0 is one pair.
- **P4 failed as written:** no arm finds {ntp, quic}. Check: the known 48-byte QUIC v1 Handshake is identified as
  `ntp/4` under hint ntp but *rejected* under hint quic ("Outside QUIC long-header Initial/Version Negotiation
  profile"). The known case is a validator-vs-real-traffic collision, not a two-validator one, so the H∧H
  definition cannot see it.

### Shadowing (400 own-family mutants per family, dispatch without hint)

- Shadow rate ≥ 0.5: **llmnr (1.0 → dns), ntp, radius, rtcp (1.0 → unknown), rtp (1.0 → unknown/dns)**; all
  other families ≤ 0.05 except tftp 0.38, coap 0.05.
- **P3 holds** (llmnr and rtp go to dns, with which collision witnesses exist).
- **P5 holds, read after the run:** `candidates()` has no unhinted branch for ntp, radius, rtcp, rtp, and dns is
  validated with llmnr=false when unhinted. Black-box set = code set exactly (precision 5/5, recall 5/5). ntp and
  radius are documented hint-only (product README 839-845, 968).
- **But the deterministic baseline already gets it:** the fixtures alone dispatched without hint give the same five
  families (about 300 calls). Active sampling adds nothing for shadow detection.

### Exploratory falsification: what the unhinted *reason* says (`e10_falsify.log`)

Hint-accepted inputs that unhinted dispatch hands to a *different* validator, which then fails with its own reason
(false attribution, worse than "unknown"):
- radius → DNS **budget_exhausted** "DNS record count exceeds inspection limit": 8/11 fixtures, 69 % of mutants.
  The RADIUS/DNS overlap is documented (README 843); the budget_exhausted verdict on ordinary RADIUS is not.
- **tftp ERROR (opcode 5, ≥ 16 bytes) → malformed "NetFlow v5 datagram length disagrees with record count"**.
  Code-confirmed: the tftp gate accepts opcodes 1, 2, 6 only, and the netflow gate takes `00 05` with len ≥ 16. A
  synthetic 19-byte ERROR is identified as tftp with the hint and *malformed* without it (7-byte ERROR → unknown).
  The same gates are in `origin/claude/go-migration` f2e9916. Not found in the docs.
- llmnr → DNS malformed (AA bit); rtp → DNS malformed (label length, pointer); ntp → QUIC VN malformed (1/367
  mutants; the known review C2(a) defect, rediscovered without code).
All of these except ntp → QUIC are already visible on the fixtures.

### Reading

1. Q3 is answerable without code: the hint channel plus the reason label turns Lemma 1's invisible shadowing into a
   cheap black-box audit, and exactly recovers the dispatch gating. Reason labels additionally expose *false
   attributions* (another validator claims the input and reports malformed/budget), which an action-only observer
   would see as a plain miss.
2. The value lies in the oracle's interface, not in the search: fixtures plus one unhinted call each find 4/5
   false-attribution classes and all 5 shadowed families. Reason-guided search does not broaden collision discovery
   (P1 falsified), so the E8 win was specific to repairing within one validator.
3. A new, practical metric for every future cycle: per family, the fraction of hint-accepted inputs whose unhinted
   verdict is malformed/budget_exhausted under another family's reason.

**Next (E11):** Q4, the unit of cumulative knowledge. Compare per-byte types vs field motifs vs small composable
programs by MDL compression of held-out families' E1 acceptance profiles (leave-one-family-out), with shuffled-motif
and generic-prior controls. Q3 is closed for this host; reopen only for a host without a hint channel.

## 2026-12-06: E11: the unit of cumulative knowledge (Q4), MDL compression of unseen families

- Pre-registration `experiments/e11_units/PREREG.md`, frozen before any evaluation run (commit 51dc748, sha256 in
  `PREREG.sha256`). After freezing, the data-check script was renamed `inspect.py` → `e11_inspect.py` (it shadowed
  the stdlib module and crashed the first Pool run before any output); the lexicon-bit encoding for P5 was fixed in
  code after the prereg but before any result was seen.
- Prior art: TransRE (FSE 2026) and Zhao et al. 2025 transfer syntax knowledge from standard to proprietary protocols
  (passive traces, neural); BinaryInferno uses hand atomic detectors; DreamCoder judges libraries by compression. No
  unit comparison by held-out compression of oracle-derived acceptance profiles with wrong-knowledge controls seen.

**Host and cost:** no new host calls (E1 probes, protocol-detector `e5c0f90`); no worktree. Primary run about 1.5
min wall on 3 processes (smoke: 9.8 s per family), exploratory 1.2 s.

Commands:
- `nice python3 experiments/e11_units/e11_eval.py` → `results/e11_units.json`, `e11_units.log`
- `python3 experiments/e11_units/check.py` → `results/e11_summary.json`
- exploratory: `python3 experiments/e11_units/explore.py` → `results/e11_explore.json`

Method: each (fixture, offset) acceptance set becomes a token (F free, C const, M<mask>, R range, S set) plus
parameter bits shared by all arms. Leave-one-family-out over 32 families; each held-out fixture coded cold (no
history from its family). Metric: token bits per offset, macro over families.

### Results (cold start, token bits/offset; parameters add 9.38 bits/offset to every model arm)

| arm | bits/off |
|---|---|
| A0 no knowledge (adaptive) | 2.024 |
| A1 generic "same as previous" heuristic | 1.704 |
| U1 per-byte types (static P(token \| bucket)) | 2.032 |
| U2 field motifs (n-gram lexicon) | 1.488 |
| U3 programs (motifs + holes + RUN) | 1.437 |
| U3-run (U1 + RUN only, ablation) | **1.289** |
| W-shuf (U3 trained on order-shuffled data) | 1.447 |
| W-perm (U1 with permuted labels) | 15.63 |
| D lzma, total incl. params | 8.87 (best model total 10.81) |
| *A0 warm (own family's history)* | *1.430* |
| *expl.: U1 adaptive + run heuristic (κ = 4/16/64)* | ***1.226 / 1.231 / 1.274*** |

- **P1 falsified:** U2/U1 = 0.73 holds, but U3/U2 = 0.97 (target ≤ 0.95).
- **P2 falsified:** best unit / min(A0, A1) = 0.84 (target 0.75), and on total bits every model loses to lzma
  (10.81 vs 8.87 bits/offset).
- **P3 falsified:** W-shuf ≈ U3 (1.447 vs 1.437): an order-destroyed lexicon is as good, so the motif gain is
  homogeneity (runs of F/C), not order. W-perm > A0 holds (strong negative transfer).
- **P4 holds:** U3 < U1 on 27/32 families. **P5 falsified:** net MDL (lexicon once + held-out bits) U1 33.9 k <
  U3 36.5 k; U3-run 23.3 k is best.
- **Falsifier triggered:** U3-run captures 125 % of U3's gain over U1, and beats U3 on 26/32 families. Motifs and
  holes overfit; the transferable structure is "per-byte type marginals + runs".

### Exploratory (not pre-registered)
1. Static vs adaptive was a confound (U1 static loses to adaptive A0). U1 as an adaptive prior plus the *data-free*
   run heuristic gives 1.226, better than every lexicon arm. Learned knowledge that survives = P(type | position
   bucket); the multi-byte part is a generic heuristic, not learned.
2. Where the bits are: parameters are 87 % of the description. S sets (9 % of offsets) carry 140 k of 151 k
   parameter bits. lzma wins on totals because the value sets repeat within a fixture. The type token is the wrong
   target: the knowledge that would compress unseen families is about **value sets** (enumerations, ASCII classes,
   small-int ranges), the same mass that E8's diagnostic found under "enumerated profile values".
3. Cross-family cold knowledge (1.23) beats the held-out family's own warm history with no prior (A0 warm 1.43):
   on type tokens, transfer is worth more than all of a family's own fixtures.

### Reading
Q4 at this representation: the right stored unit for *structure* is the cheapest one (per-byte types by position,
plus a generic run prior). Motif lexicons and DreamCoder-style abstractions compress training data but do not
transfer better than runs, and shuffled-order training gives the same result. N9/N13 again: MDL admission of units
≠ transferable structure. The open part is the value-set vocabulary, which dominates description length.

**Next (E12):** Q4b, value-set vocabulary. Do value-set primitives learned from 31 families (ASCII classes, digit,
small-int ≤ N, even/odd, power-of-two, enumerations shared across families) compress the held-out S/R parameters
better than lzma, an explicit-subset code, a hand vocabulary with no data, and a label-shuffled vocabulary? Same
LOFO protocol, cold start, prediction set before running.

## 2026-12-07: E12: value-set vocabulary (Q4b), held-out compression of S value sets

- Pre-registration `experiments/e12_valuesets/PREREG.md`, frozen before any evaluation run (commit 0e1cd52, sha256 in
  `PREREG.sha256`). Only `e12_inspect.py` (counts) ran before freezing: 1161 S tokens, 273 distinct sets, only 5
  distinct sets occur in ≥ 2 families.
- Prior art: Krimp/Slim (MDL code tables of itemsets), BinaryInferno/FieldHunter (hand value-type detectors). No
  learned-vs-hand-vs-wrong value vocabulary transfer test on oracle-derived acceptance sets found.

**Host and cost:** no new host calls (E1 probes, protocol-detector `e5c0f90`); no worktree. 2.0 s wall, 19 MB.

Commands:
- `nice python3 experiments/e12_valuesets/e12_eval.py` → `results/e12_valuesets.json`, `e12_valuesets.log`
- `python3 experiments/e12_valuesets/check.py` → `results/e12_summary.json` (checks + exploratory)

Method: every S set coded by the cheapest of explicit (= E11) or base + exceptions (gamma|AΔV| + log2 C(256,|AΔV|)),
base from a within-fixture cache (log2 size) and/or a vocabulary (−log2 P). LOFO over the 27 families with S
tokens, cold start per fixture. Totals add E11's best token arm (U1 adaptive + run, κ=4) and non-S parameters.

### Results (macro S bits per S set; totals in bits/offset over all 32 families)

| arm | S bits/S | total bits/off |
|---|---|---|
| X explicit (= E11 code) | 64.63 | 10.60 |
| A0 explicit + within-fixture cache (no knowledge) | 41.02 | 5.44 |
| H hand classes (no data) | 39.00 | 5.16 |
| L learned (31 families' sets) | 37.91 | 5.13 |
| **LH learned ∪ hand** | **36.88** | **4.97** |
| W-perm (L, values permuted) | 41.61 | 5.48 |
| W-fam (L from one random other family) | 41.39 | 5.46 |
| D lzma (per fixture, E11) | – | 8.87 |

- **P1 falsified:** L/A0 = 0.92 (target ≤ 0.85). **P2 falsified:** L/H = 0.97 (target ≤ 0.95).
- **P3 falsified as written:** W-perm/A0 = 1.01 holds (wrong values do not help), but L < W-perm on only 12/27
  families (target ≥ 60 %); on the other 15 no vocabulary entry is ever used and every vocabulary arm pays the same
  extra mode bit.
- **P4 holds:** LH total 4.97 < lzma 8.87 bits/offset, but A0 alone is already 5.44.
- **P5 falsified:** vocabulary description (28.7 k bits per fold) + held-out L bits = 76.4 k > A0 47.7 k. On net
  MDL the learned vocabulary does not pay for itself.
- **Falsifier triggered:** the data-free cache captures 85 % of the best arm's gain over explicit coding.

### Exploratory (not pre-registered)
1. Learned gains are narrow: by bits saved, tplink-smarthome 781, dns 529, mdns 394, ssdp 319, syslog 305,
   netbios-ns 284; per-family winner A0 13, L 8, H 4. Removing DNS siblings from training costs little (macro
   37.91 → 38.17; dns 12.0 → 13.4 via netbios-ns), so the transfer is real but limited to families sharing an
   encoding substrate (DNS labels, ASCII text). Hand ASCII classes win on text families (syslog 12.8 vs L 30.0,
   ssdp 9.3 vs 17.3).

### Reading
1. **Correction of E11 N28:** lzma did not beat the models because of missing knowledge; it beat them because the
   E11 code had no reuse mode. A data-free within-fixture "same set as before, with exceptions" cache halves the
   total description (10.60 → 5.44) and beats lzma by 39 %.
2. Q4b: cross-family value-set knowledge adds only ~8 % beyond that cache, concentrated in substrate-sharing
   families, and does not pay its own description cost. With E11, the stored unit that transfers at this
   representation is small: per-byte type by position, plus a few substrate classes (DNS label, ASCII text). Most
   of the compressible structure is within-message repetition, which a generic heuristic captures.

**Next (E13):** Q1 again, with prediction rather than compression: does the E11/E12 knowledge (types + cache +
substrate classes) improve few-shot (k = 3) *acceptance prediction* of a held-out family — recall and near-miss FPR
(N23) — over the same model without cross-family priors, with wrong-prior and lzma-free controls? If compression
gains do not become prediction gains, close Q4 and move to Q5-style questions that need no paid quota.

## 2026-12-08: E13: do E11/E12 knowledge priors become few-shot acceptance *prediction*? (Q1-pred)

- Pre-registration `experiments/e13_fewshot/PREREG.md`, frozen before any evaluation run (commit 4ec0d01, sha256 in
  `PREREG.sha256`). Only a data count ran before freezing. One smoke run (dns) printed only timing and the sanity
  counter.
- Prior art: E2 (no matched-FPR comparison), N23 (near-miss FPR), TransRE / Zhao 2025 / BinPRE (passive format
  transfer, no acceptance prediction with wrong-knowledge controls).

**Host and cost:** no new host calls (E1 probes, protocol-detector `e5c0f90`); no worktree. Primary 34 s wall
(3 processes), exploratory 36 s.

Commands:
- `nice python3 experiments/e13_fewshot/e13_eval.py` → `results/e13_fewshot.json`, `e13_fewshot.log`
  (per-item scores `e13_scores.npz`, 17 MB, deleted; regenerable)
- exploratory: `nice python3 experiments/e13_fewshot/explore.py` → `results/e13_explore.json`, `e13_explore.log`

Method: LOFO over 23 families, k = 3 payloads, 20 draws, no oracle access to the held-out family. Every arm gives
q_o(v); score = Σ −log2 q; one global threshold; recall at pooled near-miss FPR 0.05 (8 host-verified single-byte
rejects per held-out positive). Sanity: B0 at τ = 0 equals E9's seen-values rule (0 mismatches).

### Results (pre-registered)

| arm | R@nm05 | R@nm10 | R@fam01 | AUC pos/nm |
|---|---|---|---|---|
| B0 seen-count (deterministic) | 0.220 | 0.244 | 0.441 | 0.554 |
| D-lzma (generic compressor) | 0.144 | 0.208 | 0.108 | 0.562 |
| G generic agree⇒const | 0.223 | 0.253 | 0.458 | 0.577 |
| **H hand classes + reuse (no data)** | **0.237** | **0.354** | **0.478** | 0.594 |
| K-types (learned, E2/E11 unit) | 0.072 | 0.148 | 0.109 | 0.533 |
| K-full (learned + E12 vocab + reuse) | 0.083 | 0.151 | 0.087 | 0.538 |
| W-perm (wrong) | 0.058 | 0.123 | 0.003 | 0.525 |
| W-fam (one other family) | 0.053 | 0.114 | 0.025 | 0.535 |
| *U oracle union of the samples' own probes (ref.)* | 0.166 | 0.331 | 0.411 | 0.615 |

- **P1 falsified:** K-full 0.083 vs target ≥ 1.15 × 0.237. **P2 falsified:** K-full − K-types = +0.010 (≥ 0.03).
- **P3 holds:** W-perm 0.058 < B0 0.220; W-fam 0.053 < K-full 0.083.
- **P4 falsified:** R@fam01 K-full 0.087 vs H 0.478. **P5 falsified.**
- **Falsifier triggered:** the data-free H arm has the whole gain over B0 (+0.016); K-full's gain is negative.

### Falsification and diagnostics (exploratory, not pre-registered; `e13_explore.json`)
1. **Is it only the scoring?** The learned q gives seen values q < 1 (a length-dependent baseline cost). Dividing q
   by its per-offset max (K-norm) restores K-types to 0.219 (= B0) and K-full to 0.138. Still no gain.
2. **Within-draw ranking (positive vs its own 8 near-misses, no pooled threshold):** H 0.850 > K-full 0.816 >
   K-types 0.810 > B0 = G 0.803 > U 0.786 ≫ W-perm 0.518. The learned priors give +0.01 over B0; data-free hand
   classes give +0.05.
3. **Set-prediction log-loss** (bits per offset over all 256 values, against y's own acceptance set): B0 259.6 <
   K-types 266.4 < W-perm 275.3 < K-full 282.7 < G 364 < U 417 < H 449. The learned tables are not even better
   calibrated than "seen ⇒ 1, else ½"; the permuted table is as close.
4. Why: the learned label is contextual single-byte acceptance in y. At offsets where the 3 samples disagree, a
   value *seen* in another sample is accepted in y only 50–75 % of the time (lengths, IDs, relational bytes), so the
   prior penalises real positives. Per-offset priors cannot express that this is relational.
5. Uncomfortable reference: the oracle union of the samples' own probes (≈ 49 k host calls) is *worse* than plain
   seen values at matched near-miss FPR (0.166 vs 0.220). Per-offset independent membership, even exact, is too
   loose for near-miss discrimination.

### Reading
Compression knowledge does not become prediction knowledge. Across E2, E4, E8, E9, E11, E12 and now E13, every
per-offset cross-family prior either matches or loses to data-free heuristics once the near-miss FPR is matched.
Q4 is closed for this host and representation; Q1 (cross-family transfer for few-shot learning) is answered
"no beyond generic heuristics" for per-offset representations. The predictive information is relational within a
message and specific to the family, which only the held-out family's own oracle can reveal.

**Next (E14, direction change):** stop cross-family priors. Test *active, within-family* learning on the held-out
family with a small query budget: from k = 3 samples, synthesise multi-byte variants (crossover of samples plus random
mutants, the E10 breadth winner), keep the host-verified accepted ones as extra positives, and measure recall at
matched near-miss FPR vs budget (0, 256, 1024, 4096 calls), against random-byte queries and the E9 positional
union. This needs host calls in a throwaway worktree.

## 2026-12-09: E14: active within-family learning from k = 3 samples (Q6)

**Prereg:** `experiments/e14_active/PREREG.md`, sha256 `e05cb430f68903b226a94d19a50339aaf7ca0d54819e8e8868ab8f3950f60a8a`
(commit f237fed, frozen before any run). **Host:** protocol-detector `e5c0f90` in a throwaway detached worktree
(removed). Harness `zz_active_test.go`: 460 draws (E13's) × {X crossover+mutation, M1 single-byte, RND} × 4096
queries = 5.65 M host calls, 4.6 s. Raw `q.bin` (379 MB, scratch, not committed) sha256 `c9ade7cf…575463499`.
Eval `e14_eval.py eval` 49 s on 3 processes → `results/e14_active.json`; exploratory `explore.py` 5 s →
`results/e14_explore.json`. Acceptance rates: X 0.191, M1 0.371, RND 0.002.

| arm (R@nm05 / AUC pos-vs-nm) | @0 | @256 | @1024 | @4096 |
|---|---|---|---|---|
| B0 seen (samples) | 0.220 / 0.554 | | | |
| H hand classes (E13, recomputed) | 0.236 / 0.594 | | | |
| NN Hamming, samples only (NN0) | 0.166 / 0.545 | | | |
| NN-X (host-verified) | | 0.168 | 0.169 / 0.547 | 0.173 / 0.548 |
| NN-M1 | | 0.167 | 0.168 | 0.175 |
| NN-RND (≈ no accepts) | | 0.166 | 0.166 | 0.166 |
| NN-Xall (unverified) / NN-Xshuf (wrong labels) | | 0.170 / 0.168 | 0.173 / 0.170 | 0.177 / 0.173 |
| Seen-X | | 0.222 | 0.223 | 0.236 / 0.564 |
| Seen-M1 | | 0.221 | 0.224 | **0.241** / 0.564 |

- **P1 falsified** (0.169 vs ≥ 0.271). **P2 falsified** (+0.005). **P3 falsified** (labels: −0.004 vs Xall).
  **P4 falsified** (+0.001). **P5 holds** (Seen-X@1024 0.223 ≤ 0.240). **Falsifier triggered** (NN-RND@1024 within
  0.003 of NN-X@1024). Rival R1/R2 both stand: the NN scorer is worse than B0 and queries do not move it.

### Falsification and diagnostics (exploratory)
1. **Why NN cannot work here [M]:** unit Hamming NN is 1-Lipschitz, and every near-miss is one byte from a held-out
   positive, so at any threshold τ all near-misses of positives with d ≤ τ−1 are accepted. Only exact matches
   (d = 0) are separable; 14.9 % of held-out positives equal a sample on the compared prefix, which is NN0's recall.
2. **Distance:** median NN distance of a held-out positive to the samples is 7 bytes; after 4096 X queries it is 6.
   Fraction at d = 0 barely moves (0.149 → 0.149). Local augmentation (1-3 bytes) does not reach other real messages.
3. **The one gain is real but small:** Seen-M1@4096 0.241 vs B0 0.220 (+0.021, ≈ H). Label control: the same number of
   unverified M1 mutants gives 0.193. So host labels matter for per-offset value sets, at ~4 k calls per draw, to
   reach what a data-free hand rule gives for free.

### Reading
Sources: the system discovered which mutants the host accepts; the researcher supplied generators, scorers and the
near-miss metric. Active querying near 3 samples does not make them predict other real messages at matched
near-miss FPR: real positives differ from the samples in ~7 bytes at once, while near-misses differ by one byte at a
constrained offset. The prereg's NN scorer was the wrong instrument (item 1, provable before running; noted here, not
hidden). What queries *can* reveal is where the constraints are, not which values co-occur.

**Next (E15, offline, no new host calls; reuse E14 queries, regenerated in 5 s if needed):** weighted scorers:
weight offset o by the host rejection rate of M1 mutants at o (constrained offsets heavy, free offsets ≈ 0), for both
Seen and NN. Controls: weights from sample disagreement only (data-free), shuffled weights across offsets, uniform.
Caution: near-misses are drawn at constrained offsets by construction, so weighting is favoured; also report
family-negative FPR and a random-offset near-miss set.

## 2026-12-10: E15: offset-weighted scorers from host rejection rates (Q7)

**Prereg:** `experiments/e15_weights/PREREG.md`, sha256 `c60e3f6c9076765d54160faf0daa913522c07e90196b0e44ae863b0f752320df`
(commit 1fb0b96, frozen before any run). Offline, no new host calls: E14 `q.bin` (sha256 re-checked `c9ade7cf…575463499`).
`nice python3 experiments/e15_weights/e15_eval.py ~/.hermes/cache/scratch/e14/q.bin` → `results/e15_weights.json`,
4 s wall, 3 processes, 223 MB. Weights w_o = (rej_o+1)/(n_o+2) from the M1 single-byte queries of the 3 samples.

| arm | R@nm05 | R@nm10 | AUC | fam FPR@τ05 | AMUT rec@τ05 |
|---|---|---|---|---|---|
| B0 | 0.220 | 0.244 | 0.554 | 0.003 | 0.051 |
| H (hand classes) | 0.237 | **0.354** | 0.594 | 0.003 | 0.051 |
| Seen-Wdis (data-free) / Seen-Wshuf@4096 | 0.223 / 0.221 | 0.253 / 0.263 | 0.585 / 0.567 | 0.003 | 0.051 / 0.083 |
| Seen-Wrej @256 / @1024 / @4096 | 0.258 / 0.266 / **0.267** | 0.275 / 0.290 / 0.294 | 0.571 / 0.576 / 0.578 | 0.005-0.008 | 0.176 / 0.199 / 0.201 |
| Seen-Wrej-M1@4096 (weights × verified value table) | **0.282** | 0.311 | 0.586 | 0.009 | 0.218 |
| NN0 / NN-Wdis / NN-Wrej@4096 | 0.166 / 0.173 / **0.238** | 0.184 / 0.220 / 0.260 | 0.545 / 0.579 / 0.570 | 0.003-0.008 | 0.006 / 0.006 / 0.187 |
| x-H-Wrej @256 / @4096 (exploratory, added after) | 0.243 / 0.269 | 0.345 / **0.361** | 0.621 / **0.634** | 0.004 / 0.007 | 0.134 / 0.195 |

- **P1 holds** (0.267 ≥ 0.26, narrowly). **P2 holds** (+0.046 over shuffled). **P3 holds** (+0.044 over data-free).
  **P4 holds** (NN 0.166 → 0.238: weights lift the Lipschitz bound of N37). **P5 holds** (fam FPR +0.004; AMUT recall
  0.051 → 0.201, so R3 is rejected: free-offset accepted mutants are kept, not lost). Falsifier not triggered.
- **Falsification checks.** Tie-breaking is not the cause (shuffled weights also break ties: 0.221). Data-free
  disagreement weights give nothing (+0.003); correlation of Wrej with Wdis per family is −0.07…0.53 (mean ≈ 0.2), so
  the queries carry location information the samples do not. Most of the gain comes from the first 256 calls (0.258).
- **Limits.** The gain is modest (+0.047 over B0, +0.031 over H at nm05) and at nm10 the hand classes still win
  (0.354 vs 0.294). Combining them (exploratory, not pre-registered) gives the best AUC (0.634) and nm10 (0.361) but
  needs confirmation. NM are drawn at constrained offsets, which favours weighting; AMUT is the counter-check.

### Reading
Sources: the host told *where* constraints are (rejection rates); the researcher chose the weighting formula,
scorers and metrics. First positive answer to Q7: ~256 host calls per family locate constraints well enough to beat
the data-free hand rule at matched near-miss FPR, while also accepting real free-offset variants. Unlike E14, the
information used is location, not values.

**Next (E16, offline, cheap):** pre-register the H × Wrej combination as primary on a fresh split (new near-miss seed and
new AMUT seed, budgets 64/256), with Wdis × H and Wshuf × H as controls, to confirm or kill the exploratory result.

## 2026-12-11: E16: confirm H × Wrej on a fresh split (Q7)

**Prereg:** `experiments/e16_confirm/PREREG.md`, sha256 `ce23e1cfe03214f21732be4c787eef2234803b25a9dd6d494b903df93a436462`
(commit bc7f730, frozen before any run). Scratch `q.bin` had been pruned; regenerated with the E14 harness at
protocol-detector `e5c0f90` (throwaway worktree, removed; 4.4 s) and it re-hashed to `c9ade7cf…575463499` exactly.
`nice python3 experiments/e16_confirm/e16_eval.py ~/.hermes/cache/scratch/e14/q.bin` → `results/e16_confirm.json`,
3.4 s, 3 processes. Fresh seeds: NM `nm16`, AMUT `amut16`, negatives `e16neg`.

| arm | R@nm05 | R@nm10 | AUC | fam FPR@τ05 | AMUT rec@τ05 |
|---|---|---|---|---|---|
| B0 / H | 0.220 / 0.241 | 0.244 / 0.356 | 0.554 / 0.595 | 0.001 | 0.050 |
| Seen-Wrej@256 | 0.258 | 0.276 | 0.571 | 0.002 | 0.175 |
| H-Wrej@64 / **@256 (primary)** / @4096 | 0.248 / **0.248** / 0.274 | 0.342 / 0.347 / 0.368 | 0.609 / **0.623** / 0.635 | 0.001-0.003 | 0.096 / 0.138 / 0.201 |
| H-Wshuf@256 | 0.240 | 0.288 | 0.602 | 0.001 | 0.090 |
| H-Wdis (data-free) | 0.241 | 0.348 | 0.616 | 0.001 | 0.050 |

- **P1 holds** (AUC +0.028). **P2 holds narrowly** (+0.006 at nm05; nm10 −0.009 within the −0.01 margin).
  **P3 fails** (+0.008 over shuffled, needed +0.02). **P4 fails** (+0.006 over data-free, needed +0.01).
  **P5 holds** (AMUT 0.050 → 0.138). **P6 holds** (0.248 ≥ 0.241). Falsifier not triggered (needs both metrics
  within 0.01; AUC gap to shuffled is 0.021).
- **Falsification reading.** Re-drawing near-misses alone moves H by +0.004 (0.237 → 0.241), so the 256-call
  nm05 gain (+0.006) is at noise level. Most of the AUC gain is reproduced by data-free disagreement weights (0.616).
  The 256-call combination is **not confirmed** as better than H at the strict point.
- At 4096 calls (secondary, not primary) the E15 numbers reproduce on fresh sets: 0.274 / 0.368 / 0.635 vs E15
  0.269 / 0.361 / 0.634, beating H at both operating points while keeping 4× AMUT recall.

### Reading
Sources: the host supplied rejection labels; the researcher supplied H, the weighting formula and thresholds.
Empirically, cheap (≤ 256 calls) location weights add little on top of hand classes; the combined gain needs
thousands of calls per family. Limits: one fresh seed, no CI; 23 families pooled.

**Next (E17, offline, cheap):** pre-register H-Wrej@4096 vs H and vs H-Wshuf@4096 on a third seed (`nm17`), with a
draw-level bootstrap CI (1000 resamples); if the lower CI bound of (H-Wrej@4096 − H) at nm05 is > 0, keep it, else
close Q7 as "location weights help only the plain seen-value scorer".

## 2026-12-12: E17: bootstrap CI for H × Wrej@4096 on a third seed set (Q7)

**Prereg:** `experiments/e17_ci/PREREG.md`, sha256 `efcf069a56204cd98c4fee63974bd4f248dee678b3b41967615d5e4a5efe8afa`
(commit da8a00e, frozen before any run). `q.bin` still in scratch, re-hashed `c9ade7cf…575463499`. Seeds `nm17`,
`amut17`, `e17neg`, `e17shuf`, `e17boot`. `nice python3 experiments/e17_ci/e17_eval.py ~/.hermes/cache/scratch/e14/q.bin`
→ `results/e17_ci.json`, 18 s (bootstrap 15 s), 3 processes. No host calls (offline on stored queries).

| arm | R@nm05 | R@nm10 | AUC | fam FPR@τ05 | AMUT rec@τ05 |
|---|---|---|---|---|---|
| B0 / H | 0.221 / 0.244 | 0.245 / 0.357 | 0.554 / 0.596 | 0.000 | 0.048 |
| **H-Wrej@4096** | **0.277** | 0.373 | 0.637 | 0.002 | 0.202 |
| H-Wshuf@4096 | 0.241 | 0.264 | 0.603 | 0.001 | 0.088 |
| H-Wdis | 0.244 | 0.349 | 0.617 | 0.000 | 0.048 |

Draw-level (family-stratified) 95% CI of nm05 differences: vs H +0.034 [+0.020, +0.039]; vs shuffled +0.036
[+0.027, +0.045]; vs data-free +0.034 [+0.020, +0.039]; vs B0 +0.057 [+0.048, +0.063].

- **P1-P5 all hold**; prereg decision: keep H-Wrej@4096 as the Q7 answer (cost: 4096 host calls per draw).
- **Falsification (post-hoc, `e17_falsify.py` → `results/e17_falsify.json`).** Draws in one family share held-out
  positives, so the draw-level CI is optimistic. Resampling *families* (1000×): vs H [−0.011, +0.056], 5.7% ≤ 0.
  Per family: 8 up, 4 down (snmp −0.079, kerberos −0.021, ikev2 −0.014, coap), 11 exactly tied; gains concentrate
  in lifx-lan +0.21, dns +0.18, rtp +0.10. Leave-one-family-out minimum still +0.025 (drop lifx-lan).
- Draw-level CI is lumpy (point near upper bound) because R@nm05 is a step function of a quantile threshold.

### Reading
Sources: host rejection labels (system); H, weight formula, thresholds (researcher). Empirically, with 4096 calls the
combination reliably beats H on *these 23 families* (three seed sets agree), and the gain is location-specific
(shuffled gives nothing). It is not shown to transfer to an unseen family: the family-level interval crosses 0 and
a few families carry it. Q7 is closed as "yes, with thousands of calls, family-dependent".

**Next (E18, offline, cheap):** explain the family split: for each family, correlate the nm05 gain with
(a) fraction of offsets where H is already confident (nS = 1 and small hand class) and (b) rejection-rate contrast
(var of W over o < n). Pre-register a predictor (e.g. gain > 0 iff var(W) above median) and test it on the 23
families with the E16 seed as development and E17 as evaluation. If neither explains it, move to the next README
question.

## 2026-12-13: E18: does a seed-free family feature explain the H × Wrej@4096 family split? (Q7 follow-up)

**Prereg:** `experiments/e18_famsplit/PREREG.md`, sha256 `de470d3b6a0bd0a966a09467435ba0f085b052109053ea0408fb3a3989b6543f`
(commit 1ca09f4, frozen before any run). Scratch `q.bin` had been pruned; regenerated with the E14 harness at
protocol-detector `e5c0f90` (throwaway worktree, removed; 4.4 s), re-hashed `c9ade7cf…575463499` exactly.
`nice python3 experiments/e18_famsplit/e18_eval.py …/q.bin` → `results/e18_famsplit.json`, 11.7 s, 3 processes.
Fresh evaluation near-misses `nm18`/`amut18`; E17 per-family gains as dev (reported only).

| predictor (23 fams) | eval ρ (nm18) | perm p | sign acc (≠0, n=11) | dev ρ (nm17) |
|---|---|---|---|---|
| varW (+) | +0.390 | 0.036 | 0.636 | +0.282 |
| conf (−) | +0.161 (wrong sign) | 0.77 | 0.545 | +0.272 |
| control n | +0.029 | 0.44 | 0.545 | −0.137 |

- **P1 fails narrowly** (ρ 0.39 < 0.40, though p < 0.05); **P2 fails** (0.64 < 0.75); **P3 fails** (wrong sign);
  P4 holds for varW only. Prereg decision: split **not explained** by these features.
- **Falsification / stability:** ρ(gain17, gain18) = 0.68, so family gains are partly stable, but single families
  swing with the near-miss seed (dns +0.175 → +0.042, llmnr +0.007 → +0.250, kerberos −0.021 → +0.006; lifx-lan
  stays top, snmp stays negative). Per-family gains are too noisy at 8 near-misses/sample for a 23-point predictor.

### Reading
Sources: host rejection labels (system); features, thresholds (researcher). Empirically, families with more contrast
in rejection rates tend to gain (weak, ρ ≈ 0.3-0.4 on both seeds), but not enough to predict the sign. Q7 stays
closed as "family-dependent, unexplained".

**Next (plan only):** Q7 line is done. Next cycle: re-read README open questions (Q3-original, Q4, Q5) and pick the
one that is offline/CPU-only and cheap; Q5 needs an LLM agent and paid/worker calls, so it is out unless Lee
approves. Write a short prereg for the chosen one before any run.

## 2026-12-14: planning only (no experiment run)

Re-read README open questions as E18 "Next" asked. All ranked questions are closed or blocked: Q1-Q4b, Q6, Q7
closed; Q3-original was answered by E10 (reopen only for a host without a per-validator hint, which we do not have);
Q4-MDL is covered by E11/E12; Q2's "variant-generating method" reopen condition was effectively tested by E14 (Q6,
active verified variants, no gain); Q5 needs paid/worker calls and stays blocked without Lee's approval. Choosing a
new question needs care, so per the token rule this cycle writes a plan and stops.

**Candidate Q8 (offline, CPU-only, fits the evolution thesis):** can black-box acceptance profiles act as a
*change detector across product revisions*? For pairs of consecutive protocol-detector commits that touch Go
validators, build the E14 harness at both revisions (throwaway detached worktrees), probe each family's fixed
near-miss set (same seed), and flag families whose accept set changes. Ground truth = families whose validator
files the diff touches (researcher-supplied mapping, frozen in prereg). Arms: profile diff (k-byte near-misses),
fixtures-only diff (baseline: run committed fixtures), random byte strings (control), shuffled family→file mapping
(null). Draft predictions: profile diff recall ≥ 0.8 on touched families with ≤ 1 false flag per 10 untouched
families, and it beats fixtures-only recall by ≥ 0.2 (else N: fixtures suffice, as in E10).

**Next (E19):** list candidate commit pairs (`git log --oneline -- '*.go'` on protocol-detector, read-only), check
the harness builds at ≥ 2 old revisions (< 5 min), then freeze `experiments/e19_revdiff/PREREG.md` with the pair
list split dev/eval and the predictions above; run only after the hash is logged. If the harness does not build at
old revisions, record that and pick a smaller variant (single pair).

## 2026-12-15: E19 feasibility check (no evaluation run)

Followed the 14/12 "Next". Read-only listing of protocol-detector first-parent history (local `origin/main` =
`e5c0f90`, no fetch): since the Go migration (`82552df`) only two merges touch datagram validator code
(`go/internal/protocols/framed/*`, `engine/datagram.go`): `31318c3` (Culvert landing) and `6c6d4dd` (decrypt
hardening, 12 lines in datagram.go). The `31318c3` validator diff is a pure rename (`DatagramValidators[...]` →
`datagramValidators` + `DatagramValidatorFor`), so it should change no accept decision. Harness check: the E14
harness compiles and runs (skip path) at `31318c3^1` in a throwaway worktree (1.7 s wall, removed).

**Pre-run incoherence (skill step 7):** the planned ground truth "families whose validator files the diff touches"
is wrong for this history: the only touching pair is a refactor (file-touch ≠ behaviour change), and there are 0
natural behaviour-changing pairs, so recall is undefined. Restated Q8: given a *seeded* single-family validator
change (mutation-testing style: flip a comparison, shift a length/offset bound, drop one check), does the near-miss
profile diff name the mutated family better than the committed fixtures? Natural pairs `31318c3` and `6c6d4dd`
become the false-flag check (prediction: 0 flagged families).

**Next (E19):** at `e5c0f90`, write ≤ 3 mutation operators applied by a script to each ported framed validator
(dev = 1/3 of families, eval = rest, split by sha256 of name), freeze `experiments/e19_revdiff/PREREG.md` with
predictions (profile-diff recall ≥ 0.8 on eval mutants that change ≥ 1 fixture or near-miss decision; beats
fixtures-only recall by ≥ 0.2; random-bytes control and shuffled family attribution as nulls; 0 flags on both
natural pairs), log its hash, then run. Budget < 30 min CPU; if mutants × build time exceed it, sample mutants.

## 2026-12-16: E19: seeded validator mutants, near-miss profile vs committed fixtures (Q8)

**Prereg (local only; contains D0 development results):** `experiments/e19_revdiff/PREREG.md`, sha256 `eaf3821685999587b5e985f0fe8c51426ae1749c6acb0d36372fb59f07e4d5df`
(commit 6d41599, frozen after the dev run, before eval). **Host:** protocol-detector `e5c0f90`, throwaway worktree
(removed); frozen inputs `cases.json` sha256 `a8e34746…5440bdd7`. `mutate.py` (researcher-supplied: 16 families,
operators NEG/BND/CST, one hashed site each → 42 mutants), `run.sh dev|eval|natural|base2`, `analyze.py`.
Cost: ≈ 3.4 M host calls and ≈ 12 s per build; dev 3 m 20 s, eval 4 m 10 s, natural 4 builds ≈ 1 min.
Baseline rerun byte-identical.

| eval (23 mutants: 0 crash, 4 unseen, 19 live) | recall (own family flagged) | false-flag rate |
|---|---|---|
| F committed fixtures, full outcome key | **0.947** (18) | 0 |
| P near-miss accept profile | 0.895 (17) | 0 |
| PK near-miss full outcome key | 0.947 (18) | 0 |
| R random strings (control) | 0.158 (3) | 0 |
| shuffled attribution (null) | 0.000 | |

Predictions: P1 (P ≥ 0.8) holds; **P2 (P − F ≥ 0.2) fails: −0.05**; P3 (false flags ≤ 0.1) holds (0); P4 (R ≤ 0.3)
holds; P5 holds; P6 holds: both natural pairs flag 0 families in every arm (and `6c6d4dd` = `e5c0f90` profile).

**Falsification / reading.** Over all 30 live mutants (dev+eval), near-misses catch what fixtures miss only 3 times
(once by P, twice only by PK's reason strings); fixtures catch one that P/PK miss (a negative fixture whose
reason changed). Attribution is trivial here: the hint routes each input to one validator,
so no arm ever flags a wrong family; "naming the family" carries no information beyond kill/no-kill. 11 of 42
mutants are unseen by every arm. The initial inference of a shared execution gap was too broad (see E20).
Sources: mutants and targets are researcher-supplied;
syntactic mutants are not real developer changes; "live" is defined by the arms' union (recall is an upper bound).
Bottom line: N, fixtures suffice as a change detector for these validators, as in E10.

**Next:** Q8 is answered negatively for single-hint datagram validators. Do not extend E19 with more operators. Next
cycle: plan only: choose whether any open question remains worth CPU (candidate: unseen-mutant paths as a
fixture-coverage gap finder, i.e. can a generator reach the 11 unseen sites; check prior art on mutation-guided
fuzzing first), or record the programme as paused pending Lee.

## 2026-12-17: Q9 decision (plan only, f1e2df2; zero host calls)

**Reading.** Mu2 (*Guiding Greybox Fuzzing with Mutation Testing*, ISSTA 2023, doi:10.1145/3597926.3598107)
already uses mutant feedback for generation. *Systematic Assessment of Fuzzers using Mutation Analysis*
(USENIX Security 2023) distinguishes coverage from detection. E19 measured the latter. Before spending
CPU on generation, check whether the 11 undetected edits actually identify gaps in the existing examples.

**Next:** E20, one coverage audit only. Preregister and hash before measuring. Replay E19's fixed fixtures
on the original e5c0f90 in scratch; count exact expression evaluations, not line hits (short-circuiting).
Keep E19's dev/eval split. Predict ≥3 of the 4 undetected eval edits were not exercised by fixtures,
across ≥2 families. Require hits for all fixture-detected controls and identical outputs without counters;
exclude crashes, report shared sites once as a sensitivity check. No new inputs or mutants. If the prediction
fails or exact measurement is impractical within 30 CPU minutes, pause pending Lee. Q5 remains deferred.

## 2026-12-18: E20 — do fixtures execute E19's undetected edits? (Q9)

**Prereg before replay:** `experiments/e20_reach/PREREG.md`, SHA256 `4b59191da0796619a7838941438f632c218c8a7cd3c81f73918253d9139717d1`.
P1: ≥3/4 undetected eval edits not executed, across ≥2 families. Require all F controls hit and identical outcomes.

Frozen in `3e59cdc`. From repo root, `W=$HOME/.hermes/cache/scratch/e20-20261218`;
`nice git -C /home/hermes/projects/protocol-detector worktree add --detach "$W" e5c0f90`;
`time nice python3 -B experiments/e20_reach/audit.py "$W" dev`, then `eval` instead of `dev`.
Go 1.27.4 offline; 2,332 calls, 16.10 CPU s / 7.68 wall s including builds; scratch removed.
Researcher supplied E19 edits/labels and Go AST counters. Measured on originals only; excluded one dev crash.

| split | unexecuted / undetected edits | distinct sites | F controls hit | identical fixture outputs |
|---|---|---|---|---|
| dev | 2/7 | 2/6 | 9/9 | 132/132 |
| eval | 2/4 | 2/4 | 18/18 | 1034/1034 |

**Reading / falsification.** P1 failed. Two undetected eval comparisons had zero hits; the others had 17 and 6.
Including other replayed hints changed no counts. Two dev edits share one comparison. Correction to E19:
a comparison presumed unexecuted ran twice. Execution alone cannot distinguish missing boundary inputs from
masked effects or equivalent edits. Per-family counts: `results/e20_{dev,eval}.csv` (local only).

**Next:** Programme paused pending Lee per E20 stop rule. No further experiments or repeated plans; Q5 deferred.
