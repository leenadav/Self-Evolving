# Hypothesis registry

Source of truth for statements: the owning file (`theory/RESEARCH_HYPOTHESES.md`, as amended by
`theory/RESPONSE_TO_CHALLENGE.md`). Status: proposed / open / weakened / restated / withdrawn / deferred / supported / refuted.
Updated after Phase B (falsifier challenge C-01..C-14). No hypothesis has experimental support yet.

| ID | Current statement (short) | Prior | Status | Notes |
|---|---|---|---|---|
| H-T-01 | split: (a) false-alarm check is a unit test; (b) nuisance-structure discrimination ≥ 90 % vs ≤ 1 % FA | 0.5 synth / 0.3 transfer | restated (C-01) | gap detection already near-free in the engine (906/906) |
| H-T-02 | MDL ≈ CV/BIC within ±2 pp by TOST, power ≥ 0.8; else no equivalence claim | 0.35 testable & equivalent | restated (C-02) | DSL ≈ Autograph/Polygraph space; MDL has little room |
| H-T-03 | uniform-null calibration only; AUROC claim dropped | n/a | restated (C-03) | unit test, not hypothesis |
| H-T-04 | recall ≤ Good-Turing ceiling; report n_eff | 0.8 | open, analysis only (C-04) | needs ≥ 3 implementations per protocol |
| H-T-05 | specificity budget; for pattern rules ≥ 2^-45 floor from the 7-byte literal rule | 0.95 | restated (C-05) | TCP flow FP = single final-buffer evaluation; 1-(1-p)^k only for UDP |
| H-T-06 | feasibility claimed only in S_A = reachable ∩ expressible | 0.6 inside S_A; 0.3 that S_A ≥ 30 % of targets | restated (C-06) | new H-COV is Stage 0 of the MVE |
| H-T-07 | first message ≥ 80 % of information | 0.65 | deferred (C-07) | test bed only; not in MVE |
| H-T-08 | drift as codelength change | n/a | withdrawn for signature landing (C-08) | channel unreachable; no family likelihood |
| H-T-09 | noise tolerance vs Hamsa-style B2; consistent poison accepted | 0.8 / 0.9 | restated, optional (C-09) | threat replication |
| H-T-10 | H-T-10′: dispatched traffic identical (final + events); residual side effects enumerated | 0.95 (i); 0.85 (ii expected change) | weakened as worded, restated (C-10) | MVE Stage 1; P-ORD code-verified |
| H-T-11 | H-T-11′ exact = Monte Carlo (code check); H-T-11b certificate uninformative | 0.85 / 0.85 | restated (C-11) | |
| H-T-12 | conformal adds nothing | 0.7 | dropped (C-12) | |
| H-T-13 | contribution claim withdrawn; open prior-art question | 0.3 | withdrawn / open (C-13) | falsifier owns |
| H-COV | coverage of reachable ∩ expressible among engine-unimplemented protocols ≥ 30 % | 0.3 | proposed (MVE Stage 0) | gate G0: < 10 % stops the line |
| H-B1 | M not better than B1/B2 by ≥ 5 pp in S_A | 0.6 | proposed (MVE Stage 2) | |
