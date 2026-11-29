# Relation learner: learned conditioning (prereg addendum, non-decisive)

Written before `conditional.py` was run on any data. Design from the Theorist's review of #181 (item 5). Same constraints as `PREREG_RELATION_LEARNER.md`: development and open lab data only, LLM-off, no frozen hash touched, every relation tagged `acquired_from: observation`, `host_extracted: false`.

## What is added
A conditional relation = an unconditional spec (affine, xor, length or checksum, with its learned constant) plus a condition: the source byte at a fixed offset (0 to 48 from the start, or -16 to -1 from the end) takes one of at most 8 values. It is admitted only if:
1. the relation has support >= 0.9 inside the condition and < 0.5 outside it (otherwise the condition is vacuous: either the unconditional relation should have been found, or the relation is not conditional);
2. the condition holds in >= 2 lineages and in >= 30 views;
3. gain inside the condition, minus the condition's cost (log2 of the 65 candidate selector offsets plus 8 bits per selector value), is > 0 under the same specification charge as before;
4. the same cross-pair control (informative pairs among the views inside the condition) and the same held-out lineage split, with the same `weak` guard, pass inside the condition.
Search: a spec enters only if, on a stride sample of 64 views, its modal residual covers >= 8 views and 12 % to 90 % of the applicable ones (relations that hold on at least 90 % of all views are the unconditional miner's); the selector is then searched exhaustively on the full views.

## Hypotheses and falsifiers (synthetic: seeds 800 and up; 4 lineages of 40 views)
- **HC1 recall**: a relation planted inside a condition (the relation holds where a selector byte is one of 1 or 2 values, the rest of the target field is random; 25 % to 60 % of views inside) is recovered with the exact spec and the exact selector offset and values in at least 36 of 40 datasets (10 each for affine, xor, length, checksum). Falsified if fewer than 36.
- **HC2 vacuous**: a relation planted on all views is reported as unconditional and never as conditional, in 20 of 20 datasets (5 per type); no conditional relation is admitted for it.
- **HC3 null**: 0 conditional relations admitted over 40 null datasets (10 per type, random bytes, selector byte present). Falsified by any admission.
- **HC4 one lineage**: a relation planted inside a condition that holds in only one lineage is not admitted in 10 of 10. Falsified by any admission.
- **HC5 open data**: with the condition learned (not handed in), IKE length (offset 24, 4 bytes = length) is found as a conditional relation with a selector that separates IKEv2 messages, in the IKE client side set; the STUN fingerprint stays `single-lineage` (untestable). Falsified if IKE length is not found conditional, or if a conditional relation is admitted on the STUN fingerprint with one lineage. The learner was not run with learned conditions on the open data before this note. Unspecified admissions are listed and not scored.

## Out of scope
Conditions on table or counter relations, conditions of more than one selector byte, patterns on a computed offset (the STUN fingerprint's condition, "the last attribute is type 0x8028", is only reachable through the negative selector offsets), and any downstream M2 test.

## Revisions after the first runs and the Theorist's review of #188 (recorded, not retroactive)
- **Search sample**: the stage-1 and stage-2 samples (24 and 64 views) are a seeded shuffle, `random.Random("cond-sample|rl").shuffle(range(n))` (seed `"rl"`, in `conditional.py`, so in `results/CODE_HASHES.txt`). The first version took every n/64-th view, which aliased with the periodic order of real sessions and hid the IKE length relation on the first HC5 run.
- **Lineage split**: balanced by view count: lineages in decreasing size (ties broken by a seeded hash of the lineage name) go to the half with fewer views so far. Lineages stay whole in one half, the assignment is deterministic, and it never looks at the relation. A 3 to 1 hash split had left held-out halves of 12 views.
- **Selector rule**: the selector's byte range must be disjoint from the target field in every view, negative offsets resolved against the message length (a selector inside the relation's source field or a checksum span is allowed). Before this rule a length field's own zero high bytes served as the selector and peeked at the answer; HC1 as registered (33 of 40) was run without it. `--registered-leak` reproduces that behaviour. A regression test builds data whose only available selector is a target byte and requires no condition.
- **Condition charge**: each selected value costs log2 of the number of (offset, value) pairs with at least 10 views that the selector search examined for that spec (the multiplicity actually searched, reported as `selector_value_pairs_examined` in every result row), replacing log2(65) + 8 bits per value.
- **Power limit**: with the held-out guard of 30 informative views per half, a condition needs at least 60 views inside it in total; planted conditions below that are reported `weak by guard`, not as misses.

