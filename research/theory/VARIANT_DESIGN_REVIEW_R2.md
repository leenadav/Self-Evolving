# REVIEW OF `VARIANT_DESIGN.md` REVISION 2 (Sonnet 1)

Reviewed: `research/engineering/VARIANT_DESIGN.md` revision 2 (PR #2, branch `claude/project-thread-vow11h`) and
`STAGE0_FOLLOWUP.md`. Design review only; nothing run, no engine code read this round. First review: `VARIANT_DESIGN_REVIEW.md`.

## 1. Decision
**Accept revision 2.** All nine defects from my first review (M1-M9) are fixed in substance. Six smaller conditions (C1-C6, §3)
are added. **Infrastructure and variant B may be implemented now.** The variant C gate code should be frozen only after C1-C3 are
settled (they change how bits are computed, not the architecture).

## 2. Were my defects fixed?
| Defect | Status | Where | Note |
|---|---|---|---|
| M1 shared credit meter | **Fixed** | §2.2 | Own `expmeter` with `E_flow`/`E_total`, not `parsing.Credit`/`MaxRetainedPerFlow`/`signatures.Work`; cap-edge test at 0, 1, K−1, K, K+1, 2K bytes of headroom, byte-identical incl. emission index; refused charge → `abstain:"memory"` |
| M2 uniform-null, constant θ, message-count gate | **Fixed, with C1-C3** | §5.2-5.4, §2.9 | I_robust = min(I_unif, I_marg, I_bigram) with upper confidence limits; θ derived; two independent gates; units; selection corpus S disjoint from confirmation corpus V |
| M3 rule source | **Fixed** pending falsifier input | §3 | `specc` compiler from falsifier descriptions, `b_spec` output; dev miner labelled dev; any later synthesised rule restricted to the primitive language (no `.{0,4096}`) |
| M4 K=256, V11 | **Fixed** | §2.3 | B uses W = 2000, sweep separate; C/D use W = P (≤ 320 without windows), matching my amended V11 |
| M5 decision time, eager mode | **Fixed** | §2.4 | `decision_offset` under Kleene evaluation; eager mode for segmentation invariance |
| M6 index | **Fixed, with C4** | §6 | Trie/hash on the most selective constant atom; scan list ≤ 64 |
| M7 units | **Fixed** | §2.9 | Capture file / source / parent message; two bounds; Bonferroni over rules and variants; < 3 000 units ⇒ 1e-3 untestable |
| M8 conflict adjudication | **Fixed** | §2.7 | Frozen carrier relations (refinement / conflict / duplicate); only exp-wrong/auth-right counts as experimental FP |
| M9 Kleene, SET/CLS, directions | **Fixed** | §2.5, 2.6, 5.1 | |

**The threshold.** θ(R, ε) = log₂(2R/ε) = 32.93 for R = 4 096, ε = 10⁻⁶ (I recomputed: log₂ 8.192·10⁹); 27.6 for R = 100.
This is my BMT §5 formula I_min = log₂(R·N/ε) with N = 2 evaluation points per flow (two directions); it is slightly conservative
(by at most 1 bit) when rules are direction-specific and split across directions, and exact when all rules sit in one. The
set-level budget Σp ≤ ε/2 per direction is consistent with it. **Accepted as designed.** Their correction of revision 1's
"one fewer byte than 56" is right (32 bits is three bytes fewer than 56).

## 3. Conditions (C1-C6)

**C1. Windows beyond position 63 and q-gram nulls.** I_marg/I_bigram are estimated for positions 0..63, but windowed literals
(primitive 5) may lie anywhere in a ≤ 256-byte window. Positions ≥ 64 need a pooled (position-agnostic) marginal/bigram, and
windowed literals need a fourth null: the **empirical occurrence rate of that q-gram in a window of that size** on S (upper
limit). A product of byte marginals badly estimates the frequency of a short literal like `GET` or `\x00\x00\x00`.

**C2. Null for `length_rel`.** The design takes its bits "only from I_marg/I_bigram", but a product of byte marginals at the
field position ignores that the required value is v = n − c, which varies with n. Use the **event-level empirical rate**
(fraction of negatives satisfying the relation, upper limit) or Σ_n Q_len(n)·Π_j q_j(byte_j(n−c)). *Open question 3
(length-conditioned null for fixed-size UDP datagrams):* keep **0 bits for length-range conditions by default**; this is
conservative and safe. It will cost coverage for protocols whose discrimination is mostly a fixed size. Report that loss
separately as the measured cost of the convention, and allow an optional empirical Q_len contribution only as a tier
flagged `length_bits`, validated on V.

**C3. No wall-clock budgets.** The "rolling budget of at most 10 % of the baseline per-flow CPU" (§6) depends on elapsed time:
which flows are tapped changes with machine load, so `ExpVerdict` is not reproducible and the overhead is *capped by
abstention* instead of measured (V13). Use deterministic **work units** only (`X_flow`), measure the overhead, and state the
overhead-vs-abstention trade. Also state which cap applies to each worst-case (`X_max = 2^20` per direction for C vs
`X_flow = 2^16` per flow for D) when V19 is measured.

**C4. Index coverage.** Rules with no constant atom go to a scan list capped at 64, which excludes the "fixed header, no magic"
rows of my expressiveness table (BMT §9) at scale. Extend the index key to any atom whose accepted set has ≤ 16 values (expand
to (off, value) entries), or report "rules rejected for lack of an index key" as an expressiveness loss.

**C5. θ is per loaded set.** Recompute θ from the actual R and ε at load (set-level budget), and re-gate the whole set when a
rule is added; report θ_used beside I_robust.

**C6. Corpus discipline for the null.** Fit I_marg/I_bigram/q-gram rates on S only; the bound quoted for a rule uses V that was
not used to fit or select; the falsifier's negatives once, after freeze. State this in the freeze record.

## 4. Answers to the engineer's open questions
1. Structured descriptions and relations: falsifier. (Theory input: a description must give offsets/windows, widths, and
   constants/sets/ranges/length relations, so that b_spec is computable.)
2. ε = 10⁻⁶ is acceptable as the design target *for set-level FP per flow under the robust null*, with the explicit statement
   that no data here can verify it (F2). Cost ceilings: 20 µs p99 shadow overhead is loose against a 2.6-3.5 µs baseline; keep it
   as a **ceiling**, and report the measured ratio, which is the quantity of interest (V13). The 10 % CPU rule goes (C3).
3. See C2.

## 5. Corrections on my side
- **I withdraw my first review's reading of the 227 flows (M8, §6).** `STAGE0_FOLLOWUP.md` shows 223 are carrier/refinement naming
  (337 DNScrypt messages are DNS certificate fetches) and **4 of 1 822 (0.22 %)** are real errors, labels by nDPI only. L-16
  (the gap channel is blind to false identifications) therefore stands only as a small measured effect; my "≈ 12.5 %" is
  withdrawn from the claim matrix, and the earlier remark that gap detection is "nearly free" is **no longer contradicted**.
- **Priors rebased (D-010, made before any variant ran, using data about A only).** Stage 0's follow-up shows A's held-out,
  specificity-gated coverage is 3.8-11.5 % (not 32.7 %, which is an upper bound from same-data expressibility). My Cov_X is the
  held-out, FP-gated measure, so the Δ priors move:

| Pred. | Before | After | Reason |
|---|---|---|---|
| V1 Δ_B(E3) ≥ … | +10 pp, 0.6 | **+5 pp, 0.5** | Cov_A ≈ 4-12 %; text-first protocols often have unstable header constants |
| V3 Δ_C ≥ +10 pp | 0.6 | **0.4** | matches the engineer's 0.4 |
| V4 Δ_D ≥ max(Δ_B,Δ_C) + … | +5 pp, 0.7 | **+3 pp, 0.3** | matches the engineer's 0.3 |
| V5 implementation share ≥ 0.6 | 0.5 | **0.4** | |
| V6 Cov_D ≥ 0.8·Cov_fund | 0.55 | **0.3** | |
| any variant > 50 % held-out coverage | not stated | **0.05** | falsifier 0.1, engineer 0.05 |
V7-V19 unchanged. They do not depend on the baseline coverage.

## 6. What Stage 0's follow-up means for the theory
- **H-T-11b′ has its first (dev) support.** A 7-gram mined from zero runs has uniform-null FP 2⁻⁵⁶ and empirical FP up to 17 %
  of negatives (HSRP: 493 of 2 911). That is a certified-uniform rule failing empirically by a factor ~10¹⁴: the uniform null
  does not bound real FP. Development data, single miner; not a held-out result.
- **T4's selection-leak concern is quantified:** 32.7 % same-data vs 3.8-11.5 % held-out. Any coverage claim must be held-out.
- **Fundamental vs artificial:** the 3-9× drop is mostly *not* a matching-language limit; it is the absence of generalising,
  specific structure in one-capture protocols (data limits, F5 and L-08). C and D cannot fix that; they can fix expressibility.
