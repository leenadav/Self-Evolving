# E16 pre-registration: confirm hand classes x rejection weights on a fresh split (Q7)

Frozen before any evaluation run. Offline scoring on E14 raw queries `q.bin` (scratch was pruned; regenerated
with the identical E14 harness at protocol-detector `e5c0f90`, must re-hash to `c9ade7cf…575463499`, else abort).
Same 460 E13 draws (k = 3) and held-out positives. **Fresh evaluation sets:** near-misses re-drawn with seed tag
`nm16` (E13 used `nm`), AMUT with `amut16`, cross-family negatives with `e16neg`. Same generators otherwise.

**Hypothesis.** The E15 exploratory arm H-Wrej (hand-class surprisal table × per-offset smoothed M1 rejection rate
w_o = (rej_o+1)/(n_o+2)) is a real improvement over H, not a fit to E13's near-miss draw.

**Rivals.** R1 the E15 gain was seed noise on the NM set. R2 any weight variance does it (shuffled). R3 data-free
disagreement weights do it.

**Arms** (all on the same tables/candidates): H, B0, Seen-Wrej@256, H-Wrej@{64,256,4096} (primary @256),
H-Wshuf@256 (W@256 permuted over o < n, seed `e16shuf`), H-Wdis (w = 0.1 where samples disagree, else 1).

**Predictions** (pooled over families, fresh sets):
- P1: AUC(H-Wrej@256) ≥ AUC(H) + 0.02.
- P2: R@nm05(H-Wrej@256) ≥ R@nm05(H) + 0.005, and R@nm10(H-Wrej@256) ≥ R@nm10(H) − 0.01.
- P3: R@nm05(H-Wrej@256) ≥ R@nm05(H-Wshuf@256) + 0.02.
- P4: R@nm05(H-Wrej@256) ≥ R@nm05(H-Wdis) + 0.01.
- P5: fam FPR@τ05 ≤ H's + 0.05 and AMUT recall@τ05 ≥ H's.
- P6 (secondary): R@nm05(H-Wrej@64) ≥ R@nm05(H).
- Falsifier: H-Wshuf@256 within 0.01 of H-Wrej@256 on both R@nm05 and AUC → not location; H-Wrej is killed.
