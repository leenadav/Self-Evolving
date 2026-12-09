# E13: does E11/E12 knowledge become few-shot acceptance *prediction* (Q1-pred)?

Frozen before any evaluation run. Date: 2026-12-08 07:xx IST. Data: E1 probes (`results/e1_probe.jsonl`,
protocol-detector `e5c0f90`) and fixture payloads (`results/e1_cases.json`). No new host calls; no worktree.
Before freezing only a data count was run (32 families, 23 with ≥ 4 fixtures, 281 identified fixtures).

## Prior art (brief)
- E2 (this programme): per-offset "keep common bits" prior from 22 families, k = 3: recall 0.397 at family FPR
  0.003, but no matched-FPR comparison and no near-miss FPR.
- E9 / N23: positional union accepts 12.8 % of host-verified single-byte rejects; near-miss FPR is mandatory.
- TransRE / Zhao et al. 2025, BinPRE: transfer of format knowledge from known to unknown protocols (passive, field
  segmentation), not acceptance prediction with matched wrong-knowledge controls.
- E11/E12: transferable compression knowledge = per-byte type by position + data-free reuse + a few substrate
  classes (N27, N30, N31).

## Task (same protocol as E9 where possible)
Leave-one-family-out over the 23 families with ≥ 4 fixtures, k = 3 positives, 20 draws per family (seed
20261208). The learner sees only the k payloads of the held-out family (no oracle access to it). Each arm defines
q_o(v) ∈ (0, 1], a predicted probability that byte value v is accepted at offset o, for o < min(64, min sample
length). Score of an input x: s(x) = Σ_o −log2 q_o(x[o]) over o < min(len x, 64, L); len x < 4 ⇒ reject. Accept iff
s(x) ≤ τ. τ is swept globally (pooled over all families and draws); ROC points interpolated linearly
(randomised-threshold classifier).

Evaluation sets per draw (as E9): held-out positives (the other fixtures of the family); family negatives (all
fixtures of other families); 2000 random datagrams (seeded); **near-miss negatives**: for each held-out positive,
8 host-verified single-byte rejects (offset with a non-full E1 acceptance set, value outside it; same generator as
E9, `hseed("nm", id)`).

## Arms
- **B0 seen-count (no knowledge, deterministic):** q = 1 if v seen at o in the samples, else 1/2 (score = number of
  offsets with an unseen value). Sanity: at τ = 0 it must equal E9's B0 recall on the same draws' definition.
- **D-lzma (deterministic, generic compressor):** s(x) = |lzma(samples‖x)| − |lzma(samples)| in bytes (no q).
- **G generic heuristic (no data, = E2 generic, soft):** seen → 1; unseen and samples agree (|S_o| = 1) → 0.01;
  unseen and samples disagree → 0.5.
- **H hand classes + data-free reuse (no data):** seen → 1. Unseen v: let V = smallest *hand* class (E12 hand
  vocabulary) strictly containing S_o; C_o = values seen at offsets o' ∈ [o−4, o+4], o' ≠ o, with |S_o'| ≥ 2.
  |S_o| = 1: v ∈ V and |V| ≤ 16 → 0.3, else 0.01. |S_o| ≥ 2: v ∈ V and |V| ≤ 128 → 0.6; else v ∈ C_o → 0.5;
  else v matches the bits common to S_o → 0.4; else 0.1. Values fixed now, not tuned.
- **K-types (learned, E2/E11 unit only):** q = P(v ∈ A_y(o) | cell), cell = (bucket(o) ∈ {0–3, 4–15, 16–63},
  |S_o|, v ∈ S_o, v matches common bits of S_o). Counted from simulated draws on the 22 training families with
  ≥ 4 fixtures (20 draws each of 3 samples + 1 target y, all 256 v per offset; label from y's E1 acceptance set);
  q = (a + 1)/(n + 2), floored at 0.001.
- **K-full (learned, E11/E12 knowledge):** K-types cell plus v ∈ V_L (smallest strict superset of S_o in the
  learned ∪ hand vocabulary: every non-free non-const acceptance set of the training families' fixtures plus E12
  hand classes), |V_L| bin (≤ 4, ≤ 16, ≤ 64, ≤ 128, > 128, none), and v ∈ C_o.
- **W-perm (wrong knowledge):** K-full trained with every training label set A_y(o) mapped through one fixed
  random bijection of 0..255 (seed 12), and the vocabulary likewise permuted.
- **W-fam (wrong/narrow knowledge):** K-full trained on one random other family (seed 12 per fold). Reported.
- **U oracle-union (reference, not a competitor):** q = 1 if v ∈ ∪ of the samples' own E1 sets, else 1/2.

## Metrics
Primary: micro recall at pooled near-miss FPR = 0.05 (R@nm05). Secondary: R@nm10, recall at family FPR = 0.01
(R@fam01), AUC (positives vs near-miss), random FPR at the R@nm05 threshold, macro R@nm05 over families.

## Predictions (falsifiable)
- **P1** knowledge helps: R@nm05(K-full) ≥ 1.15 × max(B0, G, H, D-lzma).
- **P2** E12-type knowledge adds to types: R@nm05(K-full) − R@nm05(K-types) ≥ 0.03.
- **P3** wrong knowledge does not help: R@nm05(W-perm) < R@nm05(B0), and W-fam < K-full.
- **P4** at the family-negative operating point too: R@fam01(K-full) ≥ max(B0, G, H, D-lzma).
- **P5** learned beats hand: R@nm05(K-full) ≥ R@nm05(H) + 0.03.
- **Falsifier:** if H (no data) captures ≥ 80 % of K-full's R@nm05 gain over B0, the compression knowledge does
  not become prediction knowledge beyond generic heuristics; close Q4 and move off this representation.
