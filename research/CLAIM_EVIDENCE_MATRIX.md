# Claim / evidence matrix

Evidence types: M = mathematical argument (conditional), L = literature, E = experiment, F = falsification attempt.
Experiments run so far: Stage 0 (coverage on the unchanged engine), Stage 1 (safety differential), the variant first looks H3 (12 synthetic protocols, spec-derived rules) and H4 (14 labelled real protocols). **Stage 2 (learning) has not run and stays blocked.** "Support" is only what exists today; rows for variants A-D are in `theory/VARIANT_SCORING_H3.md` and `theory/POC_PHASE_F_REVIEW.md`.

| Claim | Hypothesis | Support today | Strength | Missing |
|---|---|---|---|---|
| A calibrated gap alarm exists with any model search (null specified) | H-T-01/03 | M: no-hypercompression inequality | conditional on null | E, F |
| Specificity of a rule can be computed exactly under uniform null | H-T-11 | M: DFA counting; repo's CoAP 1.35e-4 ≈ 12.9 bits is consistent in magnitude | conditional | E |
| Flow-level FP grows as 1-(1-p)^k | H-T-05 | M + repository measurement (udp-flow-decision.md) | strong for uniform payload | E on real traffic |
| MDL beats CV/BIC for template selection | H-T-02 | none (theory predicts tie) | none | E, F |
| Synthesized rules cannot change verdicts of dispatched traffic | H-T-10′ | code read: signatures reached only on TCP `Unknown` / UDP no-candidate or all-`unknown` (inspector.go, datagram.go @ 352b00c) | code-verified by reading, not by test | E (differential replay, MVE Stage 1); residual-side effects exist and are listed |
| First message is enough | H-T-07 | none | none | E |
| The integration is novel | H-T-13 | shallow search only | weak | F (prior art) |
| Commercial advantage | n/a | none | none | beyond this program |
| Landing format reaches a useful share of novel protocols | H-COV | code read: 161/256 first bytes direct-Unknown; text-first unreachable; raw patterns need ≥ 7-byte literal | structural limits proven; share unmeasured | E (MVE Stage 0) |
| Certified uniform-null FP is informative | H-T-11b | derived: ≥ 7-byte literal ⇒ ≤ 2^-45 floor | predicted uninformative | E |
| Authoritative gap channel misses false identifications (L-16) | F/I | Stage 0 (engineer): corrected by the engineer's follow-up: 223 of 227 are carrier naming (DNScrypt certificate fetch is DNS), 4 of 1 822 (0.22 %) real errors, nDPI labels unverified | empirical, dev frame, small effect | falsifier held-out |
| Outer-phase dispatched flows unchanged by signature sets (H-T-10 (i)) | H-T-10 | Stage 1: 0 differences in 4 218 dispatched, 934 hinted, 1 122 datagrams (Bonferroni 0.16 % at most); decrypted-plaintext inner phase changes the outer verdict even with a never-matching set | held as restated; inner effect demonstrated | inner-phase cases for every variant |
| Uniform-null certificate does not bound real FP (H-T-11b′) | H-T-11 | Stage 0 follow-up: a 7-gram from zero runs (uniform FP 2^-56) hits up to 17 % of negatives (HSRP 493/2911); held-out specific coverage 3.8-11.5 % vs 32.7 % same-data | dev support, one miner | held-out, robust-null comparison (V7, V8) |
| Alternative matching (C, D) adds covered protocols over A | V3, V4, G-V2 | H3: +2 of 12 synthetic protocols (positional, no literal run), 0 FP on 760 negatives; H4: 0 of 14 real, 6 rejected for too few bits, 8 already identified or expressed in A | weak, synthetic H3 / no power on H4 | descriptions with full structure (H-2), more negatives (H-6), real T |
| Bits gate refuses weak rules for a fundamental reason at ε = 1e-6 | H-T-05, V7 | R explains ≤ 5.4 of 10-13 missing bits; gates off, labelled S7COMM messages matched another rule (8) vs 0 gated | aggregate, one capture | per-rule null table, ε sensitivity (Q-15) |
| A-ANCH (anchored conjunction) removes A's planted forgeries | V15 direction | H3: 11/20 planted forgeries in A, 0 in A-ANCH; H4: no change | synthetic | real planted/known-family units |
| Authoritative admission can be proved safe only for the small decision procedure; isolation, custody and verifier power are engineering and organisational | H-TB-1, TRUST_BOUNDARY_MODEL §4 | read from code: `Config.Contract == nil` (and tier below `ContractFromTier`) lets a promotion proceed with no verdict (l1_loop `loop.go`); custody is convention only; mock verifier only (README v5) | argued plus one code read; nothing run | TM-1 to TM-8 by the falsifier |
| Repeated accepted steps preserve exact retention on X_P, budgeted statistical retention, anchored resources and a ledgered FP budget; not improvement | H-TB-2, Theorem T1 | derived (Props 3.1, 3.2, 5.1, 5.2, union bound) | conditional on TB1 to TB6 | TM-6, TM-7, falsifier's multi-cycle probes |
