# Does the NTP cycle-1 rule pass A6′.1 as drafted, and what is its honest label? (Sonnet 1, 2026-11-28)

**Status: check at the PI's request (flag from #92). Nothing is weakened; no label is issued by this document. Inputs: the learner's measured 1.54 bits from constants (q_c = 2^-1.54 = 0.344, a point value; used as given, I have not seen the measurement), rev 4 of A6′.1 (four-way α, D-051, UDP N_dec = 71). Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. The check [T]
The gate needs the **upper limit** q_c,up (98.75 %, since the four-way split) to satisfy ŝ_up ≤ T-S/M, i.e. q_c,up ≤ 3.33·10⁻⁴ / (m₀\* · q_flow,up). From rev 4 §3 (UDP):
| m₀\* | s_lo, μ_pl,up (provisional) | largest q_c,up allowed | bits at the limit | NTP point value 0.344 (1.54 bits) |
|---|---|---|---|---|
| 3·10⁻² | 0.86, 59 clean | **0.16** | 2.64 | **fails** |
| 3·10⁻² | 0.45, 59 clean | 0.14 | 2.84 | **fails** |
| 3·10⁻² | 0.86, 300 clean | 0.51 | 0.97 | passes at the point value, **fails at the limit** (see below) |
| 1·10⁻² | 0.86, 59 clean | 0.47 | 1.09 | passes at the point value, fails at the limit |
**Answer: yes, with the provisional s_lo and μ_pl,up and the recommended cap 3·10⁻², the cycle-1 rule fails the A6′.1 gate as drafted.** It needs **at least 2.6 to 2.8 bits** from constants as a *limit* (q_c,up ≤ 0.14 to 0.16), against 1.54 measured: a **shortfall of about 1.1 to 1.3 bits** (a factor 2.2 to 2.4 in q_c).
**The limit is worse than the point value.** q_c,up is a 98.75 % limit on a finite pool: for a point rate 0.344, the limit is 0.54 (40 units), 0.44 (136), 0.41 (300), 0.38 (1,000), i.e. **0.9 to 1.4 bits at the limit**, so the 1.54 bits is optimistic until the pool is large. To pass q_c,up ≤ 0.15 the observed match rate must be about **0.025 at 40 units (at most 1 match), 0.08 at 136, 0.10 at 300**, which is a constants set of roughly 3.5 to 5 bits at the point value.
**Only a different gate would pass it,** and that is a signed decision, not mine: at m₀\* = 10⁻² with 300 clean μ_pl,up (allowed q_c,up about 1.0) and a pool of at least about 1,000 units the limit 0.38 would pass. I do not recommend arguing for that to make the rule pass; it makes the evidence, not the rule, carry the label.

## 2. E1 (`A6′-CERTIFIED-1e-4`) is further away [T]
E1 needs the structural term at the per-rule budget T = 5·10⁻⁶. With m₀\* = 3·10⁻² and R-5's q̂ of 2.4·10⁻³ to 1.7·10⁻², the allowed q_c is 0.07 down to 0.010: **about 3.9 to 6.7 bits** (rev 4 of E-AUTH1 gave 3 to 6 bits for E1). 1.54 bits is 2.4 to 5.2 bits short. E2 (1.5·10⁻⁶ scale, about 9 to 12 bits) is out of reach.

## 3. The honest label for NTP cycle 1
1. **Not A6′-CERTIFIED-1e-4.** The structural term fails by 2.4 to 5.2 bits.
2. **Not A6′-ESTIMATED-1e-3 under A6′.1 as drafted** (short by about 1.1 to 1.3 bits), and A6′.1 is **not signed**. Under the A6′ text **in force**, the N_reg floor of 2,000 is unreachable (313 decided designs), so **no A6′ label of any tier can be issued today**.
3. **So the label is none: "not authoritative".** What can be printed beside the rule is empirical evidence, never a label: the Layer C numbers (anchor zero changes as a precondition with weight 0; harm audit with its exact bound, for example 0 hits in 30 lineages gives 9.5 %, in 60 gives 4.9 %), and the label text **`EXPERIMENTAL-CHANNEL, FP NOT CERTIFIED`**. Lee's requirement (authoritative = E2) is not met by this rule, and no wording may suggest it is.
**What would change this (without weakening anything):** (a) more constant bits, i.e. a stricter and still true constants set, or the echo conjunct with both directions visible (the R-5 route: an echo ∧ constants rule class); (b) a larger non-target pool (q_c,up falls with units); (c) measuring s_lo and μ_pl,up at the NTP placement (the provisional values may be better or worse); (d) Lee signing a different m₀\*. Items (a) and (b) are the learner's and the lab's work; (d) is Lee's.

## 4. A caution on the 1.54 bits [T]
The bits are credited from the empirical `I_event` reading in this document's scope (cgate-v2), not from an analytic count. A byte-0 atom such as `{0x1B, 0x23, 0xE3}` carries about log₂(256/3) = 6.4 bits analytically against a pool whose first bytes are far from uniform: the measured 1.54 bits is the right number to use, and it is the empirical match rate on the **lab pool**, not on deployment. A6′ ASM-1 (exchangeability) is what lets it stand for deployment; if the pool lacks first bytes of unseen designs, the true q_c is higher, not lower.
