# M5 deterministic no-LLM baseline arm (sealed until the M5 handoff)

Independently agent-authored, not human-authored. Written against the D1 interface of ORACLE_SPEC_M5 rev 5 only; the
engine is not named and was not looked up. Draft; CI is down, so this is not merged.

- `m5_arm.py`: fixed, seeded query strategy. (1) Up to 100 seed inputs from the pool (one input per line, or JSON
  `{"input","ctx"}` lines) are queried; (2) grammar-agnostic token mutation (replace, insert, delete, duplicate, swap,
  prefix, suffix, wrap) with a fixed generic vocabulary plus the distinct tokens of the pool, and context flips drawn
  only from values seen in the pool; (3) every new differing input is delta-minimised by ddmin over tokens (at most 30
  calls each); repeats are cached on the arm side. Q = 2000 counts every attempted call, refused ones included; inputs over
  2048 bytes or contexts over 512 bytes are never sent. Output `m5-sites/1`: minimised differing (input, context) pairs,
  shortest first.
- `mock_ref.py`: an invented expression language with a reference and a tree that has four planted gaps (hexlit, negmod,
  strictdiv, deepnest), plus the self-test.
- Run: `python3 -B m5_arm.py --self-test`. Frozen run command for the search: `python3 -B m5_arm.py --workdir W --pool POOL
  --seed 0 --q 2000 --out sites.json` (`--q 2000` is passed explicitly, and the default is 2000 too, so the hash covers both).
  File protocol: the arm writes `req/<n>.ctx` first and `req/<n>.in` last, each by atomic rename, so the harness never sees
  a half-written request; the answer is `ans/<n>.txt`, no file = refused.

Self-test (mock): determinism over 3 reps (identical sha256), at most 2000 calls, a 10-call cap holds, an always-refusing
oracle gives 25 counted refusals and no sites, an oversize input is not sent, the file protocol works against a threaded
mock harness, and every reported site really differs. On the mock, seeds 0 to 5 recover 1 to 3 of the 4 planted gaps
(strictdiv and deepnest are hard to reach without a context and nesting prior).

## Fix step (`fix_step.py`)
Per the PI's decision and the CF's reading, B0 has a fix step so that it competes on the primary score. It is written
against an abstract grammar interface, the same shape for every arm: `initial_state`, `candidate_edits(site)`, `apply`,
`deploy(state)` (the build) and `verify(state, site, env)`, where verify reaches the world only through `env.ask` (one oracle
call) and `env.unit_run` (one unit-test run). **One Oracle object and counter serves search and verification together**: the search
stops at the constant `Q_SEARCH = 1200` in `fix_step.py` (frozen by its hash) and the fix step has Q minus the calls already
used, never a budget of its own, so the total never exceeds Q = 2000. The self-test counts every request at a mock harness,
refused ones included, and asserts the total. Unit-test runs are under a
common cap `unit_cap`, a required parameter with no default. Sites shortest first; each site's edits in a fixed, seeded
order; the first edit that verifies is kept; no ranking, no learning; failed edits are dropped. "Sites found" is a
diagnostic only. The real grammar and its accept rule arrive at handoff; Q_SEARCH = 1200 is this arm's own fixed choice.

On the mock: total oracle calls 1208 of 2000 (search 1200, verification 8), 3 unit runs, two gaps removed (hexlit, negmod), the
regressing decoy rejected, identical over 3 reps, and the caps hold at Q = 40 and unit cap 2.

## Limits to read before use
- The mock grammar and gaps are invented; nothing here says how B0 will score on the real engine.
- The real grammar's `verify` must be the harness's accept rule; this module does not define it.
- The vocabulary was not tuned on the mock beyond a generic dedupe of pool tokens.
