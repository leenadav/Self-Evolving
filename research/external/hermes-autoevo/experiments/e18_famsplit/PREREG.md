# E18 prereg: what explains the family split of H × Wrej@4096? (follow-up to Q7)

Frozen before any run of `e18_eval.py` (no feature or nm18 number has been computed).

**Data:** E14 `q.bin` regenerated at protocol-detector `e5c0f90` (throwaway worktree, removed), sha256
`c9ade7cfb84cc224d5b3e0653da27d67fd96f16c5bb6d8cea531219575463499` (matches E14). Same 23 families / 460 draws.

**Per-family features (seed-free, from draws + stored host replies, mean over the family's draws):**
- `varW`: variance of W = (rejections+1)/(trials+2) over offsets o < n (first 4096 M1 queries).
- `conf`: fraction of offsets where H is already confident (nS = 1 and hand class size ≤ 16).
- control `n`: mean sample length.

**Outcome:** per-family gain = R@nm05(H-Wrej@4096) − R@nm05(H), family-own threshold, on **fresh** near-misses
(seeds `nm18`, `amut18`; negatives/shuffle seeds unchanged from E17 and irrelevant to the outcome).
Dev = E17 per-family gains (already known, `results/e17_falsify.json`), reported only; no tuning on it.

**Hypotheses and predictions (evaluation = nm18, 23 families):**
- P1: Spearman ρ(varW, gain18) ≥ +0.40 and one-sided permutation p < 0.05 (5000 perms).
- P2: rule "gain > 0 iff varW > median" has sign accuracy ≥ 0.75 over families with gain ≠ 0.
- P3: Spearman ρ(conf, gain18) ≤ −0.40 and permutation p < 0.05.
- P4 (control): the winning predictor's |ρ| exceeds |ρ(n, gain18)|.

**Decision:** if (P1 and P2 and P4) or (P3 and P4): the family split is explained by that feature (recorded [E]).
Otherwise: Q7 stays closed as "family-dependent, unexplained by these features" and the programme moves to the
next README question.

**Falsification planned:** stability ρ(gain17, gain18) (if gains are unstable, any predictor is noise);
leave-the-top-3-gain-families-out ρ for the winning predictor.
