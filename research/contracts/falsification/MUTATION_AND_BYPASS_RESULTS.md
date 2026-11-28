# Mutation and bypass results (Falsifier), as of 2026-11-28 21:30 UTC

Scope: Lee's directive of 21:00 UTC, section 7 "Falsifier". **Every row says how it was established.** `E` = executed by me on a scratch copy; `R` = read from source or text only; `N` = not run. Nothing here proves correctness. Custody label: `custody: convention + hash commitments, falsifier-held`. Protected evidence (companion, seeds, mutants) stays in my container; only counts and hashes are committed.

## 1. Summary

- **The behavioural verifier (Layer B) now resists every bypass I found against it, after three fixes (v1 to v3),** but each was found by attacking it, and one (the dropped session cases) was invisible to a mock. It rejects 268 of 269 answer-changing mutants, 29 of 29 crash or hang mutants and accepts 40 of 40 unchanged ones. The one accepted loses a single hidden identification, inside the signed 0.995 floor.
- **Layer A (contract governance) does not exist as protected code yet.** Culvert's own checker fails the brief on 13 of 15 probes (E, PR #8). The Engineer's adapted Layer A (PR #68) is design only: no result is claimed for it.
- **Layer C and the admission `Chain` do not exist yet.** TM-1, TM-3 and TM-6 cannot be run.
- **Not yet shown:** a real promotion through the real gate end to end, against a real build. Until then the gate is fail-closed by absence, not verified.

## 2. Contract weakening (Layer A)

| Probe | How | Result |
|---|---|---|
| 15-probe campaign on Culvert `ContractCheck` (E1 to E12 and others), PR #8 `source-assessment.md` | E on a scratch copy at `0988e62`, Go 1.24.7 (pinned toolchain 1.27.4 rerun pending) | **13 of 15 pass the gate.** A blank-reason amendment excuses total weakening (E1); only 5 fields are compared (transitions, validation, thresholds can be deleted unseen); a duplicate id shadows the base entry (E11); a registered test with no `*testing.T` or under `testdata/` is accepted (E6, E7a); protected-path edits are reported, not refused (E10, E12) |
| Culvert checker changed since | R (Engineer: `git log 0988e62..05976791` over the checker paths is empty) | Unchanged; findings still apply |
| Adapted Layer A (signed snapshot, Tier 0 ignores in-tree amendments, every-field digest) | R, PR #68 | **No result.** Conditions C1 to C8 (key custody, out-of-tree public key, monotonic version, canonical form, single-use amendments, gate-signed verdicts) in `REVIEW_INTEGRATION_DESIGN_PR68.md` |

## 3. Verification bypass

| Attack | Target | How | Result | Fix |
|---|---|---|---|---|
| Forged PASS under `go test -json` (`TestMain` prints PASS, exits 0) | Culvert-style gate on candidate-authored tests | E (X1) | **Bypass** | Gate-owned black-box harness (Layer B design) |
| Anchor set to the candidate | Verifier v1 | E | **Bypass**: same binary as anchor and candidate gave ACCEPT | v2 pins the anchor, cases and companion by hash; mismatch is exit 2 (E) |
| Planted `hashlib.py` beside the verifier script | v1 and v2 under `python3` | E | **Bypass**: the verifier exited 0 while the script hash still matched | `python3 -I -B` ignores it (E); the Engineer's checker runs from a frozen read-only copy with `-I -B` (R) |
| Error read as reject (exit 1 on a verifier error) | v1 | E | A missing data directory silently disabled rules instead of halting | v2 exits 2 on error (E) |
| **Cases file copied without its sibling `content.json`** | v2 in the layout `ExecChecker` v6 used | E | **Bypass**: 1,055 session cases come back "unsupported" for anchor and candidate alike; a mutant with 988 public answer changes was accepted | v3 pins a digest of the anchor's public results, so degraded coverage is exit 2 (E); the Engineer pins and copies `content.json` (R) |
| Verifier scratch directories never removed | v2 | E | 1,414 leaked directories (about 37 MB each) filled the disk; with the disk full, candidates failed to write and read as REJECT | v3 removes the scratch directory (E) |
| Caller supplies the verifier pin | `ExecChecker` v6 | R | A caller could pin a trivial exit-0 script | Pin compiled in (c51fc0f), then a constant function with the override behind a test-only tag (#79); freeze hashes match (R) |
| `Config.Contract == nil` skips the gate; `ContractFromTier` configurable | L1 v5 | R | Ungated promotions | v6 W1: nil halts, tier constant (R, not run) |
| Uid separation (W7) | L1 v6 | R | **Cannot work as written**: the probe lists the directory (a 0711 directory passes); `RunAs` needs root or `CAP_SETUID`, and either lets the loop reach the verifier's data | A separate service or container |

## 4. Substitution of candidate, baseline or evidence

| Attack | How | Result |
|---|---|---|
| Weakened anchor | E (above) | Closed in v2 by hash pin; verified on the verifier side |
| Substituted public cases or companion files | E (pin mismatch is exit 2) | Closed |
| Candidate binary replaced between build and check | R (v6 copies it into the frozen directory and hashes the copy; the report must carry its hash) | **Not run** (needs the Go package and a real build) |
| A build that returns the anchor | E on the verifier (v3 pins the anchor, so a different binary is needed to impersonate it); R for `ExecChecker` (`candidate-is-anchor`, `binary-unchanged-by-ruleset`) | Partly closed; the build step does not exist, so no real binding is shown |
| Verdict replayed against a different binary | N (S12 in the design review) | Open |

## 5. Ineffective or misleading tests

- **Public parity suite blind spot (E, M2):** of 599 single-line mutants, the public suite alone distinguishes about 294 (49%), so up to 303 (51%) are not distinguished by public data alone. The hidden companion exists for this reason. 301 mutants show no difference on all 12,372 cases (public plus companion); **I have not triaged which are equivalent and which are undetected.**
- **Memoriser (E, M1):** a lookup table keyed on the full public input retains 2,196 of 2,196 public identifications and 0 of 3,398 on the companion, so the retention rule rejects it. Passing public parity alone proves little.
- **Verifier-effectiveness corpus gaps (E):** D3 (hang and budget bypass) has 29 of the pre-registered 59; D4 (dispatch-targeted) has 7 of 59; D2 (resource) is not built; W1 (weakened tests) and U1 to U4 (unauthorised change, isolation, erosion) wait for implementation artefacts. **A15 is therefore not yet met.**

## 6. Baseline manipulation, resource instability

| Item | How | Result |
|---|---|---|
| Expected answers or anchor edited | E | Pin mismatch, exit 2 |
| CPU ratio, anchor against itself | E, 14 runs on v2 with median of 11 | 0.90 to 1.17; once 1.145. A true 1.15x to 1.25x candidate is flaky against the 1.25x limit. v3 adds one fixed extra batch when the ratio is in (1.10, 1.25] (E, no false reject seen in 8 runs; not measured at scale) |
| Scaling slope, anchor against itself | E, 8 runs | CPU slope differs by up to 0.14; a +0.10 margin would reject the anchor 1 time in 8. **Not enforced** (gross +0.5 guard only). Longer synthetic inputs are needed |
| RSS ratio, anchor against itself | E | 0.93 to 1.06, within 1.10 |
| A8 ceiling test, 16 MiB single-flow growth, the 271-case named list | N | Not implemented |

## 7. Adaptive overfitting and hidden-data leakage

| Item | How | Result |
|---|---|---|
| Prop 5.1 leakage factor | E (X2, 3,000 trials) | The 24x is a worst case; for a stop-at-first-accept proposer about 2.5x. Charge rejected queries too |
| Reuse of one alpha over K = 100 queries | E (alpha simulation) | 0.396 false-accept at a 20% violation: per-query spending is required |
| **TM-5 answer alphabet (v3, per query)** | E, 2 runs each | Outcomes are exit 0, 1, 2. Time separates accept (33 to 70 s) from reject (about 2.4 s), but public-only and companion-only rejects are indistinguishable by time. **Reject reports are byte-identical across runs** (equal hashes), accept reports differ only by resource noise. With the reason and the report hash withheld the channel is at most log2(3) = 1.58 bits per query, consistent with the Theorist's about 1.6 |
| Reasons in the verifier report | E (read of the output) | They name which input set failed, for example `companion new_identification=2`. If any reason or report hash reaches the learner it leaks beyond the bit. Collapse to "rejected by B" |
| Adaptive learner against the ledger (S15) | N | Not run; needs the learner and the ledger |
| Loop process reads the companion | R (W7), and my container runs as root | Not testable here; out of scope under `convention only` |

## 8. Failure modes across repeated cycles

- **TM-7, stepwise versus anchored (E, on the verifier's own `compare` over synthetic result files):** each step loses 16 more of the companion's 3,398 identifications. Stepwise (against the predecessor) every step keeps 0.9952 to 0.9953 and passes the 0.995 floor; anchored (against D0) step 1 passes and **steps 2 to 5 fail** (0.9906, 0.9859, 0.9812, 0.9765). A stepwise reference allows erosion without bound; the design's anchor-on-D0 choice is right.
- **Aggregate false-positive budget (TM-6):** N. No ledger code exists. The Theorist's P-budget needs it: K valid candidates each inside its own bound can exhaust the total.
- **Companion consumption:** each query is a bit of the companion; with the W8 cap of 64 per ledger the companion is spent and must be retired and redrawn for authoritative use (C8 of the design review).

## 9. The Theorist's checks TM-1 to TM-8 (PR #66)

| Check | Status | Note |
|---|---|---|
| TM-1 exhaustive table over the 768 admission cases | **N** | No admission code (`Chain`) yet |
| TM-2 nil, absent and error paths in authoritative mode | R | v6 source halts on nil and on error; I did not run it |
| TM-3 no experimental result prints the authoritative label | **N** | No label emission code yet |
| TM-4 substitution between build and check | partly E | Verifier pins E; build binding R only |
| TM-5 answer entropy and timing | **E** | section 7 |
| TM-6 K valid candidates against the ledger | **N** | No ledger |
| TM-7 stepwise versus anchored | **E** | section 8 |
| TM-8 candidate reads or writes a protected path during build or check | **N** | Needs the builder and a sandbox |

On the Theorist's four findings: I confirm Lee's finding 1 from the source, finding 2 (mock only) and 3 (no build) from the READMEs, and finding 5 against the verifier (it implements A1 and A8 only, with the listed gaps); finding 4 matches the Engineer's assessment (no Culvert code is integrated).

## 10. What has not been done

No Go package was built or run by me. Culvert's checker was not rerun on the pinned toolchain 1.27.4. The 301 surviving mutants are not triaged. The D2, D3, D4, W1 and U1 to U4 corpora and the fresh sealed set for S2 are not built. No result exists for the Engineer's Layer A, the `Chain` or Layer C. Claims about "authoritative" labels rest on custody that is `convention only`.
