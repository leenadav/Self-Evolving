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

## Fix step (`fix_step.py`)
Per the PI's decision, B0 has a fix step so that it competes on the primary score. It is written against an abstract
grammar interface (`initial_state`, `candidate_edits(site)`, `apply`, `verify`); the real shared edit grammar arrives at
handoff. Sites in shortest-first order; each site's edits in a fixed, seeded order; at most V verifications in all (the
same budget as the other arms, every verify call charged); the first edit that verifies is kept; no ranking, no learning;
failed edits are dropped, never kept. "Sites found" is a secondary diagnostic only, never a score. On the mock, the step
keeps 2 edits (hexlit, negmod fixed), rejects the regressing decoy, uses 9 verifications, and is identical over 3 reps.

## Limits to read before use
- The mock grammar and gaps are invented; nothing here says how B0 will score on the real engine.
- The real grammar's `verify` must be the harness's accept rule; this module does not define it.
- The vocabulary was not tuned on the mock beyond a generic dedupe of pool tokens.
