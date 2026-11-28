# THEORETICAL LIMITATIONS (Sonnet 1, Phase A)

What the theory cannot do, what it does not claim, and which results are fragile. IDs `L-nn`. No formal guarantee in
this repository is claimed beyond the lemmas of MATHEMATICAL_FORMULATION.md with their stated conditions.

| ID | Limitation | Source | Consequence |
|---|---|---|---|
| L-01 | **Passive identification is not generally possible.** Identification in the limit from positive data is impossible for rich language classes (Gold 1967). Our class is finite and restricted, so learning is possible *within it*, but no claim of "reconstructing an unknown protocol" holds outside the class. | Gold 1967; A-04 | The system proposes models in 𝓜 only; a protocol outside 𝓜 yields no model or a misleading one. |
| L-02 | **Optimality is out of reach.** Minimal consistent DFA is NP-hard, hard to approximate; MDL's ideal (Kolmogorov) score is uncomputable. | Gold 1978; Pitt–Warmuth 1993; Li–Vitányi | Only heuristic search and *relative* comparisons under one explicit code (A-05). "MDL-optimal" never means globally optimal. |
| L-03 | **Encryption and compression erase content.** Post-envelope bytes are indistinguishable from uniform (A-07). Only cleartext framing (record headers, handshake fields, length fields, magic) is learnable. | A-07 | Specificity is capped by envelope bits (H-T-05). Protocols with <16 bits of cleartext structure are not safely detectable from the first message and the correct output is "no proposal". |
| L-04 | **Observational equivalence.** Within the bounded view (B bytes, first message, no timing) distinct protocols/implementations can induce identical observation distributions; they are unidentifiable. TLS-based protocols differing only in application data are the canonical case. | A-01 | Distinctions may need outside labels (SNI, ports, hints) which are inputs to the engine, not discoveries of the learner. |
| L-05 | **Multiplexing and tunnelling.** HTTP/2, QUIC streams, SOCKS/CONNECT, VPN-in-TLS interleave messages; first-message templates describe the carrier, not the inner protocol. | A-01 | Models of the inner protocol need deframing the engine already performs only for known carriers. |
| L-06 | **State machines are weakly identifiable passively.** Without membership queries, learned automata need a characteristic sample; rare transitions, error paths and optional states are missed or over-merged. | MATH §7 | The first experiment should not claim state-machine discovery; H-T-07 tests whether it is even needed. |
| L-07 | **The gap test is one-sided.** Compression gain can confirm structure; failure to find gain does not show absence (class too small, n too small). It also cannot say a structure is a *protocol* (A-13), nor that it is *new* (Type-I vs II). | Lemma 1; A-06 | Gap alarms are leads, not facts. The null must include known families (MATH §4.3). |
| L-08 | **Dependence breaks counting.** Flows from one source share many bytes. MDL, Lemma 5 and the Occam bound all assume independent units. Wrong counting makes every guarantee optimistic. | A-03 | Report n_eff (distinct sources), do leave-one-source-out evaluation, never train and test on the same session or host. |
| L-09 | **Code dependence at small n.** Two-part MDL with different prefix codes differ by O(1) bits that can dominate when n·gain is small; the "invariance" is asymptotic. | A-05 | Always show a code-sensitivity analysis; do not rank MDL above CV from one code. |
| L-10 | **Specificity from the uniform null is optimistic.** Real non-protocol traffic has structure (text, padding, lengths). A rule with 24 uniform-null bits can still fire on common real byte patterns (e.g. leading zeros, printable ASCII). | Lemma 2/3 | Uniform-null certification is only a *necessary* gate; the empirical negative set (Lemma 4) is the binding one. |
| L-11 | **Empirical certificates are expensive.** ε_FP = 10⁻⁶ needs ~3·10⁶ independent negatives, which the repository does not have (no independent labelled corpus has been evaluated, `docs/CORPUS-EVALUATION.md`). Selection among many candidates consumes the certificate. | Lemma 4; A-15 | Claims must be restricted to the FP level the negative set can certify; larger ε only. |
| L-12 | **Poisoning and weaponization.** Compression finds *consistent* structure; an adversary who repeats crafted structure from many apparent sources makes it compressible. Known attacks on signature learning exist. | Perdisci et al. 2006; Newsome et al. 2006; A-14 | Human gating and (C1)/(C4) are mandatory, not optional. A learned rule is a hypothesis about attacker-influenceable data. |
| L-13 | **Synthetic evaluation is circular.** A generator written in the template class makes templates look perfectly learnable (inverse crime). No real corpus is available in the repository. | A-12 | Evidence from the engineer's own fixtures is upper-bound evidence only; independent held-out data (falsifier) is required. |
| L-14 | **Representability loss.** The signature DSL cannot express every template (e.g. field-relative length checks); inexpressible structure is dropped. | A-11 | Reported recall is *DSL-recall*, not model-recall; both must be shown. |
| L-15 | **Non-regression of verdicts ≠ of performance.** The ordering property keeps identifications unchanged, but added rules add CPU, memory, and RE2 compile cost; unknown streams may buffer up to `signature_bytes`. | MATH §6; A-10 | Resource constraints are measured by the engineer; local CPU benchmarks do not predict SWG latency (AGENTS.md). |
| L-16 | **Theory of "knowledge boundaries" is operational.** "The engine knows what it doesn't know" is defined through the reason vocabulary. Misrouted-but-accepted traffic (a wrong identification) is invisible to the residual. | A-02 | The gap detector cannot find false identifications; that needs held-out labelled data. |
| L-17 | **No claim of novelty or commercial value is made here.** Novelty is Sonnet 2's job; commercial value requires deployment evidence. | H-T-13 | This phase produces testable hypotheses, not conclusions. |
| L-18 | **My own limits.** Literature from memory plus three shallow web searches; patents unsearched; bibliographic details unverified (see LITERATURE_REVIEW §0). | — | Citation details may be wrong; the *mathematical statements* above are standard but should be independently checked. |

## Results most likely to be wrong or overstated

1. Lemma 1 as applied: depends on the null being exactly specified; real nulls are not (L-07, A-06).
2. The Occam bound: needs iid-by-source and realizability; both usually fail on traffic (L-08, A-04).
3. Lemma 3/H-T-05 numbers: uniform-null; real random-looking traffic may be less random (L-10) or more (compressed).
4. The (1−1/e)/2 greedy factor: applies to training coverage under an additive union-bound FP budget, a *conservative*
   model of FP; it is not a statement about generalization.
5. Drift delay formula: asymptotic, assumes known post-change model, i.i.d. observations.

## Where the theory is explicitly silent

IPv6; timing and size side-channels; decryption (the engine has decrypt/live-decrypt packages but they require key
material and are outside the passive-unknown model); human-language or semantic protocol descriptions; hardware
performance; legal/privacy aspects of collecting unknown-traffic samples (AGENTS.md: no external or user traffic capture).
