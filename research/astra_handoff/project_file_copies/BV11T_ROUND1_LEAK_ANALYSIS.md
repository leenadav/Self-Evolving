# B-V11T round 1: which statistic carries the leak, and a generator invariant (math lane, 30 Nov 2026)

**Data used.** The round-1 main draw only: seeds 50001 to 50200, `/mnt/project-files/bv11t_main_draw/out/rows.jsonl`
with its gap_index, plus each task's `engine.py` and `probes_train.jsonl`. The ranker functions are those of the
registered `b_v11t.py` at acd6487. Round-2 seeds were not touched. Nothing under `out/keyholder` and no
probes_holdout or oracle file was read.

## 1. The leak is the gap line's truth rate
r_i is the share of probes_train on which condition line i is true.

| Statistic (200 tasks) | Gap line | Non-gap lines |
|---|---|---|
| r_i, median | 0.006 (47.5% exactly 0) | lowest non-gap line in a task: median 0.178 |
| Gap is the lowest-r line of its task | 190 of 200 | |
| Gap is below every sibling line in its own rule | 200 of 200 | |
| Non-gap lines with r within ±0.02 of the gap's | 0 in 95% of tasks | |
| c_i = P(line true \| its rule's other lines true), median | 0.0 | 1.0 by construction |
| Gap is the lowest-c line | 198 of 200 | |

**Mechanism.** The gap is an over-strict condition, such as an extra byte equality. probes_train is generated from
the true behaviour, so the rule's real positives fail the gap line, while every non-gap line holds on all of its
rule's positives. So the gap line is almost never true. It is also the only line that is false on probes where the
rest of its rule is true. That second fact, c, is the stronger leak.

**A fix that matches only r leaves c intact.** For example, adding rules with small label shares so that some lines
have low r does not change c. A round-2 traffic-only ranker on c would then still find the gap at about 0.99.

## 2. Proposed invariant (generic and scorer-independent)
The invariant is defined on the engine text and the shown probe set only, never on any ranker.

**I1, matched one-line-violation counts.** For each rule R and each of its condition lines i, let v_i be the number
of shown probes on which line i is false and every other line of R is true. The generator makes v_i equal across the
lines of R, within a ratio of 1.5 between the largest and the smallest. The gap line's v counts its rule's real
positives.

In practice this means near-miss probes, which are oracle-labelled and so are negatives for non-gap lines, are drawn
for every line of every rule, in the number the gap's rule has positives. The traffic then shows "siblings true, this
line false" equally often for every line. Only the labels tell which of those probes should have matched. Labels are
what the learner may use and what the traffic-only leg may not, so the task stays learnable from labelled data and
not from traffic alone.

**I2, matched marginal truth rates.** For every line i, |r_i − r_g| ≤ 0.05 for at least 3 non-gap lines in the same
task. I1 plus equal rule shares gives most of this. I2 also catches under-strict gaps, whose r would sit above their
siblings.

**I3, self-check before release, on the generator's own dev draw.** Use fresh dev seeds, never the registered
round-2 seeds. For each declared per-line statistic S in {r, |r − median r|, c, v}, report the gap line's rank under
S. The draw is acceptable only if, for every S, P(gap is ranked first) ≤ 1/M_eff + 0.05. M_eff is the median number
of lines per task, which is 13 here, so 1/M_eff is about 0.08. Like Δ_struct, I3 is computed on the generator's
output and gates the generator, not the experiment.

## 3. Limits
- **Not full protection.** I1 to I3 cover per-line statistics of order 1 and 2 (marginal and conditional on the
  siblings). A ranker that uses higher-order structure, such as which byte values co-occur on the violating probes,
  could still find a gap. No invariant can block every traffic statistic and keep the gap learnable from traffic plus
  labels, so the family of statistics must be named in the B-V11T spec, as above.
- **Near-misses cost probes.** I1 multiplies the near-miss count by about the number of lines per rule. Holding
  probes_train at its current size would thin the positives, so the size should be fixed in the spec, not tuned
  after a draw.
- **Non-equality gaps.** 35 of 200 gaps are not literal equalities. I1 applies to them unchanged, but the planted
  marker control covers literal equalities only, so the CF's strong-leak-only caveat still applies.
