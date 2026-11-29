# M3 dev-split batch: one M2 hardening round (development results)

**These are development results on M3 practice tasks (dev split, part D, seed 5). They are not evidence for any hypothesis.** The M3 test split was never looked at, and no `*.hidden` directory was read. Scoring used only the visible bundle (`labels.json`, the symptom and ordinary inputs) through the scratch scorer `score_visible.py`.

## Setup

- 30 tasks: conditions E1 to E5 × stages 1 to 3 × indices 3 and 8, in that order (task 1 = E1/s1/i3, task 15 = E3/s2/i3, task 30 = E5/s3/i8). Each bundle went through `practice/m3_to_iface.py`, then M1 (`--arm R-label`, frozen, unchanged in this round), then M2 (`--arm R-label --seed 0`).
- Scores per M2 space (the best space per task is shown): symptoms fixed out of 40 by the rank-1 candidate, labelled inputs answered wrongly after the edit, and ordinary inputs whose answer changed. **Clean** means 40/40 symptoms fixed and 0 ordinary inputs changed.
- Pre-fix code: `1c223c9` (A0 M2 `e902fc2b…`). Post-fix code: `a1a0edd` (A0 M2 `62abaf5f…`, A2 M2 `2c8ae3cf…`).

## Run protocol and hygiene (PI, 2026-11-29 09:49)

- The fixes were designed from tasks 1 to 15 only. The pre-fix results of tasks 16 to 30 were not read before the fixes were committed.
- **Fix commit time: 2026-11-29 10:08:42 UTC (`a1a0edd`).**
- Incident: the first background batch started task 16 at 09:50 while uncommitted fix edits were already in the working tree, so its task-16 run would have mixed code. It was stopped, nothing from task 16 on was read, and tasks 16 to 30 were rerun pre-fix from a clean worktree at `1c223c9`. The post-fix runs come from a clean worktree at `a1a0edd`.
- Tasks 1 to 15 post-fix are **in-sample**. Tasks 16 to 30 post-fix are an **out-of-sample dev check**: they run later with no code change and are compared with their own pre-fix numbers.

## Blind spots and the fixes (all domain-agnostic)

| Blind spot | Fix | Mechanism |
| --- | --- | --- |
| (a) A missing family needs a two-site edit, a new handler plus its dispatch entry | `clone_dispatch` template | It copies a handler named in a `LIT: name` table as `<name>_m2`, prints the expected projection, and adds the gap's value to the table. Keys of dispatch tables also join the site literals. It needs an expected label. |
| (b) The type field is not at a fixed small offset | End-relative offsets | Traffic fields and byte signatures also read offsets −16 to −1, counted from the input's end. |
| (c) No expected label for the gap | Linked labels | When the gap's own inputs carry no label, it takes the label shared by labelled inputs that give the same bad projection and match the gap's byte signature. At least 2 such inputs are needed, with ≥ 80 % agreement, and only when labels agree with handled projections. `knowledge.json` records `expected_projection_source`. |
| (e) A range bound on a varying field (found on task 3, E1/s2/i3, an in-sample task) | Field bound values | For a `<`, `<=`, `>` or `>=` site bound, a field where at least 80 % of gap inputs sit just past it (within max(4, bound/4)) gives the value that moves the bound past all of them. |
| (d) M1 adds extra gaps made of ordinary inputs | **Not fixed** | This is a known M1 limitation (the unlabelled-ordinary R-none behaviour). M1 stays frozen. |

Nothing is keyed to protocol names or to D0 specifics. The constants (16 end offsets, 80 % shares) are structural and were not tuned against any task.

Correction: in the first report to the PI, task 3 was called a missing family (blind spot a). That was wrong. Its handler exists, and the 40 symptoms fail a count bound (values 44 to 49 against `<= 43`). Fix (e) came from this task. Fix (a) is covered by a toy test; whether it fires on a real task is reported below.

## Pre-fix, tasks 1 to 15 (read before the fixes were designed)

| # | Task | M1 gaps | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- |
| 1 | E1/s1/i3 | 3 | 32 | set_add, 0, 32, 0 |
| 2 | E1/s1/i8 | 2 | 56 | clone_arm, 19, 35, 0 |
| 3 | E1/s2/i3 | 2 | 2 | disjunct, 0, 2, 0 |
| 4 | E1/s2/i8 | 2 | 1 | disjunct, 0, 1, 0 |
| 5 | E1/s3/i3 | 2 | 46 | bound, 40, 0, 0 |
| 6 | E1/s3/i8 | 4 | 9 | bound, 40, 0, 0 |
| 7 | E2/s1/i3 | 3 | 12 | disjunct, 0, 12, 0 |
| 8 | E2/s1/i8 | 9 | 68 | bound, 0, 68, 0 |
| 9 | E2/s2/i3 | 2 | 5 | bound, 0, 5, 0 |
| 10 | E2/s2/i8 | 3 | 26 | set_add, 0, 26, 0 |
| 11 | E2/s3/i3 | 2 | 23 | bound, 40, 5, 0 |
| 12 | E2/s3/i8 | 2 | 51 | set_add, 40, 0, 0 |
| 13 | E3/s1/i3 | 2 | 52 | disjunct, 40, 55, 2 |
| 14 | E3/s1/i8 | 2 | 10 | set_add, 0, 10, 0 |
| 15 | E3/s2/i3 | 2 | 12 | disjunct, 0, 12, 0 |

M1 found the symptom gap in 15 of 15. Clean: 4 of 15 (tasks 5, 6, 11, 12). Partial: task 2 (19/40). All 40 fixed but not clean: task 13 (2 ordinary changes).

## Post-fix, tasks 1 to 15 (in-sample)

Pending (run in progress from `a1a0edd`).

## Pre-fix, tasks 16 to 30 (read after the fix commit)

Pending (run in progress from `1c223c9`).

## Post-fix, tasks 16 to 30 (out-of-sample dev check, no code change)

Pending.
