# M13: E-CUM placebo contrasts, power and what the primary measures (30 Nov 2026, for the PI and the CF)

Inputs, both development only:
- **Baselines placebo, through production code:** TRUE +0.54 bits, SHUFFLED +0.24 bits, so SELF − SHUFFLED is about 0.30 bits.
- **IE demo chain, 6 × 4, cycle 3, geometric-mean cost:** FRESH 2152, SELF 293, SHUFFLED 293, IRRELEVANT 199.
  - log₂ SELF/FRESH = −2.88 bits;
  - SELF − SHUFFLED = 0;
  - SELF − IRRELEVANT = **+0.56** (IRRELEVANT is cheaper).

Arithmetic: `research/experiments/e_cum/e_cum_power.py`, normal approximation, one-sided 95 %.

## 1. Power [T]

**SELF against SHUFFLED, true Δ = 0.30 bits:**

| σ (bits) | DE | power, N = 64 | power, N = 128 | N for 0.8 |
|---|---|---|---|---|
| 0.75 | 1 / 2 | 0.94 / 0.73 | 1.00 / 0.94 | 39 / 78 |
| 1.0 | 1 / 2 | 0.77 / 0.52 | 0.96 / 0.77 | 69 / 138 |
| 1.5 | 1 / 2 | 0.48 / 0.30 | 0.73 / 0.48 | 155 / 310 |
| 2.0 | 1 / 2 | 0.33 / 0.21 | 0.52 / 0.33 | 275 / 550 |

For comparison:
- SELF against FRESH at 0.54 bits: N = 64 gives 0.65 to 1.00 over the same grid.
- SHUFFLED against FRESH at 0.24 bits: 0.23 to 0.82.
- At the IE demo's sizes (2.9 bits), SELF against FRESH passes the material line almost surely. **The primary as frozen would be supported by base rates alone.**

Supply: 250 in-space tasks at K = 4 allow about n = 62 per cycle, so about **124 late tasks**. That is the most the
placebo contrast can get. At σ ≤ 1 bit it is adequate (0.77 to 1.00). At σ = 1.5 it is not (0.48 to 0.73). The pilot's σ
of the **SELF − SHUFFLED** difference decides, not the σ of SELF − FRESH. The two arms share the interleave and the
store size, so that σ may well be smaller.

SELF against IRRELEVANT: the IE demo's sign is **wrong for chain-specific knowledge** (−0.56 bits). On that evidence, a
one-sided "SELF cheaper than IRRELEVANT" reading would come out falsified or inconclusive, not supported.

## 2. What to make primary [G]

SHUFFLED is already the marginals-matched placebo. It keeps SELF's counts and permutes applicability. But its
marginals were **acquired by the system from its own accepts**. A SHUFFLED gain is therefore cumulative
self-acquired knowledge of a generic kind (base rates), not "no knowledge". The honest split is:
- **generic cumulative knowledge:** SHUFFLED against FRESH, and the base-rate part of SELF;
- **relational cumulative knowledge:** SELF against SHUFFLED.

Recommendation: **fixed-sequence (hierarchical) testing, with no alpha split.**
- **H-CUM-1:** SELF < FRESH, as frozen now. Its claim reads "self-acquired knowledge lowers cost". The report must
  say it can be base rates.
- **H-CUM-2**, read only if H-CUM-1 is supported, at the same one-sided 95 %: SELF < SHUFFLED. The claim
  "the gain depends on *what* was learned (relational content)" needs both.

Fixed-sequence testing keeps the family-wise error at α (Maurer, Hothorn and Lehmacher 1995; the standard
gatekeeping result), so nothing is lost on H-CUM-1. Promoting S2 to H-CUM-2 changes what may be claimed, so the
PI and then Lee decide. **Do not** replace FRESH with SHUFFLED as the only comparator: that would throw away a real
result (generic cumulative knowledge) the study can detect.

**Pre-freeze change to section 10 (representation selection):** select the representation in the M3 pilot by
**SELF − SHUFFLED**, not by SELF − FRESH. Selecting on SELF − FRESH picks whatever encodes base rates best, and
H-CUM-2 then has nothing to find.

## 3. Representations 2 and 3 [G, with T evidence]

The case for them gets stronger, but in a narrower form. Relational content is the only thing marginals cannot fake,
so only a relational representation can give H-CUM-2 room. On T, though, the demo evidence of M12 §4 says the
relational knowledge that transfers is **cross-task**, not chain history:
- earlier stages of the task's own chain give 0 covers, raw or repaired;
- primitives shared across unrelated chains close 13 of 68 gaps, and a cross-task count prior saves 3.36 bits.

This matches the IE demo's IRRELEVANT ≤ SELF. Two consequences:
1. A relational representation should encode **primitives with their applicability** (which helper or atom, attached
   where). For it, SHUFFLED must permute the applicability and keep the primitive counts.
2. **Prediction on record [P]:** on T, SELF − IRRELEVANT ≈ 0, and the content-specific part of SELF − SHUFFLED will
   come from cross-task primitives, if anywhere. If the chain assembly shares primitives across cycles (section 2: "every task
   of cycle j > 1 shares at least one declared primitive with an earlier cycle"), that is where H-CUM-2 has room.
   Otherwise H-CUM-2 is expected to be null.

## 4. Requests
- The baselines author's marginal/joint split on the second chain: send σ of the paired SELF − SHUFFLED difference
  and the per-family DE, and this table is redone with them.
- The IE: report SELF − SHUFFLED per cycle (1 to 4), to see whether the relational part grows with the store or stays at 0.

## 5. H-CUM-2's lines (PI request, after the CF cleared M13) [T, G]

**Falsification line: ℓ = m/2 = ½ log₂ 0.7 = −0.257 bits**, that is SELF ≤ 0.837 × SHUFFLED in geometric-mean cost.
The reason: "content-specific" is a claim that the relational part carries at least half of the material gain, on
H-CUM-1's own log scale. ℓ is derived from the frozen m, not from any demo number. It also sits far below what
relational knowledge gives where it applies: M12 §4 measured 3.36 bits for a cross-task count prior at the
operator level. A smaller line makes the falsified reading too weak to use (below).

Power with N = 124 late tasks, one-sided 95 %, using e_cum_power.py:

| σ | DE | falsified at true 0, ℓ = −0.257 | ℓ = −0.152 (CF's −0.15) | ℓ = −0.322 | supported (UB < 0) at true −0.30 | falsely falsified at true −0.30, ℓ = −0.257 |
|---|---|---|---|---|---|---|
| 1.0 | 1 | **0.89** | 0.52 | 0.97 | 0.96 | 0.017 |
| 1.0 | 2 | **0.65** | 0.33 | 0.81 | 0.76 | 0.024 |
| 1.5 | 1 | **0.60** | 0.30 | 0.77 | 0.72 | 0.025 |
| 1.5 | 2 | **0.38** | 0.20 | 0.52 | 0.47 | 0.031 |

- At −0.15, a true null is falsified with probability only 0.20 to 0.52. It would be read as inconclusive most of the
  time, which is the ACQ-1 failure mode. At −0.257 that probability is 0.38 to 0.89, and a true 0.30-bit effect is
  falsified with probability under 0.04.
- **Material line: none separate.** At a true 0.30 bits, P(UB ≤ ℓ) is only 0.08 to 0.12. A material reading would
  almost never be reached, and its absence would invite a misreading. Proposed four-way reading:
  - **supported:** UB < 0;
  - **real but below the line:** UB < 0 and LB > ℓ;
  - **falsified (no meaningful content-specific gain):** LB > ℓ and UB ≥ 0;
  - **inconclusive** otherwise.
- **The IE's demo, per cycle:** SELF − SHUFFLED = 0 / +0.008 / 0 / 0, with 7 informative tasks and at most 7
  store entries. It is consistent with M13's prediction and too thin to size anything. ℓ is not fitted to it.
