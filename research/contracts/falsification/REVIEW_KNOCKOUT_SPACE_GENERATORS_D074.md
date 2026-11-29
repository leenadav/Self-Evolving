# Falsifier review: knockout space, generators, pilot and supply (D-074, `KNOCKOUT_SPACE_GENERATORS_PILOT_SUPPLY.md` dd958852...)

Falsifier, 2026-11-29. Custody: `convention only`. Verdict: **the spec is sound as a build plan; its supply minimum contradicts its own pilot gate. Three required changes, three build conditions.**

## Required changes
1. **The supply minimum is too low for the gate.** Section D asks for at least 4 feasible cells per family (2 kinds by 2 fields, 12 clauses). Section C then gates
   on r_I at most 0.60. With the theorist's toy estimator (q 0.9, m 3, 3,000 draws), the ideal learner's ratio depends on the feasible grid:

   | feasible kinds x fields | 2 x 2 | 2 x 3 | 2 x 4 | 3 x 3 | 3 x 4 |
   |---|---|---|---|---|---|
   | K-ideal ratio (toy) | **0.73** | 0.58 | 0.52 | 0.47 | 0.40 |
   | K, converter c = 2 (toy) | 0.87 | 0.78 | 0.74 | 0.76 | 0.65 |

   A family that meets the stated minimum (2 x 2) gives r_I of about 0.73, above 0.60, so the study would fail its own gate by construction. The draw also
   picks the preferred kind and field uniformly among *feasible* ones, so rare fields (pointer, flag) are drawn less often and the realised grid is smaller
   than 3 x 4. **Change:** the minimum is "each family has at least 3 feasible kinds and 3 feasible fields (3 x 3) or the product of feasible kinds and fields is at least 9",
   and, before any draw, the theorist's toy is **run on the real inventory's feasible grid**; a predicted r_I above 0.55 means INCONCLUSIVE (supply) without spending a pilot.
2. **The field classifier must be frozen before the inventory and never touched after it.** A site that matches no rule is dropped (A2). If the inventory
   shows too few feasible cells, changing a rule to create cells is tuning. State it: **a classifier change after the inventory is a new study**; the answer to a thin
   inventory is INCONCLUSIVE (supply) and the expansion request.
3. **"Independent generator" (S1 byte equality) needs a second implementer.** I will write the classifier and the three generators. A byte-equality check between two
   programs of mine proves determinism, not independence. **Change:** the Engineer writes the second applier (text to patched tree) from the written spec of A1 only, without
   my code; I compare whole-tree hashes on every inventoried clause and on every candidate in the space. A disagreement discards the clause and is counted.

## Build conditions (not changes to the spec)
- **Durable private store (K-7) does not exist.** My container is ephemeral; the inventory, oracles and per-clause records are private. **No cycle runs, and I will not
  publish an inventory hash, until the store exists.** The decision is Lee's: a falsifier-controlled storage location that survives this container, or a statement that
  hash-only custody with a re-derivable build (pinned D0 tree, generator hashes, seeds) is accepted. I can make the inventory **re-derivable**: its hash is a function of the D0 tree,
  the classifier hash and the generator hashes, so loss of the container loses time, not evidence.
- **Pilot clauses overlap the main inventory.** Pilot and main pools draw from one finite inventory, so the pilot sees clause difficulty. No sealed data is involved and nothing learns,
  so this is acceptable for sizing R; record it and keep the main draw's seeds and maps out of the pilot (as written).
- **The 6-pool gate has little room.** An exact one-sided sign-flip over 6 pools gives a minimum p of 1/64 = 0.016, and a single pool in the wrong direction costs the margin. Report
  the per-pool values with the gate, and state that a gate failure on 5 of 6 pools is a *pilot-size* failure to be reported, not an instrument verdict, before the main study is dropped.

## What I checked and accept
Section A (mechanical edits, restoring edit as the answer, kinds with monotone form), A3 (slot values from S_learn only, one template per kind, tags by template definition),
B (K-null: empty bundle, first-cycle order byte-equal with other-family events, tag audit, converter hash), the pilot's separation of pilot and main seeds, the order of work in E, and
STUN reserved lineages excluded. I confirm that A3's space (observed values and fields of the family's open sessions) contains the true candidate of any clause whose affected
sessions are in S_learn, which the 20-session rule guarantees.

## Plan I can start now, in order
1. The classifier (go/ast based, over the pinned D0 tree) and its hash; 2. the enum-add and accept-arm generators; 3. the inventory run on a **re-derivable** basis;
4. range-relax. I will not start until the three changes above are accepted, because change 1 decides whether the inventory is worth building.
