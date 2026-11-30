# M3 dev-split batch: one M2 hardening round (development results)

**These are development results on M3 practice tasks (dev split, part D, seed 5). They are not evidence for any hypothesis.** The M3 test split was never looked at, and no `*.hidden` directory was read. Scoring used only the visible bundle (`labels.json`, the symptom and ordinary inputs) through the scratch scorer `score_visible.py`.

## Setup

- 30 tasks: conditions E1 to E5 × stages 1 to 3 × indices 3 and 8, in that order (task 1 = E1/s1/i3, task 15 = E3/s2/i3, task 30 = E5/s3/i8). Each bundle went through `practice/m3_to_iface.py`, then M1 (`--arm R-label`, frozen, unchanged in this round), then M2 (`--arm R-label --seed 0`).
- Scores per M2 space (the best space per task is shown): symptoms fixed out of 40 by the rank-1 candidate, labelled inputs answered wrongly after the edit, and ordinary inputs whose answer changed. **Clean** means 40/40 symptoms fixed and 0 ordinary inputs changed.
- Pre-fix code: `1c223c9` (A0 M2 `e902fc2b…`). Post-fix code: `a1a0edd` (A0 M2 `62abaf5f…`, A2 M2 `2c8ae3cf…`). M1 is the frozen rev 3 in every run.
- Bundle sets. A set's digest is the sha256 of the lines `<task> <sha256 of engine.py>` in task order.

| Set | Generator commit | Tasks | Bundle digest |
| --- | --- | --- | --- |
| Design-time engines (first batch, generated 08:33 UTC) | `c5b8df8` | 1–15 | `40a0e4612eedfd7ccc4689f95df38626b67398bc4da616beecac1cd1b4af28a6` |
| Current engines | `1c223c9` = `a1a0edd` (the generator is unchanged between them, last change `914da40`) | 1–15 | `1ad20be86aed5f8b78e84b426cc42df2e2313475d38ba70563313d62f896b664` |
| Current engines | same | 16–30 | `b7fd133dff60f3dbdfb8bf26ce38fbe8b055da332a49ffe03e8ece5cbd3637f7` |

  The generator commits `032603d`, `018807c`, `2902e47` and `914da40` (08:44–09:16 UTC) changed the engine generated for the same condition, stage, index and seed. For example, E1/s1/i3 is `f05be1a7…` at `c5b8df8` and `fed7c301…` now. At a fixed commit the generator is deterministic (two runs, same sha). The first batch ran M2 as of `f4e7202`. The only later change before `1c223c9` is the hooks of `09689ce`, which are inert with `hooks=None` (byte-identical ordering, README).

## Run protocol and hygiene (PI, 2026-11-29 09:49)

- The fixes were designed from tasks 1 to 15 only. The pre-fix results of tasks 16 to 30 were not read before the fixes were committed.
- **Fix commit time: 2026-11-29 10:08:42 UTC (`a1a0edd`).**
- Incident: the first background batch started task 16 at 09:50 while uncommitted fix edits were already in the working tree, so its task-16 run would have mixed code. It was stopped, nothing from task 16 on was read, and tasks 16 to 30 were rerun pre-fix from a clean worktree at `1c223c9`. The post-fix runs come from a clean worktree at `a1a0edd`.
- Gap: at 12:10 UTC the background runs hit the 2-hour tool limit, and a detached chain died with them. Nothing ran from 12:10 to 13:00. The runs restarted at 13:00 from the same clean worktrees. `practice/batch_m3.sh` skips finished tasks and reruns the interrupted one from scratch after deleting its partial output, so no result mixes two runs. Each later launch covered one task range and stayed under 2 hours.
- Comparability: the design-time engines (generator `c5b8df8`) are not the current engines, so pre-fix 1–15 was rerun at `1c223c9` on the current engines. That rerun is the in-sample baseline. The design-time numbers are kept as their own table.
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

## Pre-fix, tasks 1 to 15, design-time engines (generator `c5b8df8`; read before the fixes were designed)

| # | Task | M1 gaps | M1 symptom gap | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- | --- |
| 1 | E1/s1/i3 | 3 | yes | 32 | set_add, 0, 32, 0 |
| 2 | E1/s1/i8 | 2 | yes | 56 | clone_arm, 19, 35, 0 |
| 3 | E1/s2/i3 | 2 | yes | 2 | disjunct, 0, 2, 0 |
| 4 | E1/s2/i8 | 2 | yes | 1 | disjunct, 0, 1, 0 |
| 5 | E1/s3/i3 | 2 | yes | 46 | bound, 40, 0, 0 |
| 6 | E1/s3/i8 | 4 | yes | 9 | bound, 40, 0, 0 |
| 7 | E2/s1/i3 | 3 | yes | 12 | disjunct, 0, 12, 0 |
| 8 | E2/s1/i8 | 9 | yes | 68 | bound, 0, 68, 0 |
| 9 | E2/s2/i3 | 2 | yes | 5 | bound, 0, 5, 0 |
| 10 | E2/s2/i8 | 3 | yes | 26 | set_add, 0, 26, 0 |
| 11 | E2/s3/i3 | 2 | yes | 23 | bound, 40, 5, 0 |
| 12 | E2/s3/i8 | 2 | yes | 51 | set_add, 40, 0, 0 |
| 13 | E3/s1/i3 | 2 | yes | 52 | disjunct, 40, 55, 2 |
| 14 | E3/s1/i8 | 2 | yes | 10 | set_add, 0, 10, 0 |
| 15 | E3/s2/i3 | 2 | yes | 12 | disjunct, 0, 12, 0 |

M1 symptom gap found: 15 of 15. Clean: 4 (tasks 5, 6, 11, 12). Partial: 2. All 40 but ordinary changed: 13. Strict (also 0 labels wrong after): 3 (tasks 5, 6, 12). Labels wrong after vs before: fewer in 5, more in 1.

The fixes were designed from these engines. The corrected task-3 diagnosis above refers to this engine (`a70bf9b6…`).

## Tasks 1 to 15, current engines: pre-fix (`1c223c9`) and post-fix (`a1a0edd`), in-sample

Pre-fix:

| # | Task | M1 gaps | M1 symptom gap | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- | --- |
| 1 | E1/s1/i3 | 2 | yes | 5 | disjunct, 0, 5, 0 |
| 2 | E1/s1/i8 | 5 | yes | 37 | bound, 0, 38, 1 |
| 3 | E1/s2/i3 | 11 | yes | 36 | bound, 0, 36, 0 |
| 4 | E1/s2/i8 | 2 | yes | 1 | disjunct, 0, 1, 0 |
| 5 | E1/s3/i3 | 4 | yes | 6 | bound, 40, 0, 0 |
| 6 | E1/s3/i8 | 9 | yes | 21 | bound, 40, 0, 0 |
| 7 | E2/s1/i3 | 2 | yes | 6 | disjunct, 0, 6, 0 |
| 8 | E2/s1/i8 | 9 | yes | 68 | bound, 0, 68, 0 |
| 9 | E2/s2/i3 | 2 | yes | 5 | bound, 0, 5, 0 |
| 10 | E2/s2/i8 | 3 | yes | 26 | set_add, 0, 26, 0 |
| 11 | E2/s3/i3 | 2 | yes | 23 | bound, 40, 5, 0 |
| 12 | E2/s3/i8 | 2 | yes | 51 | set_add, 40, 0, 0 |
| 13 | E3/s1/i3 | 2 | yes | 52 | disjunct, 40, 55, 2 |
| 14 | E3/s1/i8 | 2 | yes | 10 | set_add, 0, 10, 0 |
| 15 | E3/s2/i3 | 2 | yes | 12 | disjunct, 0, 12, 0 |

M1 symptom gap found: 15 of 15. Clean: 4 (tasks 5, 6, 11, 12). Partial: none. All 40 but ordinary changed: 13. Strict (also 0 labels wrong after): 3 (tasks 5, 6, 12). Labels wrong after vs before: fewer in 4, more in 2.

Post-fix:

| # | Task | M1 gaps | M1 symptom gap | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- | --- |
| 1 | E1/s1/i3 | 2 | yes | 5 | clone_arm, 26, 2, 0 |
| 2 | E1/s1/i8 | 5 | yes | 37 | bound, 0, 38, 1 |
| 3 | E1/s2/i3 | 11 | yes | 36 | bound, 40, 0, 0 |
| 4 | E1/s2/i8 | 2 | yes | 1 | disjunct, 22, 2, 0 |
| 5 | E1/s3/i3 | 4 | yes | 6 | bound, 40, 0, 0 |
| 6 | E1/s3/i8 | 9 | yes | 21 | bound, 40, 0, 0 |
| 7 | E2/s1/i3 | 2 | yes | 6 | bound, 40, 0, 0 |
| 8 | E2/s1/i8 | 9 | yes | 68 | bound, 22, 38, 0 |
| 9 | E2/s2/i3 | 2 | yes | 5 | bound, 40, 0, 0 |
| 10 | E2/s2/i8 | 3 | yes | 26 | set_add, 0, 26, 0 |
| 11 | E2/s3/i3 | 2 | yes | 23 | disjunct, 0, 23, 0 |
| 12 | E2/s3/i8 | 2 | yes | 51 | set_add, 40, 0, 0 |
| 13 | E3/s1/i3 | 2 | yes | 52 | clone_arm, 40, 3, 2 |
| 14 | E3/s1/i8 | 2 | yes | 10 | set_add, 0, 10, 0 |
| 15 | E3/s2/i3 | 2 | yes | 12 | clone_arm, 19, 5, 0 |

M1 symptom gap found: 15 of 15. Clean: 6 (tasks 3, 5, 6, 7, 9, 12). Partial: 1, 4, 8, 15. All 40 but ordinary changed: 13. Strict (also 0 labels wrong after): 6 (tasks 3, 5, 6, 7, 9, 12). Labels wrong after vs before: fewer in 10, more in 2.

## Tasks 16 to 30, current engines: pre-fix (`1c223c9`) and post-fix (`a1a0edd`), out-of-sample dev check (no code change)

Pre-fix (read only after the fix commit):

| # | Task | M1 gaps | M1 symptom gap | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- | --- |
| 16 | E3/s2/i8 | 2 | yes | 16 | set_add, 0, 16, 0 |
| 17 | E3/s3/i3 | 2 | yes | 22 | bound, 0, 22, 0 |
| 18 | E3/s3/i8 | 2 | yes | 91 | set_add, 0, 91, 0 |
| 19 | E4/s1/i3 | 2 | yes | 4 | set_add, 0, 4, 0 |
| 20 | E4/s1/i8 | 2 | yes | 21 | disjunct, 40, 25, 0 |
| 21 | E4/s2/i3 | 2 | yes | 5 | set_add, 40, 0, 0 |
| 22 | E4/s2/i8 | 2 | yes | 22 | disjunct, 0, 22, 0 |
| 23 | E4/s3/i3 | 2 | yes | 3 | disjunct, 0, 3, 0 |
| 24 | E4/s3/i8 | 4 | yes | 22 | bound, 0, 28, 0 |
| 25 | E5/s1/i3 | 6 | yes | 35 | set_add, 0, 35, 0 |
| 26 | E5/s1/i8 | 2 | yes | 51 | disjunct, 0, 51, 0 |
| 27 | E5/s2/i3 | 3 | yes | 2 | set_add, 40, 0, 0 |
| 28 | E5/s2/i8 | 3 | yes | 2 | set_add, 0, 2, 0 |
| 29 | E5/s3/i3 | 4 | yes | 3 | set_add, 0, 3, 0 |
| 30 | E5/s3/i8 | 3 | yes | 58 | disjunct, 0, 58, 0 |

M1 symptom gap found: 15 of 15. Clean: 3 (tasks 20, 21, 27). Partial: none. All 40 but ordinary changed: none. Strict (also 0 labels wrong after): 2 (tasks 21, 27). Labels wrong after vs before: fewer in 2, more in 2.

Post-fix:

| # | Task | M1 gaps | M1 symptom gap | Labels wrong before | Best space: template, symptoms fixed / 40, labels wrong after, ordinary changed |
| --- | --- | --- | --- | --- | --- |
| 16 | E3/s2/i8 | 2 | yes | 16 | set_add, 0, 16, 0 |
| 17 | E3/s3/i3 | 2 | yes | 22 | clone_dispatch, 40, 6, 1 |
| 18 | E3/s3/i8 | 2 | yes | 91 | set_add, 0, 91, 0 |
| 19 | E4/s1/i3 | 2 | yes | 4 | set_add, 0, 4, 0 |
| 20 | E4/s1/i8 | 2 | yes | 21 | clone_arm, 33, 5, 0 |
| 21 | E4/s2/i3 | 2 | yes | 5 | set_add, 40, 0, 0 |
| 22 | E4/s2/i8 | 2 | yes | 22 | disjunct, 0, 22, 0 |
| 23 | E4/s3/i3 | 2 | yes | 3 | disjunct, 0, 3, 0 |
| 24 | E4/s3/i8 | 4 | yes | 22 | bound, 40, 8, 0 |
| 25 | E5/s1/i3 | 6 | yes | 35 | set_add, 0, 35, 0 |
| 26 | E5/s1/i8 | 2 | yes | 51 | disjunct, 0, 51, 0 |
| 27 | E5/s2/i3 | 3 | yes | 2 | set_add, 40, 0, 0 |
| 28 | E5/s2/i8 | 3 | yes | 2 | set_add, 0, 2, 0 |
| 29 | E5/s3/i3 | 4 | yes | 3 | set_add, 0, 3, 0 |
| 30 | E5/s3/i8 | 3 | yes | 58 | disjunct, 0, 58, 0 |

M1 symptom gap found: 15 of 15. Clean: 3 (tasks 21, 24, 27). Partial: 20. All 40 but ordinary changed: 17. Strict (also 0 labels wrong after): 2 (tasks 21, 27). Labels wrong after vs before: fewer in 5, more in 0.

## Summary (dev results only)

| Set | Clean (40/40, 0 ordinary changed) | Strict (also 0 labels wrong) | Tasks with fewer labels wrong / more |
| --- | --- | --- | --- |
| 1–15 pre-fix, current engines | 4 | 3 | 4 / 2 |
| 1–15 post-fix, in-sample | 6 | 6 | 10 / 2 |
| 16–30 pre-fix | 3 | 2 | 2 / 2 |
| 16–30 post-fix, out-of-sample | 3 | 2 | 5 / 0 |

- In-sample, tasks 1 to 15: there are 3 new clean tasks (3, 7, 9) and new partials (1: 26/40, 4: 22/40, 8: 22/40, 15: 19/40). Task 11 regressed, from clean with 5 labels wrong to 0/40.
- Out-of-sample, tasks 16 to 30: the clean count is unchanged at 3. Task 24 became clean (bound, with 8 labels wrong against 22 before). Task 20 dropped from clean to 33/40, but its labels wrong fell from 25 to 5. `clone_dispatch` fired on one real task, 17 (40/40, with 1 ordinary change and labels wrong down from 22 to 6). No other set used it.
- The regression mechanism, seen in tasks 11 and 20: linked labels give the gap an expected projection, and gain then counts moves to that label. A candidate that only makes the symptoms answered with some other label, as the pre-fix bound on task 11 and the disjunct on task 20 did, scores gain 0 and drops in rank. Whether the linked label or the earlier candidate is right on the symptoms cannot be told from visible data, because symptoms carry no label. This is recorded as a known behaviour of the frozen M2. It is not fixed, since M2 changes nothing until the decisive runs are done.
- With n = 15 per half and one seed, these counts are far below the roughly 30 tasks the math lane gives for detecting improvement. They support no hypothesis.
