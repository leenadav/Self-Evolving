# Benchmark Critique: how this comparison would most likely mislead

1. Public protocols as held-out. Leaks through LLM and repo memory (T1, T2). Use synthetic/private protocols as primary; public only as a labeled secondary.
2. Single comparison. "Scratch vs accumulated" alone cannot separate transfer from a bigger starting library. Require the four-arm ladder: scratch / scratch+hand library / accumulated frozen / accumulated adapted (FX-04).
3. Sample-efficiency measured at one N. Report learning curves (observations vs held-out F1) with CIs; area under the curve and observations-to-threshold.
4. Compute counted at solve time only. Report amortized cost and break-even (FX-05).
5. Aggregate metrics hide negative transfer. Report per-target paired differences (accumulated minus scratch), including the worst case, and the distribution by family distance (FX-07).
6. Small target counts. With fewer than about 8 held-out protocols, family-level claims are anecdotal; state that, use paired bootstrap, and avoid p-hacking across variants.
7. FP rate on easy negatives. Require look-alike and contaminated negatives (CX-3, CX-4).
8. No-regression only on new protocols. Also re-run frozen tests of everything previously learned and the existing engine's gates (FX-10).
9. Compression as success. Reject (FX-09, T7).
10. Same-person evaluator. The Engineer must not choose held-out sets or thresholds (T4).
