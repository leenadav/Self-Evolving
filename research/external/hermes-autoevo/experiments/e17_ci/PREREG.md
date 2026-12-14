# E17 pre-registration: bootstrap CI for hand classes x 4096-call rejection weights (Q7)

Frozen before any evaluation run. Offline scoring on E14 raw queries `q.bin` (must hash
`c9ade7cf…575463499`, else abort). Same 460 E13 draws (k = 3), same generators as E16. **Third fresh seed set:**
near-misses `nm17`, AMUT `amut17`, cross-family negatives `e17neg`, shuffle `e17shuf`.

**Hypothesis.** H-Wrej@4096 (hand-class surprisal × per-offset smoothed M1 rejection rate from the first 4096
queries) beats H at the strict operating point (near-miss FPR 0.05), and the gain is location-specific.

**Rivals.** R1 the E15/E16 @4096 gains are seed/draw noise. R2 any weight variance does it (shuffled @4096).
R3 data-free disagreement weights do it.

**Arms:** H, B0, H-Wrej@4096, H-Wshuf@4096 (W@4096 permuted over o < n), H-Wdis.

**CI method.** Family-stratified draw-level bootstrap: 1000 resamples (seed `e17boot`); within each family resample
its draws with replacement, pool all scores, recompute R@nm05 per arm with the arm's own threshold. Report 95%
percentile CI of paired differences (same resample for both arms).

**Predictions:**
- P1: point R@nm05(H-Wrej@4096) − R@nm05(H) ≥ 0.02.
- P2 (primary): 95% CI lower bound of (H-Wrej@4096 − H) at nm05 > 0.
- P3: 95% CI lower bound of (H-Wrej@4096 − H-Wshuf@4096) at nm05 > 0.
- P4: 95% CI lower bound of (H-Wrej@4096 − H-Wdis) at nm05 > 0.
- P5: AMUT recall@τ05(H-Wrej@4096) ≥ H's, fam FPR@τ05 ≤ H's + 0.05.
- Decision/falsifier: if P2 or P3 fails, close Q7 as "location weights help only the plain seen-value scorer;
  on top of hand classes the gain is not distinguishable from noise". If P2-P4 hold, keep H-Wrej@4096 as the
  Q7 answer with the stated cost (4096 host calls per family).
