# LIMITS NOTE AND CERTIFICATION PATHS (Sonnet 1, 2026-11-28)

**Status: preregistered proposal; no gate, tier, threshold or hash changes; Stage 2 stays blocked.** Evidence labels: **[M]** measured by another lane, **[T]** derived here from stated formulas, **[G]** guess (priors, not evidence).
Trigger: E0 (PR #17) and E0-E (PR #18) both end at 0 of 40 C-only `verified`-capable protocols at N ≤ 190 (E0-E: best m_eff ≈ 2 at κ = 1, against about 4 needed). The PI's question: is the binding constraint the evidence, or the certification policy? Lee's rule: keep fundamental and implementation limits distinct.

## 1. Answer first
1. **Both kills are spec-only counts under one policy**: ε = 10⁻⁶ at the flow level, the union over R rules, and verification by multiplying per-component caps (v2-F). Under that policy no first-message or four-turn evidence is enough. They do not show that the *information* is missing at a weaker target. [T]
2. **At ε = 10⁻⁶ nothing certifiable exists by any route we can staff.** Assumption-free certification needs N ≥ 3/ε independent units, 3 × 10⁶ at ε = 10⁻⁶ (§2, F-b). The model-assisted route needs m_eff ≈ 4; the specs give about 2.
3. **At ε ≈ 10⁻² to 10⁻³ the data requirement is ordinary**: 300 to 3 000 independent units (§3). And the weak-spec protocols that H4 rejected (Nano 14.4 bits, Harman 16.0, TDS 12.9 against θ 26.3) sit **above** the θ that ε = 10⁻² implies for a set of about 40 rules (about 13 bits). [T, from H4 numbers]
4. So the **binding constraint is the certification policy, specifically ε and the demand that it be met by analytic or product-of-components arguments**. The fundamental limits are real but sit elsewhere (§2). Which paths are a real route to a self-evolving loop: §5.

## 2. Limits, separated
Classes: **F** fundamental (any detector, any architecture), **S** statistical (a floor on independent data for a claim), **P** policy (a choice that can be made differently), **M** method or implementation (this gate's way of meeting the policy). Legend as in `LIMITATION_CLASSIFICATION.md`.

| # | Statement | Class | Can it move? |
|---|---|---|---|
| F-a | Any detector with target recall r has FP ≥ 2^−b, with b the structure bits of the target against the **true deployment null** (Neyman-Pearson, F1) | **F** | No. It can be estimated badly, not removed |
| F-b | Assumption-free certification of FP ≤ ε from i.i.d. negatives needs N ≥ ln(1/δ)/ε independent units (≈ 3/ε at 95 %, zero failures). Below that, any certificate rests on a model assumption (F2) | **F / S** | No. More data lowers ε only as 3/N |
| F-c | The unit is an independent source, not a flow (A-03). Repetition by one source is not independent evidence | **F** | No |
| F-d | First-message and first-turn constants a spec **requires** carry few rare components (E0, E0-E: m_eff 0-2 for protocols without a 7-byte run) | **F for the protocol set**, conditional on counting only spec-required structure | Only by evidence the spec does not fix (implementation constants, relations at variable offsets, more turns) |
| F-e | Unknown-path negatives have no ground-truth label in production, so FP on them is not observable from live traffic alone | **F** | Only by a label source: a labelled corpus, or audit of sampled hits |
| P-1 | ε = 10⁻⁶ at the flow level; it encodes an assumed prevalence 1 in 10⁴ at 99 % precision (ε ≤ π r (1 − P) / ((1 − π) P)) | **P** (a guess about π) | Yes: Q-15. Prevalence measured, or precision audited |
| P-2 | The target is the **flow** FP, not the precision of the hits | **P** | Yes: precision is measurable from audited hits (§4 e) |
| P-3 | Set-level FP by union over R rules: θ = log₂(2R · N_states / ε) | **P/F mixed**: the sum is right when rule null masses add; the *per-rule* split is a choice | Yes: test the **set** directly (§3 a), or define FP per scope (§4 d) |
| P-4 | Two directions (factor 2) and N_states (evaluation points) | **P/M** | Partly: by fixing one evaluation point and one direction |
| M-1 | The uniform per-rule analytic null (v1) and its product over components (v2-F, independence between blocks) | **M** | Yes: replace by empirical bounds on the whole rule or set |
| M-2 | `verified` per component: m_eff · log₂(N / 1.609) ≥ θ | **M**, built from F-b applied to one component plus an independence assumption | Yes: the whole-rule bound is log₂(N / 3) bits and needs no independence |
| M-3 | Spec-required counting in E0 and E0-E; descriptions from memory; κ not measured | **M** | Yes: H-R2, spec reader, implementation constants |

**Reading the law.** m_eff · b(N) ≥ θ combines F-b (each event verified to about log₂ N bits) with an independence assumption (M-2) and P-1 to P-4 (θ). The closed form of the best certifiable ε for evidence m_eff at N units and R rules is **ε_min = 2R · (1.609 / N)^m_eff** [T]:

| m_eff | N = 100, R = 1 | N = 190, R = 1 | N = 190, R = 10 | N = 909, R = 1 |
|---|---|---|---|---|
| 1 | 3.2 × 10⁻² | 1.7 × 10⁻² | 1.7 × 10⁻¹ | 3.5 × 10⁻³ |
| 1.5 | 4.1 × 10⁻³ | 1.6 × 10⁻³ | 1.6 × 10⁻² | 1.5 × 10⁻⁴ |
| 2 (E0-E best) | 5.2 × 10⁻⁴ | 1.4 × 10⁻⁴ | 1.4 × 10⁻³ | 6.3 × 10⁻⁶ |
| 3 | 8.3 × 10⁻⁶ | 1.2 × 10⁻⁶ | 1.2 × 10⁻⁵ | 1.1 × 10⁻⁸ |
| 4 | 1.3 × 10⁻⁷ | 1.0 × 10⁻⁸ | 1.0 × 10⁻⁷ | 2.0 × 10⁻¹¹ |

The census-best evidence (m_eff ≈ 2) certifies about 10⁻³ to 10⁻⁴ at N ≈ 190. It never certifies 10⁻⁶. The gap between the product reading and the direct reading (at N = 190, m = 2: 1.4 × 10⁻⁴ against 1.6 × 10⁻² for a single direct zero-failure bound) is the price of the independence assumption, 100×.

## 3. Direct (empirical) certification, N needed [T]
Upper 95 % limit on the set's flow-level FP from k hits among N independent units **not used for selection** (exact Clopper-Pearson). Smallest N:

| target ε | k = 0 | k = 1 | k = 2 | k = 3 |
|---|---|---|---|---|
| 10⁻¹ | 29 | 46 | 61 | 76 |
| 3 × 10⁻² | 99 | 157 | 208 | 257 |
| 10⁻² | **299** | 473 | 628 | 773 |
| 5 × 10⁻³ | 598 | 947 | 1 258 | 1 549 |
| 10⁻³ | 2 995 | | | |
| 10⁻⁶ | 3 × 10⁶ | | | |

The set is tested as one object, so R does not enter the bound; it enters only through whether the set truly produces few hits.
**Audited precision** needs far fewer units: n audited hits with no false match give a precision lower limit of 0.9 at n = 29, 0.95 at 59, 0.99 at 299. [T]

## 4. The alternatives, ranked by how likely they move the count (each with a kill criterion)
Ordering is mine [G]. "Count" means protocols that A cannot write and that reach a stated certification tier.

### Rank 1: (a) empirical certification, plus the audit variant (my addition, e)
- **What it replaces:** the analytic null, the independence assumption and the R union (M-1, M-2, P-3). It keeps the representativeness assumption: the bound holds for the test mixture (N-B), not for deployment.
- **N:** §3. ε = 10⁻² needs 299 independent negative units with no hit, 473 with one. ε = 10⁻³ needs about 3 000. The unit is a family, capture source or service cluster, counted per stratum. Selection and confirmation corpora are disjoint, as before.
- **Why it moves the count [T, G]:** the weak-spec rules of H4 have robust bits of 12.9-16.0. The set at ε = 10⁻² and R ≈ 40 needs about log₂(2 · 40 / 10⁻²) = 13 bits per rule on average. Nano (14.4), Harman (16.0) and TDS (12.9) are at or above it; iSCSI (9.1), OpenFlow (6.7) and NTP (3.0) are not. None of Nano, Harman or TDS has a 7-byte run, so A cannot write them. Prediction: **2-3 C-only protocols** certified empirically at ε = 10⁻², if their cross-hits (the labelled S7COMM messages that matched another protocol's rule with the gates off) do not exceed the bound. That is a prediction, not a result.
- **Headroom oracle on existing data:** the existing negatives (24 TCP and 30 UDP training units) can certify only ε ≈ 0.1 (29 units). So existing data **cannot** test this path; the check is the E1 corpus, extended from 72 to at least 473 units for the 1 % level. Public captures are needed for 300+ units; loopback may supply 100. (The licence ruling is pending; the plan stages ε = 3 × 10⁻² at N = 99-157 first.)
- **Audit variant (e):** certify the **precision of the hits**, not the per-flow FP. Needs labels for matched flows only: 29 audited hits for precision ≥ 0.9, 59 for 0.95. Label source: a loopback or fixture ground truth in the lab; sampled human review in deployment. It sidesteps F-b because the quantity is precision on the deployment distribution, and needs no negatives at all. It does not bound the per-flow FP.
- **Kill:** (i) fewer than 299 independent units achievable for ε = 10⁻² means "inconclusive: data-limited", not a refutation. (ii) With N_V ≥ 473, **zero** C-only protocols pass at ε = 10⁻²: then the empirical route does not move the count either, and the binding constraint is information (F-a, F-d) at that ε. (iii) The bits do not predict the empirical outcome (agreement < 60 % on rules with 8 ≤ bits ≤ 20): then the analytic tiers are uninformative about real FP and should not be used as a gate.

### Rank 2: (b) advisory tier, contract retention and abstention (H-7)
- **What it does:** lets unverified rules run in the shadow channel under a declared evidence class and ε, with authoritative output byte-identical (V14, G-V1), `abstain` never converted to a match, and the tier label carried on every verdict. It does **not** raise the count by itself.
- **Why it ranks second:** it is the operating envelope without which a loop cannot run safely, and it is how empirical evidence **accumulates** in production: each flow the authoritative engine identifies as a known family is a labelled negative (the second set of V15), so shadow rules gather FP evidence on known-family traffic at the scale of the deployment (N in the millions, bound 3/N per source cluster, independent units counted as services or hosts). The unlabelled unknown-path class stays at F-e.
- **Oracle on existing data:** the authoritative-isolation and cap-edge tests already pass for the shadow channel (VARIANT_DESIGN §8); the advisory label and abstention rules need no new traffic.
- **Kill:** any authoritative difference with advisory rules loaded; any ambiguity or budget abstention converted to a match; the label dropped from a verdict.

### Rank 3: (d) family-scoped gating to reduce R
- **What it can and cannot do [T].** Scoping by a predicate that is itself part of the rule's evidence changes nothing: the total bits are the same (the cell's null mass is charged). It lowers θ only by changing the metric: FP **within** the scope (a service, a port, an allow-listed network) instead of per flow, which is a P-1 change through prevalence: ε_allowed rises with the scope's prevalence π_scope. A balanced partition of 90 rules into 9 scopes of 10 lowers θ by about 3.2 bits (log₂ 9); scoping to one rule per scope lowers it by log₂ 90 = 6.5 bits (θ 27.4 → 20.9), which cuts N for m_eff = 2 from 21 593 to about 2 200. That is still beyond reach on its own.
- **Why it matters for a loop:** the natural unit for unknown protocols is a **service** (server endpoint or host cluster). A rule learned for a service and applied only to its flows defines FP and precision inside that scope, and turns the loop into drift and consistency monitoring (H-T-01, H-T-08).
- **Kill:** π_scope cannot be estimated or audited (then no ε relaxation is allowed and the metric stays per flow); or scope assignment (port, host) is spoofable in the deployment threat model and the claim is advisory only.

### Rank 4: (c) variable-offset relation primitives for text protocols
- **What it adds:** typed key-value and TLV atoms ("the token after literal K in turn t equals the token after K′ in turn t′", copied ids at variable offsets). A's DSL has no field-relative constraint (I7), so this is expressiveness beyond A by construction. E0-E: SIP Call-ID and SNMP request-id are the cases.
- **What the census says [M]:** with such echoes counted, **1** protocol (SIP) reaches the bar at θ = 17.6, κ = 1, and **3** (NSDP, SIP, SQL Server Browser) at θ = 11.0, κ = 1; none at κ = 0.5; two of the three have a 7-byte server constant A could use. So (c) matters only together with a weaker ε (rank 1, 2), and adds 1-3 protocols at best.
- **Risk:** common echo classes (IMAP tags, JSON-RPC ids, XMPP ids) are shared across text protocols, so the generic relation carries only a bit or two; the specific key name is what carries bits (an ordinary constant component).
- **Kill:** with (c) at θ = 11.0 and κ = 1, fewer than 5 of 40 protocols are C-only certified; then (c) is an extension for expressiveness only, not a path for count.

## 5. Which of these is a genuine path to a self-evolving loop
**None alone. The coherent one is (a) + (b), with (d)'s service scope as the unit and (e)'s audit as the label source; (c) is an expressiveness extension on top.**
1. **Loop:** discover a cluster in unknown-path flows (triage, T) → propose a rule scoped to its service (learner) → run it in the advisory shadow channel under (b) → accumulate **empirical** evidence on labelled negatives and audited hits (a, e) → **promote by evidence class and a declared ε**, never by a fixed analytic θ → watch drift.
2. **Evidence classes carried on every rule:** `assumed` (analytic only), `verified` (cgate-v2, component independence), `empirical-ε` (direct bound with N and k stated), `audited-P` (precision lower limit with n audited hits). A promotion rule names the class and the ε it needs; no class can be relabelled by an amendment alone (the contract track's protected invariant).
3. **What this does not give up:** Stage 2 stays blocked until its own gates; authoritative verdicts never move on advisory evidence; the 10⁻⁶ target stays available for anything that can meet it (long-constant rules, DCE/RPC family). It is just no longer the only way to be admitted.
4. **What remains fundamental:** F-e. FP on unknown-path flows is not observable in production without a label source, so promotion on that class needs audit or a corpus; and F-b: the bound is 3/N per independent unit, so ε = 10⁻⁶ stays out of reach of any data we can hold.

## 6. Preregistered hypotheses and order
| ID | Statement | Prior [G] | Kill |
|---|---|---|---|
| H-P1 | With N_V ≥ 473 independent units and at most one hit on the whole set, ≥ 2 protocols that A cannot write are certified empirically at ε = 10⁻² (Nano, Harman, TDS class) | 0.4 | zero such protocols at N_V ≥ 473 |
| H-P2 | Robust bits predict the empirical outcome: agreement ≥ 70 % on rules with 8 ≤ bits ≤ 20 | 0.55 | < 60 % |
| H-P3 | Advisory tier with rules loaded: zero authoritative difference, no abstention converted to a match, label always present | 0.9 | any violation |
| H-P4 | Audited precision ≥ 0.9 (29 hits, zero false) is reachable for ≥ 2 rules in the lab | 0.5 | the label source is not available |
| H-P5 | Variable-offset relation atoms at θ = 11, κ = 1 give ≥ 5 of 40 C-only certified | 0.2 | < 5 |
| H-P6 | Service-scoped precision: π_scope is measurable for ≥ 5 services | 0.3 | not measurable |

**Order:** (1) Lee decides the policy question Q-15 (what ε and what prevalence the advisory tier assumes); no experiment replaces that decision. (2) Engineer: the advisory-tier contract tests (H-P3), no new data. (3) Engineer and falsifier: extend the E1 corpus plan to N_V ≥ 99-157 (ε = 3 × 10⁻²) first, then 473 (ε = 10⁻²) when public captures are allowed; the falsifier holds V. (4) Falsifier: the audit sampling protocol (H-P4) in the lab. (5) (d) and (c) only after H-P1 survives. A held-out look needs the falsifier's new commitment as before.

## 7. What this note does not claim
That ε = 10⁻² is the right target: that is Lee's decision (Q-15) and depends on prevalence and cost. That Nano, Harman and TDS will pass: H-P1 is a prediction at prior 0.4. That an empirical bound is deployment-safe: it holds for the test mixture, and unknown-path negatives remain unobservable (F-e). That the product reading was wrong: it is a valid conditional statement that the specs do not satisfy.

## 8. Addendum: falsifier's S6 and H6 results folded in (eb67cad, PR #12 branch)

Measured by the falsifier [M]: public captures give 91 TCP and 88 UDP independent cluster units. Verified rules go 0 → 10 → 11 → 11 as N goes 20 → 91, and every verified rule is A-expressible, so the C-only count stays 0. E0's proxy ignored field and length components; ROP and WINREG verify at N = 40.

1. **Census correction.** My "best m_eff ≈ 2" and the E0-E 0 of 40 are lower bounds on verifiability, because the proxy undercounts field and length components. Census work must use `specc` semantics. The C-only count of 0 at N = 91 is the falsifier's measurement and stands; the structure-limited reading of E0 is weakened, not refuted.
2. **Option (a), empirical certification, at N = 91.** Direct certification with zero hits at 95 % gives ε ≤ 3/N ≈ 3.3·10⁻² [T]. ε = 10⁻² needs about 299 units, so it is not reachable with S6. My §4 prediction (2–3 C-only protocols at ε = 10⁻²) is therefore **not testable at N = 91**; the testable version is ε = 3·10⁻². The bits at ε = 3·10⁻² are about 1.5 fewer per rule than at 10⁻², so the prediction must be recomputed with `specc` bits before any claim. Prior for "at least 1 C-only protocol admitted at ε = 3·10⁻²" stays at or below 0.3 [G]. Kill criterion K-a1 is unchanged: if none at ε = 3·10⁻² with N ≈ 90, (a) does not rescue the C-over-A claim at this data size.
3. **Variant E and audit labels.** The falsifier's finding is that the dependence test has no power on the decisive rare joint events (a rare joint event has expected count below 1 at N ≈ 90). So variant E's measured-dependence replacement of independence is **not available as a certificate**; E can be an advisory feature only. Loopback traffic should be used to supply sessions for E's evidence, not to raise N. This lowers the ranking of E as an audit mechanism: (a) rests on direct counts, not on dependence tests.
4. **Ranking effect.** (b) advisory tier, retention and abstention rises relative to (a) at current N, because it needs no certificate that data cannot supply; (a) stays first only as a measurement of what N it needs. Revised order for the next step: (a) as the N-scaling measurement with `specc` census, then (b) as the shippable path.
5. **New hypothesis H-P7 (proposed).** With S6 and `specc` semantics, at ε = 3·10⁻² (0 hits, 95 %), count protocols with a C-only rule that passes. Report, no threshold; kill criterion K-a1.
