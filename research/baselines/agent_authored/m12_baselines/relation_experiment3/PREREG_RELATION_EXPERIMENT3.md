# Relation experiment 3: can a search over composed primitives admit a new relation type? (pre-registration, v1)

Independently agent-authored (baselines owner). Request: the PI, 2026-11-29 20:44 UTC (first level-4 test). Committed before the evaluation run. Zero LLM spend; no G-KO, hidden or held-out data; M3 generator part D only; the relation learner (commit 13e9e67) and the generator are imported read-only; no m1/m2 pipeline or arm file, no baseline_prompts file.

## 1. Question
REL-2 showed that the relation learner covers the dependency types it has families for (length, sum8, xor8). Can a search over composed byte-arithmetic primitives, scored on traffic and admitted on held-out data, discover a dependency whose type the learner does not have, and does the admitted relation, used as a candidate generator, repair a missing check at lower cost than blind search? (Correction on record: the K2 gap in REL-2 was a repair-code defect, not a missing type; see the REL-2 erratum.)

## 2. Tasks
M3 development tasks (E1, part D, seed 11) whose wire messages end in a trailing byte that depends on the rest of the message (`task3.py`, self-tested): K5 sum + 0x5A; K6 sum over even positions; K7 sum xor length; K8 xor + 0x21 (all in the vocabulary of the search, none in the learner's families), and K9 CRC-8 (poly 0x07), outside the vocabulary: a negative control. 15 tasks per kind (75). The defect: the engine T lacks the check of this dependency (the truth E* rejects a message whose trailer is wrong; T accepts and labels it). Visible symptom: 40 corrupted messages; visible valid messages: 500; sealed companion: 200 corrupted + 1000 valid. A candidate = "reject unless relation R holds"; local gate = the symptom messages must be rejected (when T would give a label) and the valid messages must keep their label; the sealed gate is the same on the companion.

## 3. Arms (same tasks, gates and budget)
Cost unit = one message evaluation. A local gate check costs 540 (charged in full), a sealed submit 1200, the discovery search its counted expression evaluations on traffic (charged to every task of its kind and layout, not amortized). Equal per-task budget: **600,000 evaluations** (sensitivity 4x and 16x).
- **A (blind):** every concrete expression of depth 1 (terminal, or terminal plus/xor each of the 256 constants) and the constant-free depth 2 over the same 17 terminals (8,993 candidates), in a seeded random order (2 seeds per task).
- **B (current learner):** the relations that the learner (registered variant, dev seed 3) admitted, converted to candidates if they are sum8 or xor8 trailers, then A's order.
- **D (primitive search):** `primsearch.py`: vocabulary S(a), X(a) (sum, xor of bytes from start a to the target), E(p,a) (sum of bytes at positions of parity p), L (length); operators plus and xor; one constant fitted on the training half; depth up to 2 terminals plus a constant; spans end at the target field, so no expression reads the byte it predicts. Admission: training support at least 0.9, held-out lineage support at least 0.9, cross-pair control at most 0.05, a target with at least 4 distinct values; simplest first. Run once per (kind, layout) on dev seed 3 (8 tasks, 60 valid messages each, one lineage per task; train and held-out are disjoint lineages). Its candidates first, then A's order.
- **P (placebo):** the same search on position-shuffled messages (byte order permuted); its output (if any) first, then A's order.
- **BS (oracle):** the true relation first, then A's order (upper bound; for K9 the CRC check, which is outside the vocabulary).
The learner and search results used as inputs: `results/learned3.json` sha256 `612dffd3ade558516e4c9dd6a311dbe1834e05053ddd60b4ad24721098cc125e`, `results/discovered3.json` sha256 `e9a4db02d0bb8699a4b2e631a24073d5623f678ca51a8eb90d38df4c30e4a739`. Seen before this document: the learner admitted only the inner layout's length relation (L2, L4) and nothing for the hidden trailers; the search recovered the true expression for K5 to K8 in every (kind, layout) dataset, found nothing for K9, and the placebo found nothing.

## 4. Measures and decision rule (frozen)
Coverage = share of tasks (mean over A's 2 seeds) where the arm reaches an accepted candidate within the budget; also median evaluations to accept, and harm (share of the 1000 valid companion messages that the first locally passing but sealed-rejected candidate wrongly rejects). Primary set: K5 to K8 (60 tasks). Paired coverage differences with 95 % bootstrap CIs over tasks (10000 resamples, seed 20261129).
- **Room gate:** coverage(BS) - coverage(A) >= 0.30 with CI lower bound > 0, else ROOM NOT ESTABLISHED.
- **SEARCH ADMITS THE NEW TYPE AND IT HELPS** if coverage(D) - coverage(A) >= 0.30 with CI lower bound > 0 and coverage(D) - coverage(P) CI lower bound > 0.
- **SEARCH HURTS** if the CI upper bound of coverage(D) - coverage(A) < 0. Otherwise **NOT SUPPORTED**.
Also reported, not in the verdict: B against A, the K9 control (D must not beat A there), per-kind results, the discovery's evaluation counts. `analyse3.py` (self-test included).

## 5. Disclosure and limits
- Smoke run on throwaway seed 999 (5 tasks): A needed 0.16 to 4.7 million evaluations, D about 8,000, BS 1,740, and K9 was covered only by BS. No seed 11 task was run.
- The vocabulary was written knowing what a trailing-byte dependency can look like; K5 to K8 were chosen from the PI's examples (sum plus a constant, sum over alternate bytes) plus two compositions, and they sit inside the vocabulary by construction. The test shows that composition search finds a type the fixed-family learner lacks, within a declared vocabulary; it does not show open-ended discovery. K9 shows where it stops.
- The blind arm's cost depends on the gate being charged in full per check; with early-exit gates a blind search would be much cheaper. The budget and the charges are pre-declared above. The learner's own compute is not charged to B (it favours B).
- Only trailing-byte relations (target offset -1) are searched; one constant; depth 2.

## 6. Files and hashes
`primsearch.py` `e8a86b5d34b1d43e59cf5d3bdddd74409a665aadead3d3978abdb427d634c5fc`, `task3.py` `4cc54b8cfd38cc4a5fe349d34d16594d22d6ad1d0eab420fab3383d1316cb70f`, `learn3.py` `77e9fbc8264f8a7aae64f2d31514d8148d37c1943d93c955fa83b122f2b62fc2`, `experiment3.py` `efc5c91731c326078e0746b0ace5cc634636a3e377635f0a2d2b1667af7c2027`, `analyse3.py` `24be586ca22f061a958ba04f87265d3156a922b4cc15d0bdd2f6bbddfce823bc`. This document's hash is in the PR body.
