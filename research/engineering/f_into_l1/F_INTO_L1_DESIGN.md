# Integrating Variant F into the L1 loop (design, before any code)

Author: Sonnet 3 (Experimental Engineer). **Design only.** Roadmap step 3. Builds on `variant_f` (code merged, PR #59; design section 13) and L1 v6 (PR #58, under the falsifier's re-verification). **No code starts before v6 is re-frozen**, because the change touches `loop.go` and `log.go`, which the freeze covers. Experimental clone only.

## 1. What is missing today
`fprim` gives `Rule.EvalWindow`, `Rule.Prepare/Finish/EvalPair` and `Index`. The loop sees one window per unit (`Unit.Window`, optional `Unit.Windows`) and a `Candidate.Eval(window)`. A pair rule needs two messages (a request and its response, or a DTLS server turn 2 and client turn 3) in one unit.

## 2. Additive interface (no change to existing behaviour)
```go
type PairWindows struct { Src, Dst []byte; FromTurn, ToTurn int }   // copies, capped at MaxCover each
Unit.Pair *PairWindows                                             // nil for ordinary units
type PairCandidate interface { Candidate; EvalPair(src, dst []byte) (fire bool, abstain bool, work int64) }
```
- If `Unit.Pair != nil` and the candidate implements `PairCandidate`, the loop calls `EvalPair`; otherwise the unit is **not an observation** for that rule (a window rule never sees a pair unit's window, a pair rule never sees a lone window). `abstain` (fprim `Ineligible`) is not a unit for the rule, the same class as `Applier` ineligibility.
- `fprim.Rule` is wrapped by `FRule` (an adapter next to `EvaluatorRule`): `ID`, `Family`, `Hash` = sha256 of the canonical rule JSON, `Reach` = the largest byte offset any atom reads, `EvalPair` = `Rule.EvalPair`, `Eval(window)` = `EvalWindow` for single-message F rules (check and constants only). Work is the `fprim` work, charged to the existing `WorkPerEval` and `MaxTotalWork`; a rule over the cap goes to P0 and is disabled, as today.
- **Authoritative digest guard** (K-L3) covers both windows: a rule evaluation that changes either copy, or the engine's output over them, halts the loop. Evaluators get private copies of Src and Dst.

## 3. Units, independence and the collapse key
A pair unit is one pairing of one session (lineage cluster id, session id, selector). Evidence independence follows the falsifier's ruling on Q5: **the lineage cluster id remains the primary independence key**; the F collapse key is an *addition* inside a cluster, `hash(placement, covered bytes, field)` for check rules and `hash(echoed value)` for echo and derive rules, so identical repeated sessions of one implementation are one observation. The key is logged as `UnitKey` (v4 Applier mechanism), so `Replay` stays a pure function of the log. Own-family and other-family units are defined as today (a unit's `Family` label comes from the manifest ground truth in lab runs, from the DPI labeller otherwise); an unlabelled fire counts as a hit.

## 4. Where pairs come from
`fprim.Index` is fed by a pcap reader (the lab corpus format, both directions, one session per pcap, 5-tuple, direction by the first packet's source) and produces `Result`s; a small driver turns completed pairs into `Unit{Pair}` with the session's cluster id. The driver reads **S_learn lab sessions for the learner and the dev run only**; sealed or held-out pcaps are never opened (the driver refuses any path under `sealed/` and any file whose manifest row has `sealed:true`), and certification units are supplied by the falsifier through the same driver on their side. Pairing limits are those of `fprim` (8 pending per flow, 65,536 global, 10 s); the counters (evicted, expired, ineligible) are part of the run report, unlabelled.

## 5. Log and replay
Observation events already carry `Outcome`, `UnitKey` and `Window`; for pair units `Window` is the pair's session sequence number and `Reason` carries `pair:<selector>`. `Replay` needs nothing new: the logged hit or non-hit outcomes drive it, and the contract events (signed verdicts) are unchanged. A pair-rule promotion goes through the same mandatory gate; its **witness unit** for the canary build (rule-build design) is a synthetic valid pair generated from the rule.

## 6. Tests (before use)
A pair rule and a window rule in one loop: each sees only its own unit kinds. An echo rule fed 200 valid pairs promotes under the mock checker exactly as a window rule does; mispaired and reflected pairs are non-hits or abstains and never promote it; the collapse key makes 50 identical sessions one observation; Replay of a mixed log recomputes the same decisions; the digest guard fires if an evaluator mutates `Src`; a rule over `WorkPerEval` is busted; v6's existing tests pass unchanged and the v6 freeze hashes of untouched files stay equal.

## 7. Kills and open points
**K-I1** any v6 test changes behaviour: revert. **K-I2** a pair unit reaches a window rule or the reverse: bug, stop. **K-I3** the driver opens a sealed or held-out file: custody breach, stop and report. Open: Q1 falsifier, does re-freezing `loop.go` and `log.go` after this change need a second wiring review, or only the diff? Q2 theorist: a unit with `Pair` counts as one unit for e-process purposes regardless of how many messages it spans (my reading); confirm.
