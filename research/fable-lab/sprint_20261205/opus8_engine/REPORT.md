# Opus 8 - tiny deterministic domain-agnostic concept-formation engine (sprint 2026-12-05)
Status: COMPLETE. Main runs input seed 1; robustness seeds 2,3,4 in seeds.json (python3 seeds.py, ~35 s). All numbers raw counts from results.json / decisive.json.
Reproduce (~40 s, stdlib only): `cd research/fable-lab/sprint_20261205/opus8_engine && python3 run.py && python3 decisive.py`

## What was built (engine.py core knows no domain)
1. Bounded enumeration: typed bottom-up by program size, observational-equivalence (OE) pruning over the input vector
   (train inputs + lawful probe inputs; inputs only, labels never). Cost unit ev = one primitive application over the
   input vector; a learned op costs its inlined body size per application (no hidden cost).
2. Escalation + verdict: phase 1 budget B=1500 ev; on exhaustion of budget, phase 2 to B+E=6000 ev (generic: same search,
   more budget). Verdict per failure: `BUDGET-LIMITED (inconclusive)` or `INSUFFICIENT (PROVED by exhaustion of size<=15)`.
3. Abstraction: deterministic anti-unification (Plotkin-style) of subtrees of the newest admitted solution with subtrees
   of earlier solutions of other tasks (corpus first rewritten with current library); <=2 typed holes, >=3 body nodes;
   utility = description-length reduction on corpus = sum matches*(P-1) - P, must be >0 and occur in >=2 tasks; add best 1.
   Cost counted in au (node comparisons), charged 1 au = 1 ev in totals.
4. Retention: evict an entry with 0 verified reuse (use in an admitted solution of a later task not among its sources)
   within W=8 tasks; cap LMAX=6 (evict lowest reuse). Ablation keepall: no eviction, no cap, up to 3 adds/step.
5. Admission: candidates = all OE-distinct programs consistent with known labels at sizes s_first..s_first+1; greedy
   distinguishing query (min worst-case surviving group) on probe inputs via charged oracle, Q=3; abstain if still
   inseparable. Test labels (12 inputs/task) are harness-only (correctness), never reach the learner.
Domains (domains.py): ARITH (x,y ints; add/sub/mul; terminals x,y,1) and STR (s,t strings; upper/lower/first/rest/rev/cat;
terminals s,t,'.','-'). Curricula: shared (24 arith tasks planting sq1(a)=a*a+1 and dd(a,b)=(a+b)(a-b); 21 str tasks planting
cap(a)=Upper(first a)+lower(rest a) and wrap(a)='-'+a+'-'), orders easy-first / hard-first / seeded shuffle; control (seeded
random trees, same size profile); once (control with one shared-concept task inserted). Seeded RNG only in curricula/inputs.

## Main results
DECISIVE QUESTION: does the engine solve, within budget, a task that plain enumeration over supplied primitives cannot solve
within the same TOTAL compute? **YES (EXPERIMENTALLY SUPPORTED, 1 seed, curriculum-dependent)**. decisive.py gives plain
enumeration the learner's ENTIRE curriculum compute (search ev + abstraction au) on ONE task:
- arith easy-first (learner total 108,924): plain FAILS on sq1(sq1(x)) [size 13], dd(sq1(x),y) [15], sq1(dd(x,y)) [17];
  learner solved them (test-correct) with 1,506 / 5,994 / 5,999 ev on the task.
- arith shuffle1 (total 103,639): plain FAILS on the same 3 tasks; learner 157 / 5,995 / 4,288 ev.
- str easy-first (total 107,972): plain FAILS on wrap(wrap(s)) [9]; learner 840 ev.
- All other learner-only wins (6 arith easy-first, 4 shuffle1, 1 str) ARE solvable by plain enumeration with the pooled
  total (15,878-105,612 ev): those are budget-allocation wins, not capability wins.

See table.md (full) and concepts.md (per-concept accounting). Summary (correct/n, total compute):
| curriculum | learn | noabs (same per-task budget) | base_equal_total (budget=learn_total/n) | keepall | noquery (false adm) |
|---|---|---|---|---|---|
| arith easy-first | 24/24, 108,924 | 15/24, 105,147 | 15/24 | 24/24 | 24/24 (0) |
| arith shuffle1 | 23/24, 103,639 | 15/24 | 15/24 | 22/24 | 23/24 (0) |
| arith hard-first | 15/24, 99,878 | 15/24 | 15/24 | 15/24 | 15/24 (0) |
| arith control | 18/24, 61,896 | 18/24, 45,495 | 18/24 | 17/24 | 18/24 (0) |
| arith once | 17/24, 67,732 | 17/24, 51,491 | 17/24 | 16/24 | 17/24 (0) |
| str easy-first | 6/21, 107,972 | 4/21, 125,820 | 4/21 | 6/21 | 6/21 (0) |
| str shuffle1 | 4/21 | 4/21 | 4/21 | 4/21 | 4/21 (0) |
| str hard-first | 4/21 | 4/21 | 4/21 | 4/21 | 4/21 (0) |
| str control | 20/21, 25,660 | 20/21, 25,303 | 19/21 | 20/21 | 19/21 (1) |
| str once | 19/21, 31,504 | 19/21, 31,195 | 18/21 | 19/21 | 18/21 (1) |

Claims:
- C1 EXPERIMENTALLY SUPPORTED: sq1 = add(1, mul(#0,#0)) was formed autonomously from tasks {x*x+1, y*y+1} by anti-unification
  (holes typed, shared hole from the repeated (x,y) pair); 18 later verified reuses, all 18 test-correct (easy-first);
  formed at task 10 in hard-first and at task 2 in shuffle1. wrap formed in str (4 reuses).
- C2 EXPERIMENTALLY SUPPORTED: gains come from curriculum ORDER (supplied knowledge): hard-first gives 0 gain in both domains
  (15=15, 4=4); the concept must first be solved by base search in >=2 small tasks.
- C3 FALSIFIED (for this engine): "abstraction discovers the planted shared concept". cap (6 nodes, 4 ops) was NEVER formed:
  no instance is reachable by base search within 6,000 ev, so there is nothing to anti-unify. Bootstrapping barrier
  (same as DreamCoder/EC): a concept is learnable only if its small instances are already solvable.
- C4 EXPERIMENTALLY SUPPORTED: negative transfer on control curricula is in COMPUTE, not solved count, under retention:
  arith control +36% ev (61,896 vs 45,495), once +32%; 6 junk entries formed on arith control, 0 reused, 3 evicted.
  Without retention (keepall) solved count drops by 1 on arith control, once and shuffle1: growth hurts (small n).
- C5 FALSIFIED as an insufficiency detector: 0 of 50 runs x ~22 tasks produced an exhaustive INSUFFICIENT verdict; every
  failure is BUDGET-LIMITED (inconclusive). In these domains the engine cannot distinguish "language lacks the concept" from
  "budget too small" - escalation is just more budget. Step (1) of the sprint question is NOT met by this engine.
- C6 weak: distinguishing queries were used 2 times in total (str control/once) and prevented 2 false admissions
  (noquery ablation: 1+1 false admissions). 0 abstentions. Candidate windows rarely held competitors (OE over 10 inputs).
- Cost of verification window: the learner escalated on 18/24 arith easy-first tasks because collecting candidates at
  s_first+1 eats budget; so per-task savings are modest (L1 net saving vs noabs over reuse tasks only 4,663 ev lower bound).

## Seed robustness (seeds.py -> seeds.json; input seeds 2,3,4; curricula fixed)
- arith easy-first: learn 24/24 vs noabs 15/24 on all 3 seeds; capability wins (plain fails with learner's full total
  ~108.9k) = 3 of 9 learner-only wins on every seed. str easy-first: 6/21 vs 4/21, capability wins 1 of 2 on every seed.
- hard-first: 0 gain on every seed (arith 15=15, str 4=4). control: equal solved counts (arith 18=18, str 20=20) and
  +36% compute (61,896-62,402 vs 45,495) on every seed. -> C1, C2, C4 replicate on 4 input seeds (EXPERIMENTALLY SUPPORTED).
- False admissions appear on other seeds in BOTH learn and noabs (str control s2: 1/1; arith hard-first s3: 1/1; arith
  control s4: 1/1; str easy-first s4: noabs 1, learn 0): queries did not catch them (lone candidate, or true program outside
  the s_first+1 window / OE-equal on all probe inputs). Admission without a competitor is the residual false-admission channel.

## Bootstrapping-barrier probe (stepping.py; str only, seed 1)
- 4 stepping stones (upper(first a), lower(rest a), a in s,t) prepended: learn 10/25 vs noabs 8/25 (109,802 vs 127,584).
  cap still NOT formed: 2-node patterns are blocked by the supplied min-body=3 rule AND by DL utility (2 instances of a
  2-node pattern give utility 2*1-2=0).
- Variant `--min2` (min-body 2, 3 instances of each stone): learn 12/26 vs noabs 10/26 (117,954 vs 130,702). The 2-node
  entries were formed, then EVICTED (L1@10, L2@13) with 0 verified reuse within W=8; cap still not formed.
  Diagnosis (EXPERIMENTALLY SUPPORTED, 1 seed): the supplied thresholds (min-body, DL utility, retention window W) jointly
  decide which concepts can ever exist; the curriculum (supplied) has to bridge the reachability gap. OPEN: why cap(s) was
  not solved after L1/L2 existed (not analysed before deadline).
- Determinism check: full run.py re-executed after code edits; all 50 condition summaries identical to table.md.

## Honest accounting
Supplied: base ops, terminals incl. constants 1 '.' '-', types, size-ordered search and op order, OE rule, budgets
(B,E,Q,DELTA), abstraction rule (anti-unification, hole/size limits, DL utility), retention rule (W, LMAX), the curricula
and their planted concepts (designed by me), all orderings. Acquired: only library definitions (concepts.md): e.g. arith
easy-first L1 sq1 (sources 0,1; reuse 18), L2 x*sq1(#0) (reuse 2), L3 sq1(#0)-sq1(#1) (reuse 5), L4 sq1(x+#0) (reuse 1),
L7 (0, pending), evicted L5, L6. Abstraction cost: 8,460 au (easy-first) = 7.8% of total compute.

## Prior art (closest; no novelty claimed)
DreamCoder (Ellis et al. 2021), EC (Dechter et al. 2013), Stitch (Bowers et al. 2023), babble (Cao et al. 2023),
anti-unification (Plotkin 1970), OE pruning (Udupa et al. 2013; Albarghouthi et al. 2013), distinguishing inputs /
oracle-guided synthesis (Jha et al. 2010). This is a tiny deterministic re-implementation with full cost accounting.

## Unfinished / OPEN
Curriculum seeds not varied (only input seeds); no third domain (Boolean); DELTA/Q sensitivity; cap bootstrapping fix (e.g., sub-goal tasks) untested;
an insufficiency signal stronger than budget exhaustion remains OPEN.
Files: engine.py, domains.py, run.py, decisive.py, results.json, decisive.json, table.md, concepts.md, run_full.log, seeds.py, seeds.json, stepping.py, stepping.json, stepping_min2.json.
