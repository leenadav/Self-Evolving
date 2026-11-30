# T task source: MF9 labels, commitments (hashes and counts only)

Written 2026-11-29 by the protocol falsifier, after the contract falsifier's OK of the rule and before any E-CUM run. No per-task label, task id or production count is in the repository.

## Rule
`mf9_label.py`, sha256 d37294a9c9fd882d408fc8e12adf1d61ba0401b00fa71aed2fa194ff9c1f4822 (self-test 13 of 13; contract falsifier OK). It reads engine.py and oracle.py only. `--space` was unset, so the out-of-space flag is `unset` in every label file; the solver's grammar file will be named by hash when it exists.

## Label files (custody; sha256 of each JSON Lines file)
| Pool | Pool manifest sha256 | Label file sha256 | Per-level counts |
|---|---|---|---|
| public-demo | ab21d8bb28601824606a069d2f6f56f5c4999c5519fe6d16a6672334b11e9270 | e17e4ed0530caaaf4cc7b3a48428838d6abea346ca805f3ed20183e1c147c97d | L1 40, L2 40, L3 40, L4 40 |
| sealed 1 | b17b8ac89a8d74ed94ee2d4dde3c8debdc51d5299f3cab3e502e40a74f3c883e | 112a5b4877b1fc86c6986d33ef362e4ef04bf531ea8f1ed920584973ae4a6276 | L1 40, L2 40, L3 40, L4 40 |
| sealed 2 | 70070c382e63f5687d22d0639f4ce0304589cdac209be08fb31610563d221243 | 94486c82034bc795336496b97aab0237f683560868c90fa6a4e8d3cfbdd80145 | L1 40, L2 40, L3 40, L4 40 |

Agreement with the author's intended-level claims: 160 of 160 in each pool (the demo was labelled first, the sealed pools after, with the same rule hash; no amendment).

## Limits of the rule (stated, not changed)
1. A multi-line AST node is placed by its first line only.
2. A helper function the engine lacks (a new `def:NAME` or `call:NAME`) is a new class and gives L4.
3. Operators count as constructs.
A perfect agreement is weak evidence of independence: the rule and the generator's taxonomy both come from the same public L1 to L4 definitions.
