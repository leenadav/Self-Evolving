# Prereg: net-greedy two-edit closure on the open T demo tasks (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `net_greedy.py` are hashed in `PREREG_NET_GREEDY.sha256` and committed before any run. Inputs, exclusions and isolation are the same as in `PREREG_TWO_EDIT.md`: the public demo pool only, and no oracle, claims, index or sealed file.

## 1. Question
Greedy closure (#257) requires the first edit to be *clean*, breaking no probe T already gets right. 52 of the 68 open tasks have no clean partial. Does relaxing this to **any edit that lowers the total training disagreements** (hill-climbing on training error, beam 5), followed by one more full search, reach them? And what does that cost in holdout generalisation?

## 2. Predictions (before any run)
- P1: net-greedy covers (train and holdout) **at least 5** of the 68 open tasks, and at least 3 of them have no clean partial.
- P2: the holdout pass rate of net-greedy fixes that pass training is **lower than greedy's 31/31 and at most 0.9**. Breaking correct probes and repairing them fits training more loosely.
- P3: it overlaps the lifted-pair run (`PREREG_LIFTED.md`) on fewer than half of the tasks that either one covers. The two reach different gaps.

## 3. What it would mean
- P1 and P2 together: hill-climbing reaches further but generalises worse, so a composition operator in M2 should keep the clean rule as its default.
- A miss on P1: the remaining demo gaps need edit kinds outside rev 1. That is a grammar question, not a search question.
