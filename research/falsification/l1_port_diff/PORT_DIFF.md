# Python port vs frozen Go loop (l1_loop @ babc845): unit-by-unit diff, and the API change for rule-specific collapse

**No contract check applied.** Document and test harness only.

## 1. Method
Six synthetic streams (seeds 1-6, `gen.py`): 12 rules (reach 4-20, own-family tokens F0-F2, true hit rates 0 to 0.2, two rules drift to p = 0.5 after unit 300 to exercise the monitor), 700 units each (window lengths 4-40, families F0/F1/F2/unlabelled/other, 8% repeated unit IDs to exercise dedup). Each stream is fed unit by unit through the real Go loop (`z2_test.go.txt`, copied into `go/internal/exp/l1` of the engineer's clone; core package of babc845, adapter files excluded) with `DefaultConfig()` (monitor floored, h1 = 1e3, h2 = 1e5), and through the Python port (`port2.py`, written from `loop.go` and `eprocess.go`: sequential per-rule observation in sorted-ID order, per-rule promotion check against the e-BH over the rules currently in the tier with family size = rules that ever entered it, floored monitor, demotion, re-entry window, retirement).
After every unit the harness dumps, for all 12 rules: tier, units, hits, permanent hits, ln E for P1/P2/P3, demotions, retired flag, own-family fires and misses; at the end the log of promote/demote/retire events with k and m.

## 2. Result
| seed | units | log events (Go / port) | event list | snapshot fields differing | max abs diff | promotions / demotions / retirements |
|---|---|---|---|---|---|---|
| 1 | 700 | 21 / 21 | identical | 0 | 0 | 9 / 0 / 0 |
| 2 | 700 | 25 / 25 | identical | 0 | 0 | 12 / 1 / 0 |
| 3 | 700 | 22 / 22 | identical | 0 | 0 | 9 / 1 / 0 |
| 4 | 700 | 21 / 21 | identical | 0 | 0 | 8 / 1 / 0 |
| 5 | 700 | 23 / 23 | identical | 0 | 0 | 9 / 2 / 0 |
| 6 | 700 | 20 / 20 | identical | 0 | 0 | 8 / 0 / 0 |
4200 unit snapshots x 12 rules x 11 fields: no difference above 1e-9 (exact equality). Coverage limits: promotions to P1 and P2 occur; demotions occur in seeds 2-5; **no retirement (two demotions of one rule) and no P3 promotion occurred**, so those paths are not covered by this diff. The port was written from the Go code by the same author as the harness, so this shows equivalence on these streams, not that the Go code is correct (its own tests and the validity simulation cover that).
The E-L1/E-L1b numbers were first computed with a simplified port (e-BH over the whole pool after each unit). I recomputed them with the exact port plus the rule-specific eligibility and collapse keys: unchanged (0 promotions in 100 random orders for the 4-rule pool, for each stratum with M = 2, and for the 42-rule pool; units per rule 47 and 47 (TCP), 32 and 37 (UDP), median 37 for the 42-rule pool).

## 3. Minimal API change so rule-specific collapse runs in the Go loop
Today `Observe(u Unit, auth, window)` computes one dedup key `unitKey(u.ID)` for all rules and treats a unit as eligible for a rule when `len(u.Window) >= rule.Reach()`. Three things the experiments need are not expressible: eligibility by stratum (transport, direction), a per-rule dedup key (units identical over the rule's extent collapse into one observation), and units made of several messages (a hit if any message fires).
Proposal (one optional interface, no change for existing candidates):
```go
// Applier lets a candidate decide, per unit, whether the unit is an observation for it and under which dedup key.
type Applier interface {
    Applies(u Unit) (key string, ok bool) // ok=false: not a unit for this rule (stratum, reach); key: collapse key (default u.ID)
}
```
In `Observe`: after the hash check, `key := u.ID; if a, ok := r.c.(Applier); ok { k, ok := a.Applies(u); if !ok { continue }; key = k } else if len(u.Window) < r.reach { continue }`; use `unitKey(key)` per rule in the later `l.apply(...)` call instead of the single `unitKey(u.ID)`. `Unit` gains `Windows [][]byte` (optional; `Window` stays the longest message) so `Eval` can be called on each window and `fire = any`; the authoritative-digest check covers all windows. `Replay` is unchanged (it uses the logged UnitKey). Add the diff stream test to the package tests with a Go-side fixed copy of the six streams. This is the engineer's patch to write; I do not edit the engine lane.

## 4. Files
`gen.py` (stream generator), `port2.py` (port and comparison), `z2_test.go.txt` (Go harness, copy and strip `.txt`).
