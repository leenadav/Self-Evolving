# Reference solver for taskgen/2 gates (d) and (d0) (independently agent-authored, not human-authored)

Built to the agreement with the CF (30 Nov 17:42Z): deterministic, no LLM, standard library only; reads only `engine.py` and `probes_train.jsonl`; never a key, claims, oracle, holdout, declared list, V, plan or any taskgen/2 spec. The grammar comes only from the PUBLIC FORM style of the dev pool (`ecum_dev_pool`, taskgen/1 tasks). **Frozen after the hash is recorded: no edit after the first taskgen/2 dev draw, whatever the gate says.**

## Interface (all the Engineer needs)
- `solve(task_dir, store, cap)` -> `{cost, censored, accepted, n_candidates}`; cost = position of the first candidate that builds and agrees with all training probes, censored at the cap Q (a censored task costs Q).
- `gate_costs(task_dir, matched, mismatched, oracle, cap)` -> the four arms FRESH (empty store), matched, mismatched, ORACLE. Censored tasks count at the cap for both arms being compared (rev 5's charged cost and censoring).
- A store is a list of descriptors `{"family": F, "w": W}`; F in const, set, range, lenrel, mask, fieldeq, indirect, drop, add; W in u8, u16le, u16be, sl. `fix_descriptor(old_body, new_body)` classifies an earlier fix. The ORACLE store comes from the Engineer, built from the dev draw's declared primitives (public dev draw only); the solver never reads declared lists. The Engineer's mapping from `atom_kind` to a descriptor is the Engineer's and is not in this file.
- Arm order = the frozen store-first interleave at w = 1/2 (`rnd/ecum/interleave.py`, sha pinned 6a0f711c), so a candidate at COLD position p is checked at position <= 2p whatever the store holds; an empty store is COLD.

## What it does and does not cover
COLD order: only blocks of labels implicated by a training probe the unedited engine gets wrong (predicted or true label) are edited; lines in file order, then family order, then parameter order; an edit applied to all identical FORMs of the implicated blocks comes before each alone; clause additions (length relations, tail-byte constants, xor/sum checksums) come after every edit. A fix outside the grammar (e.g. a TLV count, a 16-bit checksum, a constant value never seen in a probe) is **censored at the cap**. That outcome is a reading of the gate (low H, NOT TESTED (design)), never a reason to extend the grammar after the first dev draw.

## Self-test and dev-pool run (public dev pool only; taskgen/1 tasks, not taskgen/2)
`python3 -B refsolver.py --self-test [--pool /mnt/project-files/ecum_dev_pool/pool]`. On a hand-made toy: ORACLE <= matched <= FRESH (7 <= 7 <= 231), mismatched within the 2x guard (197), matched equals mismatched when the two stores are identical, the cost is identical over repeated runs, censoring at cap Q (cap 3 gives cost 3, censored). On the 160 dev-pool tasks with cap 4096: **114 solved, 46 censored, median cost 1827** (a task that is censored counts 4096 in that median). A diagnostic against the dev-pool oracles (not used by the solver) found a single-fix match inside the grammar for 128 of 160 tasks, 109 of them at a position within 4096 (the rest of the 46 censored tasks are tasks the grammar cannot express or places past the cap, e.g. multi-clause or TLV and 16-bit checksum fixes).

## Scope of the reading (to be stated in the taskgen/2 spec, CF point 7)
(d0)'s H and (d)'s gain are measured WITH THIS SOLVER. They are a proxy for the arms' real cost. The relation between this solver's H and the pilot arms' H is not checked, and (d0)'s "65% SELF of ORACLE" assumption is not tested by it. The cap Q is rev 5's; this file does not set it (the dev-pool run above uses 4096 for reporting only).

## Before the dev draw (CF, 30 Nov 18:00Z; README-only addition, `refsolver.py` unchanged, sha 62fb5c59… stays)
1. taskgen/2's primitive atoms (feq, lenrel, sum8, mask_eq, lt_field) may fall outside this grammar; 16-bit checksums and multi-clause fixes are censored. The dev run reports, **per atom kind: the censored share, the FRESH cost and the ORACLE cost**. A kind censored for every arm reads "NOT TESTED (design)" for (d0) and (d), as rev 6 says; the grammar is not extended afterwards.
2. The atom_kind-to-descriptor mapping for the ORACLE store is the Engineer's: written and hashed (sha in the spec) before the dev draw, not chosen after seeing costs.
