# taskgen/2 design (E-CUM rev 6), Engineer, 2026-11-30. Design only: no code, no vocabulary, no seed, no draw exists.

Status: written before any taskgen/2 code, for the Theorist, the contract falsifier (CF) and the PI. It builds only what `PREREG_E_CUM_REV6.md` (draft v6, sha d1afff217358…) says, keeps the generator modular for a possible rev 6.1 structural tier (pending Lee), and
names every point where I need a decision I do not own. taskgen/1 is in custody and was never read by me; everything below comes from the public interface (`t_public/INTERFACE_PUBLIC.md`) and the public dev pool (`ecum_dev_pool`, seed `ecum-dev-public-1`).

## 1. What a task looks like (public facts I rely on)
`engine.py` and `oracle.py` are pure functions of the message bytes (`classify`, `LABELS` ending in `'unknown'`, helpers `_u8`, `_u16le`, `IndexError` guards); each label has one rule, a conjunction of FORMs
(`_u16le(m,2) == C`, `(_u8(m,6) >> 4) == 6`, `_u8(m,0xa) in (a,b,c)`, `_u16le(m,4) == len(m)`). A gap is a divergence of one FORM (e.g. oracle `_u8(m,0xe) == _u8(m,0xc)`, engine `_u8(m,0xe) == 0x8e`). Probes are `{hex,label}` lines with provenance tags
(`pos:<label>`, `mut:<label>`, `rand`, `rand_prefixed`, `splice`) split into train and holdout; the holdout is never shown. `claims.json` is key-holder-only. The same-form-family vocabulary (FORM tokens of the MF9 rule) is what the leak classifier reads.

## 2. Modules (all stdlib, Python 3.9, offline, no import of taskgen/1)
| Module | Role | Notes |
|---|---|---|
| `vocab.py` | loads the chain vocabulary V from a **file the key holder supplies** (>= 64 primitives, hash-committed by the key holder) | I ship only a clearly-labelled DEV vocabulary for tests; it is never used for a pool. A primitive = `{id, kind, params-space, render(form_slot) -> FORM text, eval(m) -> bool}` |
| `engine_model.py` | builds an engine/oracle pair from rules (label, ordered FORMs) in the public style | reuses the public rendering only; layouts and helper names are mine |
| `chain.py` | plans the chain: K=4 cycles x 32 tasks, assigns each task a declared primitive set P_t **before** generating anything; for cycle j>=2 at least one primitive of P_t is planted by >= 2 distinct tasks of earlier cycles | greedy-with-repair from a seeded RNG; the plan is data (`plan.json`), hashed, key-holder side |
| `plant.py` | plants the primitive on the FIX side: the oracle's rule uses primitive p at a site; the shown engine has the pre-fix form there | enforces (b): the engine text contains no name, constant, comment or label text of p that is not also present in some task with no declared primitive |
| `probes.py` | builds probes_train/holdout with provenance; guarantees disagreement probes exist in both parts and that the holdout witnesses the gap | the primitive's behaviour shows up only through the labels, never as a marker |
| `vtests.py` | V-test (i) leak classifier, (ii) the V11 rev 2 rule reused unchanged, (iii) disjointness of the four MF4 id kinds across cycles | (i) uses a NAMED, HASHED multinomial naive Bayes (code hash filled in by the filling commit only), Wilson lower 95% bound vs chance, n >= 200 fresh tasks |
| `gate.py` | the functional relatedness gate (d) and the headroom precondition (d0) on the public dev draw only | needs a reference solver, see 5.3 |
| `draw.py` | CLI: `draw --plan-seed S --vocab V.json --out DIR`; writes pool, INDEX, MANIFEST, never claims into an arm directory | secret seeds are the key holder's; I never hold them |
Layout of a pool is the public one (`pool/<id>/...`), plus key-holder-only `plan.json` and `declared.json` beside, never inside, a task directory (a3).

## 3. How the primitive is made fix-side and non-leaky (the hard part)
- A primitive is a *relation kind with parameters* (rev 6 (a)): examples I would propose to the key holder as V's families: field equals field (`u8@a == u8@b`), length relation (`u16le@a == len(m) - c`), sum/xor checksum over a range, masked-field equality, field-in-range-of-another. Each family yields many primitives by choosing offsets, widths and constants from a seeded, **flat** grid, so no single constant or offset marks one family.
- Fix-side means: the gap is "oracle uses relation p at site s, engine uses a literal/other form there". The engine shows the *absence* of p, the oracle's use of p is visible only through probe labels on the holdout and the disagreements in train. Where a task has no declared primitive, its gap is a plain literal/value gap of the kind taskgen/1 makes, so that every FORM shape appearing in a later-cycle shown engine appears also in primitive-free tasks (rule (b)).
- Tasks sharing a primitive get distinct engines, offsets, constants and sites; the MF4 id kinds (engine hash, hidden-set id, site triple, gap-diff-body hash) stay pairwise disjoint across cycles. Note the site triple (rule|tag|edit) and the gap diff body must not repeat across cycles even when the primitive does; the planner checks this before emitting, and V-test (iii) rechecks by hash on the output.
- Leak risks I will test on the public dev draw first: (1) the primitive's family correlating with an offset, constant or label name; (2) probe-provenance tags correlating with the primitive (taskgen/1's M3 generator failed V11 in #297, so (ii) is mandatory); (3) a task in cycle j being recoverable from probes_train alone (naive Bayes of V-test (i)).

## 4. Seeds, hashes, custody (what I will and will not do)
I never hold sealed seeds, V, `plan.json` or the declared lists. I deliver code, a spec and a hash; the key holder draws. The code files are hash-committed before any pool is drawn; the leak classifier's code hash and the key holder's attestation are the only fields the filling commit may touch. The CF records V's hash before the draw. K=4 and 32 per cycle are written in the spec file and hashed with it; nothing a pilot prints can change them.

## 5. Decisions I need (named owner)
1. **V content (key holder, with Theorist):** I need V's schema (fields per primitive) and >= 64 primitives; I build to a schema, not to a list. Proposal above (section 3) is a starting point only.
2. **Spec file for the generator (Theorist):** exact meaning of "plants as part of its gap" when a task has several primitives (all in one site, or one per site), and whether P_t may include primitives from the same cycle.
3. **Reference solver for gate (d) and (d0) (CF/PI):** gate (d) needs cost_matched, cost_mismatched, cost_FRESH, cost_ORACLE under rev 5's charged-cost and cap rules. Which solver, who builds it, and where its hash lives are open. I can build a deterministic enumerative solver over the FORM grammar if told it is the reference; I will not choose it silently.
4. **Rev 6.1 tier (Lee's card pending):** hooks I will keep: a primitive exposes an exact enumerable truth table (`eval` over a finite field grid) so Delta_struct and single-feature MI can be computed exactly; a per-pool "atom rename map" stage between planning and rendering; a flat-marginal mode in the grid sampler. None of it is built until Lee approves.

## 6. Milestones (no output sets anything about K or the thresholds)
M-a: `vocab.py`, `engine_model.py`, `plant.py` with unit tests (planted gap is the only disagreement; fix restores agreement; engine text passes rule (b)) on the DEV vocabulary.
M-b: `chain.py` plan with the >= 2-earlier-tasks constraint, checked as a property over many plan seeds; report the greedy-assembly feasibility on 128-task chains (no pool drawn).
M-c: `probes.py` + `vtests.py`; V-tests on fresh dev seeds (never a sealed seed).
M-d: `gate.py` once item 3 above is decided; a dev draw is made with a public seed only.
Each milestone is a small PR; none changes taskgen/1, the public dev pool, B-V11, or any frozen answer.
