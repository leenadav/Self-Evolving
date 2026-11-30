# E-CUM secondary: the DEV-STORE arm, and the limit that goes into every E-CUM reading (theorist; DRAFT for CF review, not frozen)

(30 Nov 2026.) A separate secondary prereg. It changes nothing in rev 6 or rev 6.1, adds no H-CUM hypothesis, and is **descriptive, outside the H-CUM verdict, never pooled with tier R or tier S**. The PI approved it as a proposal on 2026-11-30 at 18:02Z; the CF has not yet read this text. It is registered **before any T pool is drawn**.

## 1. The limit sentence (goes into the reading of every E-CUM report)
"E-CUM compares a chain-built store with an empty store, a shuffled store and an oracle store. It has no spec-informed fresh arm, so a positive H-CUM shows that the store helps, not that the chain's history was necessary."
This is true whatever DEV-STORE shows; DEV-STORE can only narrow it.

## 2. Why
An external study (read as a design input, not as our evidence) found that a fresh solver informed by the generator's structure matched its accumulated learner on 30 of 30 transfer tasks at equal cumulative cost. E-CUM's FRESH arm is an empty store, so it cannot say whether what SELF gains is reachable from what is public about taskgen/2 alone.

## 3. The arm
**DEV-STORE** = SELF's own builder (`kentries/1`), run **once by the integration engineer** on the **public dev draw of taskgen/2** (a different seed and a different hub set from every sealed chain, no sealed seed), then **frozen** and used on the late tasks of the decisive chain with no further learning. Everything in it is kind-level and public; none of it is the sealed chain's hubs. The store, the builder's code hash and the dev draw's seed and sha are recorded in a ledger entry before any T pool is drawn.
**No-handicap rule.** SELF, FRESH and DEV-STORE use the identical search: the same builder, entry grammar, maximum primitive degree, per-task cap, task order and ordering rule (no recent-first or other order penalty for any arm). The only difference between them is what the store holds. The CF's audit compares the three arms' configuration files, which must differ only in the store path.
**No LLM.** The arm is a store and the same deterministic search.

## 4. Statistic and reading
D_dev = log2 cost_SELF − log2 cost_DEVSTORE, per task, on the same late tasks of the decisive chain (cycles 3 and 4, N = 64), rev 5's charged cost, cap and censoring; a family bootstrap, 2000 resamples. With σ ≈ 1.8 the minimum detectable effect is 0.56 bit (DE 1) or 0.79 (DE 2). Reported as an estimate and a 95% interval, never as a one-sided test.
- Interval entirely below −0.56: "SELF is cheaper than a store built only from the public dev draw by at least about a half bit".
- Interval inside ±0.56 and N as above: "not separated from DEV-STORE: the gain is reachable from the public spec; the chain's history was not shown to be necessary". This is the case the limit sentence is written for.
- Anything else: Inconclusive, final, with the MDE beside it.
It never changes the H-CUM verdict, the primary reading or the tier S reading.

## 5. Priors (mine, committed before any T draw)
SELF cheaper than DEV-STORE by at least 0.56 bit: 0.60; within ±0.56 bit: 0.30; DEV-STORE cheaper: 0.10. The reason for the first: SELF stores the hubs' exact offsets, widths and constants, while DEV-STORE holds only kind-level structure. This is a prior, not a result, and the external study's 30/30 is the reason it is not higher.
