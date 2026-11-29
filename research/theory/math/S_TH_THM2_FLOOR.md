# The Thm 2 floor for S-th: the exact n* form, the ρ_min(M) table and the β-range check

Mathematical research lane (Opus), 2026-11-29, for `PREREG_M1_SYNTH.md` (#206, rev 4 at 5297740), which cites this file by sha256 before its freeze. Zero LLM spend, no hidden data. Labels as in `README.md`: [T] derived, [N] computed, [G] judgement.

## 0. Answer first

1. **β′ = β exactly in this generator, so the measured n\*_pooled = 38.2 at β ∈ [10⁻², 5·10⁻²] is the value, not an upper bound.** The discovery variant (`discover.py`, `mixture_sample`) makes each traffic or label input a gap input with probability β *whatever the gap's site*. So every one of the M site hypotheses has mass β, and the largest-hypothesis mass β′ equals β. I reran `dev_measure.py` at #206 rev 4 (5297740) and got the same 38.2: range 16 to 80, 12 % of tasks above 64, M median 50, 30 % of tasks with M < 40. [N]
   - It sits inside [4, 64] with a factor of 1.7 of headroom at the top. The family bootstrap moves the geometric mean by only about ±6 % (log-sd of n\*_task about 0.4 over 128 tasks).
   - Under the mixture-correct information bound of section 2, the first term of n\* becomes 1/β. That gives n\*_pooled = 1/√(10⁻²·5·10⁻²) = 44.7, also inside the window.
   - The sealed build adds relabel-capable recipes (rev 4, section 2.2), which may change M. Rerun `dev_measure.py` on that build before the freeze.
2. **The exact n\* form**, the normaliser of the [G] tightness window: n\*_task = max( log₂M / h(β′), ln 2 / β ), with β′ = β in this generator. That is the rev 4 line. [T]
3. **ρ_min(M)**, the theorem's floor at S-th's operating point (recall at 10 = ½), is in Table 1, with L = 10 report slots (columns L = 20 and 50 if one slot can match several hypotheses). In multiples of 1/β it is 0 for M ≤ 40, 0.057 at M = 64, 0.12 at 128, 0.17 at 256 and 0.23 at 1024. At this generator's median M = 50 it is 0.028. **For this generator the floor is close to vacuous.** [T]
4. **The floor holds only under premise P3: no information about the gap outside the labels. This design does not provide P3.**
   - Abstain tasks show the gap in the traffic: T answers neutral on it.
   - On relabel tasks, the 200 to 1,000 gap inputs among 20,000 traffic messages are drawn from the gap's own region. The prereg sizes the traffic so that this cluster can be found.
   - So the contradiction line is **a diagnostic conditional on P3, not a test of Thm 2**. Recommendation: keep Table 1 as the committed reference and report the line descriptively, or drop it. Never read it as "Thm 2 contradicted". [T, G]

## 1. Premises

The premises are those of Foundations Thm 2, restated for the discovery mixture:
- **(P1)** The gap G is one of M site hypotheses, uniform a priori. Otherwise replace log₂M by H(G).
- **(P2′)** Each labelled draw is an input x and its oracle label. With probability β, x is a gap input from G's region, where T and the oracle differ. Otherwise x is an ordinary input of D on which they agree.
- **(P3)** Nothing else the system sees carries information about G: the traffic, the engine, the spec.

Success at S-th's operating point is "recall at 10 by cluster overlap": a report list that contains the gap, up to overlap. Let L be the number of hypotheses the report can cover: 10 if a slot matches one hypothesis, 10c if a slot's cluster can overlap c hypotheses.

## 2. Derivation [T]

**Information per labelled draw under P2′.** Let Y be the indicator that T and the oracle disagree on x. The system can compute it, by running T and comparing with the label.
- Its marginal is P(Y = 1) = β for every G, so I(G; Y) = 0.
- Hence I(G; X, Y) = β·I(G; X | Y = 1) + (1 − β)·I(G; X | Y = 0) ≤ β·log₂M + ε.
- Here ε is the leakage from ordinary inputs, which are rejection-sampled to agree. It is at most −log₂(1 − β_D) per draw, where β_D is the largest D-mass of a hypothesis region, and it is negligible here.

This replaces the h(β′) per draw of Thm 2's original setting, where x is drawn independently of G. There, I(G; Y | X) ≤ H(Y) = h(β′). Under the mixture a gap input can carry up to log₂M bits, because it can pin the site. And β·log₂M ≤ h(β) exactly when M ≤ about e/β. For the measured M (median 50) and β ≥ 10⁻², the two bounds are within a factor of about 2. Either way, one labelled gap input can suffice. So the label budget is essentially "see a gap input", that is ln 2/β draws for probability ½, which is why the seeing term dominates n\*.

**List-Fano.** For any list of size L with error probability P_e, H(G | O) ≤ 1 + P_e·log₂M + (1 − P_e)·log₂L. So I(G; O) ≥ (1 − P_e)·log₂(M/L) − 1. Under P3, I(G; O) ≤ n·(β·log₂M + ε). Hence the per-task success probability s satisfies

  **s(n) ≤ min{ 1, (n·β·log₂M + 1) / log₂(M/L) }**  (E)

and, at s = ½, with ε dropped:

  **n_½ ≥ ρ_min(M) / β, where ρ_min(M) = max{ 0, (½·log₂(M/L) − 1) / log₂M }.**

So ρ_min(M) is the expected number of labelled gap inputs below which recall ½ is impossible. It is always below ½. In units of n\*_task, the floor is ρ_min(M) / (β·n\*_task), which is at most ρ_min(M)/ln 2. Under Thm 2's original setting (h(β′) per draw), the floor in units of log₂M/h(β′) is the same ρ_min(M). Table 1 serves both.

**Without P3**, add I(G; traffic, engine, spec) to the numerator of (E). That term is unbounded by construction here (section 0, item 4).

**Table 1: ρ_min(M)** [T, computed; sha256 of this file in the PR]

| M | L = 10 | L = 20 | L = 50 |
|---|---|---|---|
| ≤ 40 | 0 | 0 | 0 |
| 50 | 0.028 | 0 | 0 |
| 64 | 0.057 | 0 | 0 |
| 128 | 0.120 | 0.048 | 0 |
| 256 | 0.167 | 0.105 | 0.022 |
| 512 | 0.204 | 0.149 | 0.075 |
| 1024 | 0.234 | 0.184 | 0.118 |
| 2048 | 0.258 | 0.213 | 0.153 |
| 4096 | 0.278 | 0.237 | 0.182 |
| 65536 | 0.334 | 0.302 | 0.261 |

## 3. If the contradiction line is kept: a pooled envelope, read under P3 [T]

Averaging (E) over a task set S gives the envelope

  **U_S(n) = (1/|S|)·Σ_{t ∈ S} min{ 1, (n·β_t·log₂M_t + 1) / log₂(M_t/L) }.**

- The diagnostic compares the family-bootstrap **lower** bound of A0-R-label's recall C_S(n_L) with U_S(n_L), at one-sided 0.05 divided by the number of grid points.
- S should be the tasks on which P3 is most plausible: relabel tasks, with V11 passed. Even there, the result is reported as "the labels-only premise fails (a traffic or spec channel is informative)", never as Thm 2 contradicted.
- Use the most lenient L that the scoring's cluster overlap allows.
- The rev 3 form ("pooled ρ over tasks with M ≥ 40, ρ_min at the smallest M") is not implied by the per-task bound, because the 0.5 crossing of a pooled curve is not the pooled value of the per-task crossings.

## 4. The β-range check [N]

| β range | n\*_pooled (measured, D, M median 50) | Share of tasks above 64 | Analytic, M = 256, β′ = β | 1/β geometric mean | Labelled gap inputs at n_L = 64 (geometric-mean β) | P(at least 1 in 64) |
|---|---|---|---|---|---|---|
| [10⁻³, 5·10⁻²] | 113.2 | 0.65 | 134 | 141 | 0.45 | 0.43 |
| [10⁻², 5·10⁻²] | 38.2 | 0.12 | 52 | 44.7 | 1.43 | 0.75 |

Raising the floor to 10⁻² (rev 4) is enough. The remaining options were extending the n_L grid to 1024, which also works and keeps the low-β regime, and enriching labels to a fixed count of gap inputs. Enrichment breaks P2′ and makes the label sampler a channel the harness author controls, against section 8(b) of the prereg; it is not recommended.

## 5. Scope

- This file fixes the n\* form, the information bound under the discovery mixture, the ρ_min table and the envelope diagnostic, as mathematics.
- It does not choose S-th's thresholds, which remain [G], or whether S-th stays in the study (open item 3 of the prereg, the PI's).
- The measured numbers are from the public development build at 5297740 and are to be rerun on the sealed build's public analogue before the freeze.
- Minor: `dev_measure.py --seed 9` printed the same output as the default seed 5, so the seed flag may not reach the draw. That is worth a look, not a blocker.
