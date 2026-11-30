# M5 deterministic no-LLM baseline arm (sealed until the M5 handoff)

Independently agent-authored, not human-authored. Written against the D1 interface of ORACLE_SPEC_M5 rev 5 only; the
engine is not named and was not looked up. Draft; CI is down, so this is not merged.

- `m5_arm.py`: fixed, seeded query strategy. (1) Up to 100 seed inputs from the pool (one input per line, or JSON
  `{"input","ctx"}` lines) are queried; (2) grammar-agnostic token mutation (replace, insert, delete, duplicate, swap,
  prefix, suffix, wrap) with a fixed generic vocabulary plus the distinct tokens of the pool, and context flips drawn
  only from values seen in the pool; (3) every new differing input is delta-minimised by ddmin over tokens (at most 30
  calls each); repeats are cached on the arm side. Q = 500 counts every attempted call, refused ones included; inputs over
  2048 bytes or contexts over 512 bytes are never sent. Output `m5-sites/1`: minimised differing (input, context) pairs,
  shortest first.
- `mock_ref.py`: an invented expression language with a reference and a tree that has four planted gaps (hexlit, negmod,
  strictdiv, deepnest), plus the self-test.
- Run: `python3 -B m5_arm.py --self-test`; real run `m5_arm.py --workdir W --pool POOL --seed 0 --out sites.json` (the
  file protocol `req/<n>.in|.ctx`, `ans/<n>.txt`, no file = refused).

Self-test (mock): determinism over 3 reps (identical sha256), at most 500 calls, a 10-call cap holds, an always-refusing
oracle gives 25 counted refusals and no sites, an oversize input is not sent, the file protocol works against a threaded
mock harness, and every reported site really differs. On the mock, seeds 0 to 5 recover 1 to 3 of the 4 planted gaps
(strictdiv and deepnest are hard to reach without a context and nesting prior).

## Limits to read before use
- It **does not edit the tree**. M5's primary score is clusters solved on the arm's final tree, so as it stands this
  arm outputs candidate sites only and would score 0 clusters; a fix step (the shared edit grammar, or none) is a separate
  decision for the PI.
- The mock says nothing about the real engine. The vocabulary was not tuned on it beyond a generic dedupe of pool tokens.
