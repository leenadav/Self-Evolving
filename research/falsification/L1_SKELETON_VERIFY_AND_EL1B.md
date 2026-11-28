# L1 skeleton verification (22bd301) and E-L1b preregistration (falsifier)

Status: independent review of code and tests. Not an acceptance claim. No S6 or held-out data touched.
Every statement below carries: **no contract check applied** (the contract hook is not wired; the retention verifier is with the contract falsifier).
Every promotion quoted anywhere must be labelled **"FDR<=0.1 set-level, not per-rule"**.

## 1. Verification of l1_loop @ 22bd301

- Freeze: the 7 `src/*.go.txt` files I downloaded match every sha256 in `L1_FREEZE.sha256`.
- Tests: core package without `adapter.go`/`adapter_test.go` (the adapter needs the engine `exp` package; not built here, so unverified by me): `go test` ok, 14.9 s.
- `T0` (exact, eps 5e-2, p1 = eps/10, k=1): M=1 50, M=2 65, M=3 74, M=10 100, M=50 135, M=100 150 units. All-k promotion (threshold 10): 50 units. This matches the rev 2 section 11 e-BH arithmetic; the README/test "~45" and "154" are first-order spec figures with loose tolerances.
- Independent Python model of the pool-based sequential e-BH at eps 5e-2 with peeking, bad rules at exactly p = eps, 300 runs each, N=300:

| M | bad rules | FDR | good promoted |
|---|---|---|---|
| 50 | 25 | 0.035 | 25/25 |
| 50 | 45 | 0.064 | 5/5 |
| 50 | 10 | 0.014 | 40/40 |
| 10 | 5 | 0.038 | 5/5 |
| 50 | 25 (good p = 0.01) | 0.020 | 20.3/25 |

### Required before E-L1 counts
1. **Label (blocking).** The promote event records rule, tiers, LogE, units, hits only; no k, m, threshold, label. Add k, m, threshold and the fixed label.
2. **Units come from the falsifier.** The loop dedups by `Unit.ID` per rule; it cannot check that the ID is a lineage-level global cluster ID (A1). The falsifier supplies cluster IDs and labels; loopback IDs pass my global dedup first. Accepted spec-silent choices (all conservative): unlabelled silent = no evidence, unlabelled fire = hit, units not reaching the offset skipped (length-based, outcome-independent), hits beyond the dedup cap count.
3. **Monitor (not blocking E-L1; E-L1 tests promotion only).** Clean-run E' decays (P1 monitor: -0.25 log per clean unit); after 100 clean units a rule drifting to p=0.3 needs ~250 more units before E' >= 20. Recommend `MonitorFloor` with an ARL-type demotion guarantee, or state the lag.
4. **Theorist proof sketch.** Pool-only sequential e-BH is more conservative than whole-family e-BH on rank, but an earlier-promoted rule is not removed from the set if a later hit collapses its e-value (only the monitor handles it). My simulation does not model that; a one-line sequential-union argument is requested.

Track-3 retention need not be real for E-L1 (promotion validity only); it is needed before any end-to-end safe-loop claim.

## 2. E-L1b preregistration

Question (H-L1f): under e-BH over a large family, how many mechanically chosen C-only candidates reach P1 (eps 5e-2) at FDR<=0.1 set-level, and what fraction of promoted rules are false.

Pool (mechanical, fixed before any F_S unit): rules of the H-2 compile on S_sel (`v2_h2_Ssel.json`, desc sha256 fb25535f...) that are in `a_inexpressible` (C-only), not Rejected and not Unsatisfiable: 42 rules (< 50), so all 42 are the candidates. The sorted list is held privately; its sha256 is **7f72d2e3a07b4ae00973aca6bf4ffb742cf52851feb287fef0168a48d0595f1a** (the pool hash equals the candidate hash since the draw selects all). Overlap with the E-L1 candidates: 2 (E13-SIP_request-tcp#10, E13-SIP_request-udp#3). Many candidates are SIP variants of one source and are correlated; e-BH is valid under arbitrary dependence but k and effective power are then dominated by one protocol family.

Units: lineage-level source clusters, one observation per unit and rule, eligible units only, global dedup against S6, labels independent of rule output (L1 review A1-A5). M = 42 fixed; e-BH family size 42.

Reachability (eps 5e-2, zero hits): all-promoted needs 50 units; k=21 about 66; k=10 about 85; k=5 about 100; k=1 about 140. Each hit multiplies that rule's e-value by 0.1.

Prediction (stated before running): at most 1-4 rules reach P1 on the natural units available now (about 78 TCP and 72 UDP eligible units, fewer per offset), because rules in families that were hit in H-7 (NTP, RTCP, Iu-UP and similar) collapse and the rest share few eligible units. Expected false promotions among promoted: 0 (the guarantee only bounds the expected fraction at 0.1).

Blindness: the candidates derive from S_sel and the H-7 V replay is not blind for them; E-L1b units are F_S loopback plus S6 clusters not used for selection, certified by me.

Reporting: every promotion line reads "P1, FDR<=0.1 set-level, not per-rule; k=..., M=42, threshold=...; no contract check applied".
