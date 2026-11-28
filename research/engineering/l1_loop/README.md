# L1 loop skeleton (Sonnet 3, Engineer)

Implements the engineering part of `LOOP_L1_SPEC.md` (theorist, commit 1471426) in the isolated clone, additive only:
clone commits `dc00f76`, `6ef5acc`, and the monitor-floor commit (see `git log` in the patch) on branch `l1-loop` (cut from `cgate-v2` @ cd59946), new package `go/internal/exp/l1`, no engine file touched.
Sources are `src/*.txt` (copy, strip `.txt`), the format-patch is `l1_loop.patch.txt`, hashes are in `L1_FREEZE.sha256`.
Built with `GOTOOLCHAIN=go1.27.4 GOPROXY=off GOFLAGS=-mod=vendor`.

| Piece | Where | What it does |
|---|---|---|
| e-process | `eprocess.go` | LR e-process per rule and tier eps (P1 5e-2, P2 1e-2, P3 1e-3), alternative eps/10; exact `T0`; e-BH with family size m |
| Shadow evaluator | `loop.go` `Observe`, `adapter.go` | candidates get a private window copy, panic/work/time caps; authoritative output and window are digested before and after: a change halts, rolls back, takes no evidence (K-L3) |
| Promotion, demotion | `loop.go` | e-BH over rules in the tier, family size = rules that ever entered the tier; monitor (eps_d = 2 eps, alt 3 eps_d; CUSUM floor M = max(1,M)*LR, D-033 / spec 12.1: demote one tier at h1 = 1e3, to P0 at h2 = 1e5; the promotion e-process is never floored), re-entry (fresh E, permanent hit count, needs 2 t0 fresh units), retire after 2 demotions |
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
monotone (rules that ever entered the tier); a rule re-entering after demotion is a new e-BH pool member (m grows), but the 2^-k budget split of spec 12.2(a) is NOT implemented. Not done: the contract-check (track 3) is a hook (`ContractViolation`), not wired.
Dev tests only; no S6 or held-out data was touched, no acceptance claim.

## Revision v2 (falsifier review and D-033)
- Promote events carry `K` (rejections), `M` (family size), `Thresh` = m/(alpha k) and `Label` = "FDR\u22640.1 set-level, not per-rule"; they are in the hash chain and in replay. `Loop.Readout(id)` and `RuleInfo.Label` carry the label for every tier above P0 (test `TestPromotionCarriesEBHFieldsAndLabel`).
- `MonitorFloor` is on by default, h1 = 1e3, h2 = 1e5 (test `TestMonitorFloorOption`: alarm within 7 units of all-hit drift regardless of the clean history).
- Tests: 20 s full, `-race -short` 26 s, both ok.

## Revision v3 (D1, D2, order fix)
- **Order fix.** Evidence of one unit is folded into every rule first; demotion and promotion decisions are then taken (`decideTouched`, logged as `unit_end`), so e-BH sees up-to-date e-values for the whole pool and the result no longer depends on the order rules are visited in. e-BH for promotion into tier k+1 now ranks all rules at tier k or above (the union already promoted counts, spec 12.2). Consequence: with M identical clean rules all promote together at E >= 10 (k = M); the "one promotion out of M needs E >= M/0.1" figure holds when the others stay in the family but do not reject (test `TestEBHFamilySizeTightensWithMoreRules` uses junk rules).
- **D1** (`Config.MixtureMonitor`, default off): demotion monitor = mean of three floored components, reference null p <= eps, alternatives 2 eps, 4 eps, 8 eps; thresholds `MixH1 = 1e4` (one tier) and `MixH2 = 1e6` (to P0). Tests: a rule drifting to 3 eps is demoted within 3 x 170 units in >= 90 of 100 runs (K-L10 style); a clean rule (p = 3e-3) is not demoted in 20 runs of 20 000 units.
- **D2** (`Config.RiskWeighted`, `SetWeights`, default off): weights fixed before the first observation, sum to the pool size, logged as a `weights` event with their hash; rank by e x w, threshold m/(alpha k). Test: a w = 0.5 rule needs more units than a w = 1.5 rule; equal weights equal the unweighted loop; weights after data, or not summing to the pool, are refused; K-L11 style test: false promotion of boundary nulls stays within the budget. Promotion events carry the weight.
- Tests: full 56 s, `-race -short` 87 s, both ok.

## Revision v4 (F-API, PORT_DIFF section 3, falsifier PR #28)
- **`Applier`** (optional interface): `Applies(Unit) (key string, ok bool)`. `Observe` calls it after the hash check; `ok = false` means the unit is not an observation for that rule (stratum, reach); `key` is that rule's own dedup/collapse key, logged as the observation's `UnitKey`, so `Replay` is unchanged. A candidate that is not an `Applier` behaves as before (key = unit ID, `Reach()` length test), so existing candidates and logs are unaffected.
- **`Unit.Windows [][]byte`** (optional; `Window` stays the longest message): each message is evaluated on a private copy and the unit is a hit when any window fires. Non-Applier rules skip windows shorter than `Reach()`, and a unit with no message reaching the rule is not a unit for it. The authoritative-digest guard (K-L3) covers `Window` and every element of `Windows`. A busted evaluation's work is not charged to the loop total (unchanged from v3).
- Tests added: `TestApplierEligibilityAndCollapseKey`, `TestWindowsAnyFiringWindowIsAHit`, `TestWindowsDigestGuardCoversAllWindows`. Full package `ok` in 61 s; vet and gofmt clean. Not done: the six-stream Go-side copy of the falsifier's diff test (needs their generator; the streams are theirs).
- Clone commit e8c89b4 (local only). Sources and patch re-frozen in `L1_FREEZE.sha256`.

## Revision v5 (contract-check hook, falsifier verifier of PR #33)
- `Config.Contract` (`ContractChecker`, nil = off) and `Config.ContractFromTier` (default P1: every promotion). Before a promotion commits, the checker gets a `ContractRequest` (rule, from/to, parent version, the proposed full rule set with hashes) and answers accept, reject or error. **Reject**: the promotion is refused, the rule gets no further evidence (disabled), the rule set is unchanged, the loop continues. **Error, unknown outcome or panic**: fail closed, the loop halts (`contract-error`). Every verdict is an `contract` event in the hash chain.
- `Replay` never calls the checker: it re-applies the logged verdicts, so a log is replayable with any `cfg.Contract` (tested), and a log with verdicts removed fails to replay.
- `ExecChecker` runs the verifier as a black box only: `<interpreter> <script> <candidate-binary> --anchor A --public-cases C --json REPORT`, exit 0 accept, 1 reject, anything else error. It does not import or modify the verifier; the script must hash to the pinned sha256 (the freeze `461a7f7b...9584`) or the check is an error; the candidate binary comes from a caller-supplied `Build` (turning the proposed set into an engine binary is outside this package). Leakage control: only the sha256 of the verifier's report enters the loop log, and `MaxQueries` caps the number of runs (each leaks bits of the hidden companion).
- Tests (mock verifier only; the real verifier and its private data are never touched): accept, reject, error/panic/unknown outcome fail closed, not consulted below `ContractFromTier` or when nil, replay never calls the checker, exit-code mapping, documented argv, changed-verifier refusal, timeout, query cap, build failure, ExecChecker inside the loop. Full package `ok` (67 s), `-race -short` ok, vet and gofmt clean.
- Design choice for the falsifier to check: a reject disables the rule instead of halting the whole loop (the failure is attributable to one rule), an error halts. Not done: the build step that makes a candidate binary from a rule set.
- Clone commit (local only). Sources, tests and patch re-frozen in `L1_FREEZE.sha256`.

## Revision v6 (falsifier wiring review W1 to W8, PR #55; verifier v2)
Repinned to verifier v2, sha256 `2fe8f8acc077cad8757f6a0446e790b8ec77fe74e2cf0180389a633a5a9047bd` (v1 pin `461a7f7b…9584` superseded). Every item has a test that failed against v5 behaviour; the package passes in full (73 s) and `-race -short` on the contract tests.
- **W1 mandatory gate.** `Config.ContractFromTier` is gone (constant `contractFromTier = P1`, every promotion). A nil `Contract` (or nil `Signer`) refuses the promotion, logs a `contract` error event with reason `no-checker`, and halts the loop (fail closed). Statistics tests run behind a test-only accepting checker defined in `_test.go`.
- **W2 pinned inputs.** `AnchorSHA256` and `PublicCasesSHA256` are required and checked on the frozen copies; a candidate cannot supply an anchor (test: the candidate as the anchor gives `anchor-hash-mismatch`). The verifier pins its own private companion files.
- **W3 frozen, isolated execution.** Script, anchor, cases and candidate binary are copied into a fresh read-only directory, hashed there and executed from there (no hash-then-exec window). Interpreter must be an absolute path, run as `-I -B`. Test: a verifier whose own logic must run (sentinel file) is not displaced by a planted `hashlib.py`.
- **W4 build bound to the rule set.** `Build` returns `BuildResult{Binary, RulesetSHA256}`; the attested hash must equal `RulesetHash(proposed set)` (new field on the request), the binary must differ from the anchor and from the parent rule set's last accepted binary (a shadow rule that does not change the binary is `binary-unchanged-by-ruleset`), and the report's `candidate_sha256` and `anchor_sha256` must equal the hashes of this binary and the pinned anchor. The binary, report and rule-set hashes are logged. **Open:** `Build` is a hook the gate's owner must implement (the build step from a rule set to an engine binary still does not exist), and the canary rule the falsifier asks for needs that build.
- **W5 exit 2 halts.** Exit 2, a signal, a timeout or a failure to start is an error (loop halts); a reject or accept without a report bound to the binary and anchor is also an error, never a reject.
- **W6 tamper-evident verdicts.** The loop signs each verdict with `Config.Signer` (`HMACSigner`, HMAC-SHA256 over rule, hash, tiers, parent version, outcome, reason) into the new `Event.Sig` field (part of the chained hash); `Replay` verifies it and fails on a changed reason, a cleared signature, a flipped outcome (with the chain recomputed) or another key. **Limit:** the key is in the loop's process; it protects against a log writer who lacks the key, not against code running inside the loop.
- **W7 hidden data.** If `PrivateDir` is set and the loop's own user can read it, the check is an error (`hidden-data-readable-by-loop`); `RunAs` runs the verifier under another uid and hands it a chowned output directory. The run must be as a non-root loop user with the companion owned by the verifier's user. Tested with a replaceable probe, not with real second uid.
- **W8 persisted cap.** The query count is written (temp file, fsync, rename) to `LedgerPath` before each run; `MaxQueries` 0 means `DefaultMaxQueries` (64), never unlimited; a corrupt ledger is an error. Tested across a restart.
- Clone commit e509e17 (local only). Sources, tests and patch re-frozen in `L1_FREEZE.sha256`. Not done: the real verifier has not been run through `ExecChecker` (it needs the engine build and the falsifier's private data); the A8 ceiling, 16 MiB growth and 271-case list are the falsifier's open items.

### v6 addendum (falsifier finding on PR #58: content.json)
Copying the cases file alone made the verifier report 1,055 session cases as `unsupported`, and a mutant with 988 answer changes was accepted. `ExecChecker` now requires `ContentPath` and `ContentSHA256`: the file is copied beside the cases file under the name `content.json` into the same read-only directory, hashed there (`content-hash-mismatch` otherwise) and the check is `misconfigured` without them (test `TestExecCheckerCopiesPinnedContentBesideTheCases`). The verifier script pin (`PinSHA256`) is a configuration value: when verifier v3 (coverage digest pin, scratch-file cleanup) is published, repin to its hash; no code change is needed for that. Clone commit follows e509e17 (local only); sources, patch and freeze regenerated; package tests ok (70 s).

### v6 repin to verifier v3
Repinned from v2 (`2fe8f8ac…47bd`) to **verifier v3, sha256 `4d9b257cb5494ba5f8fa51bad64cdeb4cb07a27146769935621d51e7fae56c38`** (`verify_retention_v3.py`, PR #77; hash checked against the file at that PR's head). The constant `VerifierV3SHA256` records it (test `TestVerifierV3PinIsRecorded`); callers pass it as `ExecChecker.PinSHA256`, and the checker still hashes the frozen copy against whatever pin it is given. Pins in force: verifier v3, anchor, cases, `content.json`. Still open before any authoritative promotion (the falsifier's list): a real end-to-end run through `ExecChecker`, the build step and canary (design #63; the integration thread owns the composite checker and the builder), key and data custody outside the loop's process.

### v6 S2 fix: the verifier pin is compiled in
`ExecChecker.PinSHA256` is removed. The pin is the unexported package variable `verifierPin`, initialised to `VerifierV3SHA256`; callers outside the package cannot change it, so nobody who writes the configuration can pin another script (test `TestCallerCannotPinAnotherScript`: a trivial exit-0 script is refused with `verifier-hash-mismatch`). Only this package's tests replace `verifierPin` (to run a mock script) and restore it. A root of trust loaded from the gate's protected configuration is the integration thread's step; until then the pin in the binary is the root. Package tests ok (70 s).

## v6 S3 fix: the verifier pin is a constant

Falsifier finding S3 on PR #58: `verifierPin` was a package variable, so any file in package `l1` could reassign it.
Now `verifierPin()` is a function. A production build (`pin_prod.go`, tag `!l1testpin`) returns the constant `VerifierV3SHA256`;
there is no variable to reassign. The mock-script override (`pinOverride`) lives only in `pin_testhook.go`, compiled only under
the `l1testpin` build tag, so no production binary contains it.

Tests: run the contract tests with `go test -tags l1testpin ./internal/exp/l1` (the whole package, 70 s, ok). A plain
`go test ./internal/exp/l1 -run 'Production|CallerCannot'` runs the production-build checks (`TestProductionPinIsTheConstant`,
`TestCallerCannotPinAnotherScript`). `contract_test.go` carries the `l1testpin` tag because most of it runs a mock script.
The sources, patch and `L1_FREEZE.sha256` are refreshed; the other freeze entries are unchanged.
Still open (not part of this change): a real end-to-end run through ExecChecker, the build step and canary, and custody of key,
data and verifier outside the loop.

## v6: the query is spent after the build

Found by the integration thread: `ExecChecker` spent a ledger query before `Build`, so a build failure burned one of the finite queries
although the hidden data is only reachable when the verifier runs. The spend now happens after the build, the ruleset binding and the
candidate checks, and still before the verifier starts and still persisted first (W8). New test `TestPreRunFailuresDoNotSpendAQuery`
(build failure, build not bound to the ruleset, candidate is the anchor: zero queries). Full package with `-tags l1testpin`: ok (64 s).
Changed: `contract_exec.go`, `contract_test.go`, the patch and their freeze lines.

## v6: RunAs report directory

Falsifier finding from the first real run at #80 (4aa62d2): with `RunAs` set, `out/` was created 0700 and chowned to the RunAs uid, so the
loop's own user could not read `report.json` and every run ended as `report-missing-or-unbound`. `out/` is now 0755 owned by the RunAs
uid (only that uid can create files in it; the loop can read the report). New test `TestRunAsReportIsReadableByTheLoop` runs the mock as
uid 65534 and makes the mock fail unless `out/` is 755 and the report is world-readable (it failed first, with 700). It needs root to switch
uid, so it skips as non-root; the container runs the tests as root. Full package with `-tags l1testpin`: ok (65.6 s).

## v6: no credential code in the product tree (SR-60)

Found by the integration thread: `go test ./cmd/protodetect` failed `TestNoPrivilegeChangesAnywhereInTheProduct` because `contract_exec.go`
held `os.Chown` and `SysProcAttr{Credential: ...}` (the `RunAs` field, which I added for W7 and then widened in the RunAs fix). The test is a
security requirement and is not touched. `ExecChecker.RunAs` is removed. Replacement: the loop pre-creates `report.json` (0666) in an `out/` it owns
(0755), so a verifier running under another uid can write the report and nothing else, and the loop reads it without any chown. The gate sets the
credential itself through the new hook `PrepareCmd func(*exec.Cmd)`, supplied from code outside the product tree (the product contains no credential
code). Anyone who used `RunAs` must move that line to their gate-side `PrepareCmd`. The test plays the gate with uid 65534
(`TestPrepareCmdVerifierReportIsReadableByTheLoop`, which needs root and skips otherwise): the mock verifier fails unless `out/` is 755 and
`report.json` is 666. Verified: `go test ./cmd/protodetect` ok (privilege guard passes), full l1 package with `-tags l1testpin` ok (76 s).
