# Claim / evidence matrix

Evidence types: M = mathematical argument (conditional), L = literature, E = experiment, F = falsification attempt.
No experiment has run. "Support" is only what exists today.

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
