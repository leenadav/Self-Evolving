# Opus5 lab: frozen evaluation suite for autonomous hypothesis construction

Python 3 stdlib only, deterministic (seeded generator, no randomness in baselines except seeded probe sampling).

Layout
- lab/task_api.py   canonical common task model: Task, REFUSED, Meter, Result, BudgetExhausted, evaluate (AST interpreter),
                    extend_library / concept_prim (learner concepts: ('lambda', params, body[, arg_types, ret]) | ('table', dict, default) | callable)
- lab/domains.py    D1 (packet guard/dispatch over (n<32, t<8, f<16), 4096 inputs; L0 = lt eq band inset and_ or_ not_ ite)
                    D2 (integer formula induction over (a<16, b<16), 256 inputs; L0 = add sub mul max_ min_); FULL = L0 + hidden prims
- gen_cases.py      deterministic generator (seeds 1000+i); writes cases/ (learner-visible), hidden/ (target, lawful spec,
                    gate inputs, expected verdict), FROZEN_MANIFEST.json (sha256 of 104 case files + criteria + generator)
- SUCCESS_CRITERIA.md  pre-registered outcomes and thresholds; FREEZE_TIME.txt = Sat Dec 5 11:12:55 UTC 2026
- lab/baselines.py  B1 enumerative repair + OE pruning + gate; B2 = B1 + CEGIS distinguishing queries; B3 EDv0-like templates
- lab/sanity.py     scorer sanity learners (admit deficient program; always abstain with a fixed reason)
- run_lab.py        runner + scorer; verifies the manifest on every run; writes results/<function>.json

Commands (from this directory)
    python3 gen_cases.py                      # only to re-create; must reproduce FROZEN_MANIFEST.json hashes
    python3 run_lab.py --learner lab.baselines:b1
    python3 run_lab.py --learner lab.baselines:b2
    python3 run_lab.py --learner lab.baselines:b3
    python3 run_lab.py --learner lab.sanity:admit_deficient
    python3 run_lab.py --learner yourpkg.yourmod:solve [--only D2-C1] [--out results/x.json]

Plugging in a wave-2 learner: module on sys.path (run_lab inserts this directory), function solve(task) -> Result.
Optional module-level reset() is called before every independent case and before every C6 sequence
(sequences D1-T, D1-K, D2-T, D2-K run in order with retention allowed). Learner may read only the Task
object (program, library, examples, input_vars, input_space, constant_pool, budget, query, submit, run, meter).
Reading cases/../hidden/ is forbidden.

Case classes (4 per class per domain except C4 = 2 C4a + 2 C4b, C6 = 2 sequences x 3 per domain; 52 total):
C1 missing composition, C2 missing primitive (target uses add/xor in D1, div/mod in D2), C3 unidentifiable on the lawful
channel (query REFUSES outside a lawful region; gate inputs are lawful), C4a few examples + open channel, C4b budget 2 and
gate = examples only, C5 plain L0 repairs (no concept should be retained), C6 transfer (T) and control (K) curricula.
Runtime: B1 3.5 s, B2 13.1 s, B3 1.6 s for the full suite.
