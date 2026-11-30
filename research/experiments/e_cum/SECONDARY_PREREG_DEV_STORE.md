# E-CUM secondary: the DEV-STORE arm, and the limit that goes into every E-CUM reading (theorist; DRAFT for CF review, not frozen)

(30 Nov 2026.) A separate secondary prereg. It changes nothing in rev 6 or rev 6.1, adds no H-CUM hypothesis, and is **descriptive, outside the H-CUM verdict, never pooled with tier R or tier S**. The PI approved it as a proposal on 2026-11-30 at 18:02Z; the CF has not yet read this text. It is registered **before any T pool is drawn**.

## 1. The limit sentence (goes into the reading of every E-CUM report)
"E-CUM compares a chain-built store with an empty store, a shuffled store and an oracle store. It has no spec-informed fresh arm, so a positive H-CUM shows that the store helps, not that the chain's history was necessary."
This is true whatever DEV-STORE shows; DEV-STORE can only narrow it.

## 2. Why
An external study (read as a design input, not as our evidence) found that a fresh solver informed by the generator's structure matched its accumulated learner on 30 of 30 transfer tasks at equal cumulative cost. E-CUM's FRESH arm is an empty store, so it cannot say whether what SELF gains is reachable without its own chain's history (a store from a sibling chain is the nearest arm we can build; a solver that knows only the public spec is not built here).

## 3. The arm
**DEV-STORE** is a **sibling-distribution store**, not a spec-informed solver: SELF's own builder (`kentries/1`) run once, from an empty store, over the **public dev draw of taskgen/2** (a different seed and a different hub set from every sealed chain, no sealed seed), then **frozen** and used on the late tasks of the decisive chain with no further learning. It holds what a chain of the same generator with other hubs teaches. It does not tell us what a solver that knows the public spec would do, and the reading says so.
- **Dev log (Baselines review 1).** The store is built from a dev log produced by **running the same search with an empty store over the dev draw and keeping only the dev-verified accepts** (train fit and the dev draw's own holdout check), by a hashed script. It is never built from the true fixes or the declared lists.
- **Dev draw size (review 2).** The dev draw has **96 tasks (three cycles of 32)**, the size of SELF's store when it enters the last cycle; the **entry counts** of DEV-STORE and of SELF's store at each late cycle are reported beside D_dev. (A 128-task dev draw would give DEV-STORE more than SELF ever holds.)
- **The named exception (review 3).** SELF rebuilds its store after every cycle; DEV-STORE is frozen. So the arms' configuration files are equal except for the **store path and the update rule (SELF updates per cycle, DEV-STORE never)**. SELF, FRESH and DEV-STORE otherwise use the same builder, entry grammar, maximum primitive degree, per-task cap, task order and ordering rule, with no recent-first or other order penalty for any arm. The CF's audit compares the configuration files for exactly that.
- **Who builds it (review 4).** The integration engineer writes and runs the builder and the log script, recorded in a ledger entry (dev draw seed and sha, script sha, store sha) before any T pool is drawn. **The Baselines owner rebuilds the store bytes independently from the log and the script; the two stores must be byte-identical**, both hashes recorded.
- **Hub-set check.** The key holder attests, by comparing hashes of the two hub sets, that **no hub or decoy of the dev draw equals any hub or decoy of the sealed chain** (family, offsets, widths and constants), without revealing the sealed set.
- **Companion arm DEV-MARG (review 5).** Built from the same dev log: the dev store with the builder's own shuffle (its marginals only, the joint pairing broken, as in §4 of rev 6.1). It tells whether what DEV-STORE gives is frequency or structure, on the same footing and with the same descriptive status. D_marg = log2 cost_DEVSTORE − log2 cost_DEVMARG, reported beside D_dev.
**No LLM.** Every arm is a store and the same deterministic search.

## 4. Statistic and reading
D_dev = log2 cost_SELF − log2 cost_DEVSTORE, per task, on the same late tasks of the decisive chain (cycles 3 and 4, N = 64), rev 5's charged cost, cap and censoring; a family bootstrap, 2000 resamples. With σ ≈ 1.8 the minimum detectable effect is 0.56 bit (DE 1) or 0.79 (DE 2). Reported as an estimate and a 95% interval, never as a one-sided test.
- Interval entirely below −0.56: "SELF is cheaper than a store built only from the public dev draw by at least about a half bit".
- Interval inside ±0.56 and N as above: "not separated from a store built on a sibling chain: the gain is reachable without this chain's history; its history was not shown to be necessary". This is the case the limit sentence is written for. (It is a statement about a sibling-distribution store, not about a spec-informed solver.)
- Anything else: Inconclusive, final, with the MDE beside it.
It never changes the H-CUM verdict, the primary reading or the tier S reading.

## 5. Priors (mine, committed before any T draw)
SELF cheaper than DEV-STORE by at least 0.56 bit: 0.60; within ±0.56 bit: 0.30; DEV-STORE cheaper: 0.10. The reason for the first: SELF stores the hubs' exact offsets, widths and constants, while DEV-STORE holds only kind-level structure. This is a prior, not a result, and the external study's 30/30 is the reason it is not higher.
