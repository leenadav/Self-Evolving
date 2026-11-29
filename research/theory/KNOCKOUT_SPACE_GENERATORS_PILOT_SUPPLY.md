# Knockout study: the space, the generators, the pilot and the lab supply (Sonnet 1, 2026-11-28)

**Status: SPECIFICATION (rev 2, with the three changes of PI D-075 after the falsifier review in PR #115), companion to `KNOCKOUT_CURRICULUM_PREREG.md` rev 4 (sha256 59b1a788…). The falsifier builds it under custody that is **hash-only with a re-derivable build** (section D). It changes no bar, alpha, lambda or arm. Every number marked [G] is a sizing guess that the inventory or the pilot replaces, never a threshold that can move a result. Labels: [M] measured, [T] derived, [G] guess.**

## A. The knockout space and the per-kind generators

### A1. What a "clause" is, and the knockout
A **clause** is one syntactically delimited unit of a family's recogniser source in D0 at 352b00c: a `case` arm or branch that accepts a message class, one entry of an accepted-value set or table, or one comparison bound. A **knockout** D0−X deletes or tightens exactly one clause by a mechanical edit. The capability X of a knockout is **the set of sessions whose D0 result changes under the edit** (X_clause), not the whole family, so step 2 ("recall of X at most 10 %") is measured on X_clause.
| Kind | Mechanical edit | Restoring edit (the answer) |
|---|---|---|
| **accept-arm** | remove one `case` or `if` arm that returns an accept for a message class | the arm |
| **enum-add** | remove one value from an accepted enum set, table or switch list | the value (monotone `old \|\| added`) |
| **range-relax** | move one bound of a field range inward by one boundary step | the original bound (monotone) |
Constants and dispatch entries stay out (rev 2, K-6). Each kind has **its own generator** G_kind(family, site). Each generator is a falsifier-owned program with a recorded hash that emits, per knockout: the edit (diff), the whole-tree hash of D0−X, **S1 byte equality against a second applier written by the Engineer** (it receives only the diff and the D0 revision, never the generator, applies the edit to a clean D0 and compares the whole-tree hash; any difference voids the knockout), S2 disjointness of the recognised set the restoring edit adds, and the four validation steps (byte equality, recall at most 10 % on X_clause without the clause, at least 95 % with it, the K\* oracle candidate passes S1 to S6 from S_learn alone). **A generator that is not delivered and validated is not drawn.**

### A2. The mechanical classifier (kind and field tags)
Tags are assigned by a **fixed classifier of the edited site**. **The field classifier (and the kind map) is frozen and its sha256 recorded before the inventory pass runs** (D-075 item 2); a classifier change after any inventory output exists is a new version that voids that inventory. Never by hand:
- **kind** = the generator that produced the knockout (`accept-arm`, `enum-add`, `range-relax`);
- **field** = the type of the variable the edited site tests: compared against a declared enum or code point set → `enum`; tested with a bit mask → `flag`; compared with a length or count expression → `length`; an offset, compression pointer or index → `pointer`; a site matching none is **not inventoried** (never given a tag by judgement).
Tags used in the space are `tag:fam_kind=<family>:<kind>` and `tag:fam_field=<family>:<field>` of taxonomy v2 (`620c15d9…44dd`); **no other tag** (rev 4).

### A3. The knockout space (proposer-space/1), per cycle
- **Templates (one per kind):** `accept-arm: add arm {field} {value}`, `enum-add: add {value} to {field}`, `range-relax: relax {field} to {bound}`, each text a fixed string over named slots.
- **Slot values come from S_learn only** (the observed values and bounds of each field across the family's open sessions), **never from D0's constants or the true clause.** The set of fields is the family's field list from the same classifier.
- **Tags:** each candidate carries the `fam_kind` of its template and the `fam_field` of its field slot, by the template definition.
- **Size [G]:** 100 to 2,000 candidates per cycle (the toy used 300). Below 100 the rank has no headroom; above 2,000 the cap of 2,000 candidates censors. The true candidate **must be inside the space** (validation step 3 and 4 show it).
- The space file records the sha256 of taxonomy v2 and of the classifier; a tag outside the taxonomy is a freeze failure.
- **Converter inputs per cycle:** source space = the union of the spaces of the run's earlier cycles (template ids prefixed by cycle), target space = the current cycle's space; texts must be byte-exact (tagger_v2), a near-match is refused.

### A4. The inventory pass (run once, before any pool is drawn)
Enumerate **every** clause site of the four families, apply the generators, run the four steps, publish **counts per (family, kind, field) cell** and their hash. A cell is **feasible** when it holds at least m = 3 validated clauses (drawn without replacement inside a pool). **Supply minimum (D-075 item 1): per family the number of feasible kinds times the number of feasible fields is at least 9** (for example 3 × 3 or 3 × 4), with the preferred draw restricted to feasible cells. A 2 × 2 grid is below the minimum: its K-ideal ratio is **0.73** in the toy, which fails the 0.60 gate by construction. **Pre-draw toy on the real grid.** Before any pool is drawn, the theorist runs the K-ideal toy (`theory/knockout_two_dim_ideal_sim.py`) on the **real inventory**: each family's feasible kind and field counts and the real candidate-space size |C| of its spaces, q = 0.9, m = 3. **A predicted r_I above 0.55 means INCONCLUSIVE (supply)** and no pilot is run (0.55 leaves a margin below the pilot gate of 0.60). Toy values at |C| about 300, q 0.9, m 3: 2 × 2 → 0.73; 3 × 3 → 0.49; 2 × 5 → 0.47; 3 × 4 → 0.44; 3 × 5 → 0.37 (K as built: 0.87, 0.74, 0.70, 0.68, 0.63).
Also publish X_clause size (open sessions affected) per clause, and the number of clauses lost at each step per kind (the discard report, for transparency only: draws never discard).

### A5. Clause-level supply for the measures
- **Primary (A2 cost):** needs only S_learn and S1 to S6. Per clause: at least **20 affected open sessions in S_learn** [G] (below that the localisation signal is too thin to learn from); a clause with fewer is not inventoried.
- **Secondary (generalisation, Layer C CAP):** needs **at least 2 sealed unseen code bases with at least 10 affected sessions each** [G] for that clause; a clause without them is evaluated for cost only and reported as "generalisation not evaluated".
- **STUN/TURN is reserved:** the sealed lineages held for the cycle-3 classic-STUN Layer C (pystun3, JSTUN) are **excluded** from any knockout evaluation.

## B. The K-null test, before any arm runs (on the real knockout space)
1. **Empty bundle:** an empty `proposer-prior/1` file against no bundle gives **byte-equal order logs for every seed and every unit**.
2. **First cycle of a family:** a K bundle built from events of **other families only** gives the arm-0 order byte for byte on the first cycle of each family (the family-keyed features are absent from the current space).
3. **Tag audit:** every tag in the space is in taxonomy v2 and is a `fam_kind` or `fam_field` tag; the K and P files carry only taxonomy features.
4. **Converter audit:** `verify` passes with the union source space and the current target space and `--items K2,K3`; the converter hash equals the frozen one (`d286ed18…`).
A failure is **VOID** (rev 4, section 5), not a result.

## C. The pilot
**Purpose:** fix R, check the gate, check the instrument. **It fixes R only** (and publishes the numbers); it cannot change the bar, alpha, kinds, arms, q, m or the space.
**Design [T, G]:**
- **Pools:** 6 pilot pools, each drawn exactly as a main pool (section 2 of the prereg: preferred kind and field per family, q = 0.9, m = 3, L = 12). **Pilot pools and pilot seeds are disjoint from the main draw** (seeds are the first 5 of a hash list `sha256("pilot", j)`; the main seeds come from `sha256("main", j)`).
- **Arms:** 0, K-I and K\* only (K and the placebos do not exist before data): 6 pools × 12 cycles × 3 arms × 5 seeds = **1,080 cycles**; S_learn and S1 to S6 only, **no sealed query**.
- **Measured:** σ (sd of log cost per cycle, within pool), ρ (paired correlation between arm 0 and K-I on the same cycle and seed), τ (sd between pools of the per-pool A2 mean log ratio of K-I to arm 0; with 6 pools it is rough, so its **80 % upper limit** is used), **r_I** (K-I level ratio on A2 cycles), the **K\*/0 level ratio**, the censoring rate of arm 0 at the cap of 2,000, the candidate-space size |C| per cycle, and the **cell fallback rate** of the draws.
**What it fixes, by a rule stated now:**
- **R** = the smallest value in {20, 40, 80, 120} whose simulated power for a true A2 ratio of 0.70 is at least 0.80, using σ and τ at their 80 % upper limits and ρ at its lower limit (the toy table in the prereg is replaced by that simulation); none gives **instrument pilot only**.
- **Gate:** r_I at most **0.60** and K\*/0 level ratio at most **0.60**, each with one-sided p below 0.05 over pools; otherwise **INSTRUMENT-INSENSITIVE** and the main study is not run as a test of K.
- **Supply checks:** arm 0 censoring at most 30 %, cell fallback rate at most 10 %, |C| inside 100 to 2,000; failing any is **INCONCLUSIVE (supply)**.
The falsifier publishes the pilot summary and its hash **before** the main pools are drawn; the main planted maps are drawn after.

## D. Lab supply the four families need (what exists, and what is still unknown)
**Existing [M, falsifier K-1]:** DNS 6 open and 3 sealed-unseen code bases, HTTP 11 and 6, STUN/TURN 3 and 4, TLS 4 and 2 (lineage counts, approximate). The recall check (at least 95 % on open and sealed) is still to be run for the four.
**Needed beyond family-level counts (the real constraint is clause-level):**
| Requirement | Per family | Total | Status |
|---|---|---|---|
| Feasible kinds × feasible fields (cells with at least 3 validated clauses) | **product at least 9** (3 × 3 or 3 × 4); minimum **27 validated clauses in the preferred cells** if only the 9 cells are feasible; a full 3 × 4 grid = 36 | **at least 108; full grid 144** | **unknown until the inventory**; the pre-draw toy must predict r_I at most 0.55 |
| Affected open sessions per clause in S_learn | at least 20 | 20 × the clause count | probably short for `pointer` and `flag` fields (rare in the lab); to be counted |
| Sealed unseen code bases per clause with at least 10 affected sessions (secondary only) | at least 2 | n/a | TLS has 2 family-wide, so per-clause generalisation will often be "not evaluated" |
| Cell fallback rate | at most 10 % | n/a | computed by simulation from the inventory before the draw |
| Custody (K-7): **hash-only** with a **re-derivable build** (D0 revision, generator hash, classifier hash and seed regenerate every knockout and record byte for byte; the store holds hashes, never clause contents) | n/a | 1 | the build script and hash list do not exist yet; no cycle runs without them |
| Second S1 applier (Engineer): diff plus D0 revision in, whole-tree hash out, never sees the generator | n/a | 1 | to be written |
**Decision rule for expansion:** after the inventory the falsifier reports, per family, the shortfall against the first three rows and the toy's predicted r_I. The **lab-expansion request is that shortfall**, and the most likely items are (i) session coverage of rare field classes (pointer, flag) for DNS, STUN/TURN and TLS, (ii) a third sealed code base for TLS, (iii) clause-level sealed sessions where the secondary measure is wanted. If fewer than 4 families reach the minimum, the study is **INCONCLUSIVE (supply)** and is not shrunk.
**What stays out:** compute (about 4,800 main cycles at R = 40 plus 1,080 pilot cycles is cheap; supply and generators are binding), and any change to the real-target lab (rev 2 section 0, Lee's cost decision).

## E. Order of work
1. Falsifier: **freeze the field classifier and record its hash**, the generators (kind by kind, starting with enum-add and accept-arm), the hash-only custody list and re-derivable build script, the recall check. Engineer: the second S1 applier.
2. Falsifier: inventory pass and its hash; theorist computes the **pre-draw toy r_I** (above 0.55: INCONCLUSIVE, supply) and the fallback rate from it.
3. Falsifier and engineer: K-null test (section B) on the real space.
4. Falsifier: pilot (section C); publish summary and hash.
5. Main draw (pools per run), arms 0, K, P0 to P4, P′, K-I, K\*, harness as root; sealed results withheld until all arms finish.
