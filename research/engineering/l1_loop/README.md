# L1 loop skeleton (Sonnet 3, Engineer)

Implements the engineering part of `LOOP_L1_SPEC.md` (theorist, commit 1471426) in the isolated clone, additive only:
clone commit `dc00f76` on branch `l1-loop` (cut from `cgate-v2` @ cd59946), new package `go/internal/exp/l1`, no engine file touched.
Sources are `src/*.txt` (copy, strip `.txt`), the format-patch is `l1_loop.patch.txt`, hashes are in `L1_FREEZE.sha256`.
Built with `GOTOOLCHAIN=go1.27.4 GOPROXY=off GOFLAGS=-mod=vendor`.

| Piece | Where | What it does |
|---|---|---|
| e-process | `eprocess.go` | LR e-process per rule and tier eps (P1 5e-2, P2 1e-2, P3 1e-3), alternative eps/10; exact `T0`; e-BH with family size m |
| Shadow evaluator | `loop.go` `Observe`, `adapter.go` | candidates get a private window copy, panic/work/time caps; authoritative output and window are digested before and after: a change halts, rolls back, takes no evidence (K-L3) |
| Promotion, demotion | `loop.go` | e-BH over rules in the tier, family size = rules that ever entered the tier; monitor (eps_d = 2 eps, alt 3 eps_d, demote at 20, to P0 at 400), re-entry (fresh E, permanent hit count, needs 2 t0 fresh units), retire after 2 demotions |
| Versions, rollback | `registry.go` | immutable versions chained by hash, lock-free `Current`, rollback is a new version equal to the previous content with the rule at P0 |
| Log, replay | `log.go`, `Replay` | hash-chained, every state-changing observation logged; `Replay` recomputes all decisions from the log and fails on tamper |
| Limits | `Config` | MaxRules, MaxSeenPerRule, MaxLogEvents, MaxVersions, MaxMemory (estimate), WorkPerEval, MaxTotalWork, MaxEvalTime (injected clock) |

Tests (`go test ./internal/exp/l1`, 18.9 s; `-race -short` 27 s, both ok): planted good rule promotes to P1 after ~45 units (M=1, spec) and P2;
M=100 needs ~154 units to P1 (spec 154); planted bad rules (p = 3 eps, 6 eps, 20 eps, "fires on everything") never promote in 900 runs;
false-promotion rate at p = eps exactly under peeking is within the 0.1 level (2000 runs x 3000 units); malicious candidates (mutator, panicker, hog)
leave authoritative bytes and window unchanged; a side-channel leak halts and rolls back; demotion, retirement, re-entry; replay and tamper;
atomic rollback under concurrent readers; each limit.

Decisions I took where the spec is silent (the falsifier may change them): unlabelled silent units are not evidence; unlabelled fires are hits;
units that do not reach a rule's offset are not units for it; hits beyond the dedup cap still count, non-hits do not; the e-BH family size is
monotone (rules that ever entered the tier); the demotion monitor is the spec as written (no CUSUM floor, `MonitorFloor` off): E' can bank credit
while the rule is clean, which delays detection of a later drift. Not done: the contract-check (track 3) is a hook (`ContractViolation`), not wired.
Dev tests only; no S6 or held-out data was touched, no acceptance claim.
