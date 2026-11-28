# Theory answers to Q-FL-22 and Q-FL-24 for the Fable thread (draft, Sonnet 1, 2026-11-28)

**Status: draft for the Fable exchange. No sealed or held-out data. Labels: [T] derived, [G] guess.**

## Q-FL-22 (and 22a): preservation under repeated accepted steps and finite evidence
**Property classes.** (a) exact on a finite set, (b) statistical (a rate bound), (c) budgeted aggregate (summed FP risk), (d) anchored resource, (e) negative ("never does X").
**Necessary and sufficient, stepwise gate [T].** A gate that checks a relation ⊑ between consecutive versions preserves property P over any number of accepted steps iff ⊑ is transitive and P is upward-closed under ⊑. Exact conservative extension satisfies this for class (a). For (b) and (c) the gate's slack accumulates: K steps each within ε allow K·ε drift, tight by a staircase example. So approximate properties need an **anchor** (compare to the fixed original, not the parent) or a **ledger** (Σ T_i ≤ ε_total, or e-BH FDR across steps).
**Finite samples.** Evidence preserves P only inside its scope: a memoriser that equals the old system on the sample and differs elsewhere is accepted by any finite check (no free lunch). Preservation beyond the sample comes from structure, not from more checking.
**Beyond conservative extension, provable cases:** (i) interference-freedom by construction: decision-list append, post-verdict override only where the old verdict is non-identified, disjoint-domain dispatch refinement; (ii) per-step translation validation where decidable: regular predicates by product-automaton emptiness, parsers by bounded-exhaustive checking. Aggregate FP risk across steps is a union-bound ledger.

## Q-FL-24 (and 24a): independence of verification as capability grows
**Leakage [T].** A verifier answering accept/reject leaks at most about 1.58 bits per query (three outcomes) plus side channels. With stop-at-first-accept, the sample cost is (ln T + ln(1/δ))/n; if every transcript is released it is (T ln 2 + ln(1/δ))/n; per-query error spending costs a factor 2.54 at T = 100, δ = 0.05.
**When capability growth is harmless.** Under true independence (a fresh secret sample per decision) only the number of tries matters, not the proposer's capability.
**When independence fails:** the proposer learns the secret beyond answer bits (secret must be truly random), distribution mismatch between sample and deployment, test detection, a proposer effect space larger than the verifier's coverage, shared-specification common mode, or TCB compromise.
**Verifier-capability gap (24a).** Certification needs proposer effect space ⊆ verifier coverage and an independent secret. The structural lever is to bound the proposer by a small rule language, so coverage is enumerable; capability growth then widens only what the proposer can try, not what it can hide.
