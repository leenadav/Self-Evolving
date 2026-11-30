# Addendum F-A1 to Amendment F: the rate counter (clarification, committed before any F draw)

Math lane, 30 Nov 2026, from the CF's note on merged Amendment F (7080cec4, file sha 1d80d8e7…). It changes no arm,
no code of F.3 and no reading of F.6 other than the scope of the rate claim. F's file is unchanged; this addendum is
read with it.

## The loophole
The guard admits an atom only if it accepts at most |C_t|/16 near-misses. For 4 ≤ |C_t| ≤ 15 that means **zero**
accepted. F.5's "rejected by rate (|C_t| ≥ 4, more than 1/16 accepted)" therefore counts zero-accept rejections, and
F.6 would let one such rejection (say at |C_t| = 6) license a claim about the 1/16 rate. The rate parameter is not
tested below |C_t| = 16.

## Clarification
1. **Counters** (carry_g and placebo_g, cycles 2 to 4), released as counts per pool and pooled, replacing F.5's
   size and rate pair:
   - rejected by size: |C_t| < 4;
   - **rejected by zero-accept**: 4 ≤ |C_t| ≤ 15 and at least one near-miss accepted;
   - **rejected by rate**: |C_t| ≥ 16 and more than |C_t|/16 accepted.
2. **Claims (F.6).** The rate rule may be claimed only if rejected-by-rate ≥ 1 under this definition **and** the
   paired wrong-removed count includes at least one such rejection. Otherwise only the size rule and zero-accept may
   be claimed, each only if its own rejections appear among the wrong removed.
3. **Pairing before release.** The key holder computes "wrong removed, by reason (size, zero-accept, rate)" under this
   definition before any total is released, and records the sha256 of that output in the custody record (this is
   F.6's rate-pairing sha).
4. **Code.** `carryover_f.py` (aca07aec…) counts by the old definition: its `rejected_rate` is every rejection with
   |C_t| ≥ 4. Its output keeps the per-evaluation guard log (|C_t|, accepted count, task, cycle, arm), so the split is
   a post-processing step, `carryover_f_split.py` (sha256 below), run by the key holder on F2's output:
   `env -i python3 -B carryover_f_split.py --in carry_f_P.json --out carry_f_split_P.json`. The released counters and
   the pairing come from that file. `carryover_f.py`'s own `rejected_rate` is not released. Where a carry_g task has
   several rejections, the pairing takes the reason of the first one logged, which the script's docstring states.
   The script asserts that every logged evaluation agrees with the guard (admitted: |C_t| ≥ 4 and at most |C_t|/16
   accepted; zero-accept rejections have at least one accepted; rate rejections more than |C_t|/16) and that no task
   id repeats within an arm; a failed assert aborts the run, and the custody record says so.
5. **Unlogged.** `wrong_removed_by_reason["unlogged"]` (a wrong use removed with no logged rejection) is released
   too. A nonzero value means the pairing is not reportable, and no claim by reason is made.

Shas are restated at F-A1's merge commit, as for F.

| File | sha256 |
|---|---|
| carryover_f_split.py | 6f47bbb1c1b92dba6b458721e6f92a2e7a907c317010f903c71dc7071778b5d3 |

On the demo replay of `carryover_f.py`, the split gives carry_g: 4 admitted, 1 rejected by size, 0 by zero-accept,
0 by rate. The one wrong use removed was removed by size.
