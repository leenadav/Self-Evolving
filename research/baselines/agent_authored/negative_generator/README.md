# Spec-conforming negative generator: custody record (independently agent-authored, not human-authored)

A secondary, pruning-only negative source accepted by the falsifier. The generator, its seed and its output are in the falsifier's custody; **none of them is in this repository**, and the engineer must never see the seed or the output. Only counts and hashes are committed. The protocol list is kept out of the repository on purpose.

- Families: 28 initiator-side first-message families, 300 messages each, 8 400 messages in total, with randomised field values; each family is one unit (family level).
- Includes the seven failure-region families the PI named, plus 21 others.
- Known limits (listed in the custody manifest): some CRC fields are random rather than computed, and a few layouts are medium confidence from memory.
- The falsifier recomputed the hashes, regenerated from the seed and verified the output byte-identical, copied everything into custody and deleted the handoff folder.

| Item | sha256 |
|---|---|
| generator source | d243004a975fadc34a2ffd0fa9dd319f45d77f48b481c106b4c6f14f36efd44c |
| seed | 4bfa95e6887e67c7b36a053f47289165e18aa91060bfb6d58eccd0d8f7860ab7 |
| negatives (jsonl) | 39b15a2e5fc016a10264ae4abc52aac87e1adf1f16ddf32c1f4f7709ee39b05e |
| manifest | 41f43aaefda66b13748f052638fbc848f2a17570c07de60ee81492d4443bdfff |
| family split (falsifier's) | 2fd69b98… (full value in the falsifier's record) |
