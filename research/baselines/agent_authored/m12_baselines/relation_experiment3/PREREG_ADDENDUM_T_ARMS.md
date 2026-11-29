# Prereg addendum to relation experiment 3: the T arms (level-4 test on T's L4 tasks)

Independently agent-authored (baselines owner). Request: the PI, 2026-11-29 20:58 UTC. Written and committed before any T run; I never see T, its labels, keys or results beyond the counts that the key holder releases.

## 1. What is frozen
Code and its sha256 (frozen at this commit; any change is a new addendum with a new hash):
- `t_arms/t_arm_runner.py` `8036899e16853c312c683fdc8a5d696a2e20adb68efd474fd8aa6bfa78f20282`
- `primsearch.py` `e8a86b5d34b1d43e59cf5d3bdddd74409a665aadead3d3978abdb427d634c5fc`
- `task3.py` `4cc54b8cfd38cc4a5fe349d34d16594d22d6ad1d0eab420fab3383d1316cb70f` (only its blind space is used)
The runner reads one file of valid messages and writes the three candidate lists below. It has no network, no T code and no access to T's engine or labels; it applies nothing to T.

## 2. Arms on T
- **D:** the primitive-composition search's admitted expressions (training and held-out lineages disjoint, cross-pair control, trailing-byte target), simplest first, then A's order as fallback.
- **A (blind):** the 8,993-candidate blind space in a seeded random order (seed 0 for the counted run), the same fallback for every arm.
- **P (placebo):** the same search on position-shuffled messages, then A's order.
- **BS (oracle), if the key holder can run it:** T's true relation first, then A's order. Without it the room gate is unmeasured and the verdict is capped at "supported, room unmeasured".
Budget: **600,000 message evaluations per task**, charged as in REL-3: a local gate check costs the number of messages the key holder's gate evaluates (charged in full), a sealed submit costs its message count, the discovery search costs its counted evaluations (reported in `arms.json`, charged in full to every task). Sensitivity 4x and 16x.

## 3. Exact command for the key holder
```
python3 -B research/baselines/agent_authored/m12_baselines/relation_experiment3/t_arms/t_arm_runner.py --views VIEWS.jsonl --out arms.json --seed 0
```
VIEWS.jsonl: one object per line {"lineage": "<string>", "hex": "<valid message in hex>"}, from T's valid traffic of one L4 task (at least 3 lineages and 100 messages; the dependency must be a trailing byte of the message). A candidate in arms.json is [toff, expr]; its check on T is: the last byte of a message equals the value of expr on the message (semantics: `primsearch.holds`). The key holder converts each candidate to a T check, runs T's local and sealed gates in the arm's order, stops at the first accepted candidate or the budget, and releases only: per task and arm, accepted within budget (yes or no), evaluations to accept, and the discovery evaluation count.

## 4. Decision rule
As REL-3 (`PREREG_RELATION_EXPERIMENT3.md`, section 4), applied to T's L4 trailing-byte tasks: room gate coverage(BS) - coverage(A) >= 0.30; the claim "search admits the new type and it helps" needs coverage(D) - coverage(A) >= 0.30 with a 95 % bootstrap CI lower bound above 0, and coverage(D) - coverage(P) above 0. With fewer than 20 qualifying T tasks no CI is claimed and the counts are reported as descriptive.

## 5. Limits (stated before the run)
- The vocabulary covers only trailing-byte relations built from sums, xors, even or odd positions, length and one constant; a T dependency outside it (CRC, a checksum in the middle of a message, 16-bit words) will not be found, as K9 showed. The key holder should report how many L4 tasks are trailing-byte tasks.
- The runner takes one task's valid traffic at a time; lineage labels must be real lineages, else the held-out check is weak.
- The counted comparison is only as good as the key holder's gate charges; I accept their numbers.

## 6. Amendment: source of `lineage` (key holder's condition, before any run)
`lineage` in VIEWS.jsonl must come from a field visible in T's public bundle (the traffic the arms may see), never
from the key, the sealed metadata or the labels. If no such public field exists, the runner is fixed first and the
run waits. arms.json stays in custody; only coverage counts are released. Fewer than 20 tasks is descriptive only.
Where the REL-2 post hoc table is quoted later, it keeps the label "NOT registered".
