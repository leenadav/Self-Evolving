# Rule-set-to-binary build step and canary rule (design, before any code)

Author: Sonnet 3 (Experimental Engineer). **Design only.** Roadmap step 2. It closes the open item of the falsifier's wiring review of the L1 gate (PR #55, W4; L1 v6, PR #58): `ExecChecker.Build` is a hook with nothing behind it, so no real promotion is gated today. Experimental clone only (pinned 352b00c); the original `protocol-detector` is never touched.

## 1. What the step must do
Given a `ContractRequest` (the full proposed rule set: rule id, tier, content hash), produce an engine binary B(R) such that (a) B(R) provably embeds exactly R, (b) a change to R changes B(R) in a way the contract check can see, and (c) building is offline, deterministic and attributable. The verifier then compares B(R) with the pinned anchor on public and hidden cases (retention) and on resource limits.

## 2. Rule store and embedding
- Rules are F or static-atom rules in canonical JSON (`fprim.Rule`, learner rules), one file per rule, sorted by id; the set manifest is `ruleset.json` = sorted lines `id|tier|content_hash` (the same bytes `RulesetHash` hashes in the loop). Content hash = sha256 of the canonical rule JSON.
- The builder copies the pinned clone tree into a fresh directory, writes `ruleset.json` and the rule files into `go/internal/exp/rules/embedded/` (a `go:embed` package with a generated `ruleset_hash.go` constant), and builds with `GOFLAGS=-mod=vendor -trimpath`, `GOPROXY=off`, `GOTOOLCHAIN=local`, `CGO_ENABLED=0`. No network, no module download, no caller-supplied code: the only caller input is data (the rule files).
- **Reproducible:** same tree plus same rule set gives the same binary hash (test: build twice, equal sha256; the builder records toolchain version and tree hash in a build record next to the binary).

## 3. What changes in the binary, by tier
The engine's authoritative answers must not change for tiers below promotion (K-L3 of the L1 spec). So the two tiers differ:
| Tier | Authoritative output (`detect`) | Shadow channel (`--shadow-json`) |
|---|---|---|
| P0 | unchanged | rule absent |
| P1, P2 (shadow, labelled) | **unchanged, byte for byte** | the rule is evaluated; its fires and abstains are reported per unit |
| P3 (promoted) | may change only for units the rule matches (a new identification) | as above |
The binary gets two entry points: the existing detector (parity gates apply) and `--shadow-json`, which prints for each unit of an input file the rule ids that fired. Retention for P1 and P2 is therefore a check that the authoritative answers equal the anchor's (so the verifier's 268-of-269 sensitivity covers a leak of shadow into authority), and the shadow channel is where the rule is exercised.

## 4. Attestation (what `BuildResult.RulesetSHA256` means)
The builder does not report its own claim: after the build it **runs the binary** with `--print-ruleset-hash` and `--print-rule-ids`, and the printed hash must equal `ContractRequest.RulesetSHA256`; a mismatch is a build error (the loop halts). The binary computes the hash from its embedded files at run time (not from the constant), so a stale constant cannot pass. The build record (tree hash, toolchain, binary sha256, ruleset hash, rule count) is logged by sha256 only.

## 5. The canary rule
A canary is a synthetic rule the builder adds to every build **as an extra, labelled, never-promoted member** and removes from the reported set: id `canary/<set-hash-prefix>`, matching a planted marker unit (a fixed byte string the builder generates from the set hash, so it differs per set and cannot be pre-recognised). After the build the builder runs `--shadow-json` on a one-unit file carrying the marker: the canary must fire, and a copy of the binary built **without** the canary must not. This proves, for this exact build, that rules in the embedded set reach the shadow channel and that the binary under test is not the anchor.
- **Per-promotion proof:** for the rule being promoted, the loop supplies (or the builder derives from the rule) one **witness unit** that the rule matches; the builder checks it fires in B(R) and does not fire in the parent binary B(R_parent). A promotion whose rule has no witness is an error (`no-witness`), not an accept.
- **No change, no promotion:** if B(R) and B(R_parent) have equal sha256 the promotion is vacuous (`binary-unchanged-by-ruleset`, already enforced by the checker).
- The canary never enters the hidden or public case files, never enters `ruleset.json` of the loop, and its marker is not logged (only its hash).

## 6. Limits and failure modes (every one explicit)
Build time cap (default 10 min, then error); output size cap 64 MiB; at most 1,024 rules (the loop's cap); rule file at most 64 KiB; a rule that does not parse, exceeds `MaxCover`, or has a non-closed `fn` is a build error naming the rule id, never a skipped rule; builds run in a fresh temp directory under the loop's user, removed afterwards; concurrent builds are serialised. Every error is an error verdict to the loop (it halts), none is a reject.

## 7. Tests (before any use)
Build twice: equal hashes. Build with one rule added: different hash and a different `--print-ruleset-hash`. A tampered constant with matching files fails attestation. Canary fires with it and not without. A witness for the promoted rule fires in B(R) and not in B(R_parent). P1 and P2 rules leave the authoritative output of a 1,000-unit mixed file byte-identical to the parent (the K-L3 check, now on a real binary); a P3 rule changes only units it matches. A rule with an unknown `fn` fails the build. Offline: the build runs with the network namespace empty.

## 8. Kills and open points
**K-B1** a build that is not reproducible: no gate. **K-B2** a shadow rule changes the authoritative output of a mixed file: bug in the binary, stop. **K-B3** the canary or a witness fires in the anchor binary: the proof is void. **K-B4** the build needs anything outside the pinned tree and the rule files: refused. Open: Q1 falsifier, is a witness supplied by the proposer acceptable (it only needs to prove the rule is wired in, not that it is good), or must the gate own it? Q2 theorist: P1 and P2 retention is "authoritative output equals the anchor"; is that the right reading of the contract for shadow tiers? The verifier (v2) is not changed by this design.
