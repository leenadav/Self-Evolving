# Relation experiment 2: tasks where relations have room to matter (pre-registration, v1)

Independently agent-authored (baselines owner). Request: the PI, 2026-11-29 20:15 UTC, as a follow-up to PR #208 (no detectable effect, ceiling). Committed before the evaluation run. Zero LLM spend; no G-KO, hidden or held-out data; M3 generator part D only (no H, no sealed seeds); the relation learner (commit 13e9e67) and the generator are imported read-only; no m1/m2 pipeline or arm file and no baseline_prompts file is read.

## 1. Question
When a repair search must handle inputs with structural dependencies (length, checksum, nested length), do the relations the learner discovers make its probes useful, compared with raw probes, with shuffled relations, and with the generator's true relations (upper bound)?

## 2. Task family (built on the public M3 generator, part D, E1, task seed 11)
Each evaluation task is an M3 development task whose wire messages are wrapped with a dependency (`family.py`, self-tested). The engine is classify_w(w) = classify(unwrap(w)) if the dependency holds, else rejected before any label is computed. Kinds, assigned in rotation (K1, K2, K3, K4) to the built tasks:
- **K1** outer length byte: w = [len(x)] + x.
- **K2** trailing 1-byte sum: w = x + [sum(x) mod 256].
- **K3** nested lengths: w = [len(x)+1, len(x)] + x (outer length at offset 0, inner length at offset 1).
- **K4** outer length plus trailing 1-byte xor over everything before it.
The layout's own length field (L4 byte 0, L2 body length) is a further, inner dependency. The gap, the symptom, the space, the local gates and the sealed gate are the task's own; wrapping is a bijection on messages, so a candidate is accepted exactly when it is accepted for the unwrapped task. 120 tasks (30 per kind); a draw whose wrapped message exceeds 256 bytes is skipped and counted.

## 3. Room metric (a gate on the comparison)
Room = the share of raw probes left malformed (rejected by the dependency) when a visible symptom message is mutated by one of five byte operations (add or subtract 1 or 2 at a byte after the first, replace a byte, append, delete the last byte, insert). Reported per task, per kind and overall, also after each arm's repair. **The comparison is only claimed if the mean raw malformed share is at least 0.30 and the oracle relations leave at least 99 % of ordinary wire messages unchanged** (an integrity check of the oracle). Otherwise the verdict is ROOM NOT ESTABLISHED.

## 4. Arms (same tasks, space, gates, probe draws and probe budget)
- **C0** no probes: the space's own order (reference).
- **A** raw: the mutated wire messages as probes.
- **B** learned: the same probes, then the relations the learner admitted for that (kind, layout) are re-applied (lengths first, then checksums). The learner ran on a disjoint seed (3; 8 tasks per kind and layout, 60 messages each, registered variant); relation types or checksum families that the repair code does not implement are skipped and counted. Learned relations file sha256 `e0a09e91da8876f4ab24fa0b777114c1a1f9dc93d5ccef8d07286b0899a71d89`. The learner admitted the expected relations for K1 to K3 and, for K4, a long list of xor8 checksum relations at many offsets; B uses whatever it admitted, as is.
- **P** placebo: the learned relations of B, shuffled (length: wrong target offset 0 to 7 and a constant in [-16, 16]; checksum: wrong target offset and wrong span start).
- **BS** oracle: the generator's true relations (the wrapper's and the inner layout's), as an upper bound.
Candidates: every text of the task's space, compiled; each is scored on the first NP probes (probe budget NP x N engine evaluations, identical for every arm); score = probes on which the patched engine returns the label that the oracle gave the probe's parent symptom; order = score descending, ties by space order. Probe seeds 0, 1, 2 per task (per-task values are the mean). The program never reads the hidden companion, the key or the oracle engine.

## 5. Cost and the ceiling
**Primary cost = total engine evaluations to the first accepted candidate** = probe evaluations (NP x N) + check calls x (visible symptom + ordinary inputs, 540). Every evaluation is charged, so probes are not free. Primary budget NP = 12; sensitivity NP = 6 and 24 (descriptive). Other measures: check calls, coverage (accepted within 100 check calls), space size N and locally passing candidates, position of the literal true fix, harm (share of the 4000 hidden companion negatives changed by the first locally passing but sealed-rejected candidate, analysis side only).

## 6. Decision rule (frozen)
Primary set: all 120 tasks. d(X,Y) = paired mean over tasks of log2(evals X) - log2(evals Y), 95 % bootstrap CI over tasks (10000 resamples, seed 20261129); positive means Y is cheaper.
- **RELATIONS HELP** if d(A,B) >= 0.5 bits with CI lower bound > 0, d(P,B) CI lower bound > 0, coverage(B) >= coverage(A) and mean harm(B) <= mean harm(A) + 0.001.
- **RELATIONS HURT** if the CI upper bound of d(A,B) < 0.
- Otherwise **NO DETECTABLE EFFECT**, with the smallest detectable effect (about 2.8 x SE) reported.
Also reported, not part of the verdict: d(B,BS) (what is lost because the learner is not an oracle), d(C0,A), and every quantity per kind (30 tasks each). Analysis: `analyse2.py` (self-test included).

## 7. Disclosure
- Smoke runs of the program on 4 tasks of throwaway seed 999 (1 probe seed, empty learned-relations file) showed room (raw malformed 0.80), oracle identity 1.0, and that A was already at 1 check for K1 and K3 when many raw probes stay valid, while K2 and K4 raw probes are all malformed (A equals C0). No seed 11 task was run. The learner output above was seen before this document was written; it is an input, not an outcome.
- The design makes room exist by construction; whether the learned relations are good enough to use it is what the experiment measures. The K4 learner output suggests B may do worse than A there, because many admitted relations can corrupt a probe; if so the verdict can be HURT.
- Limits: synthetic wrappers on M3 engines; two checksum families and length relations only; probe scoring uses the visible symptom labels (S4 surrogate on neighbours), now charged; the probe budget uses the first NP of 24 drawn probes.

## 8. Files and hashes
`family.py` `86e8989de05a21d49251d7a3a8242ecdcf04e94efea943d2941ad4ff4f0d9b45`, `learn_wrapped.py` `0b28f9b1dca318888c30d0ae119abf7ddc077fb742909b13bb664d17c506bfb4`, `experiment2.py` `7d35243b92a0778145f5abdbb08d51520d6e6e3159d82122a7a309ee0a569240`, `analyse2.py` `255001de1d8d7adb8d6bccfec908c920cf595dca43b4a12521432f15ec38a675`. This document's hash is in the PR body.
