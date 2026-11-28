# Independent review of the L1 v5 contract wiring (Falsifier)

Reviewed: `research/engineering/l1_loop` at `claude/l1-loop-contract` (12437f4, L1 v5: `contract_exec.go`, `Config.Contract`, `gateContract`). I read the Go source and ran the Python-side probes below. I did **not** build or run the Go package (it needs the engine's `go/internal/exp`, not in my container), so every Go-side finding is READ, not executed.

**Verdict on the three questions: (1) Must a promotion invoke the verifier? Not enforced: it is opt-in. (2) Does a failure block? Yes for reject and error. (3) Is the verifier unmodifiable from the loop? No, in four ways.**

## Findings

| ID | Sev | Finding | Status | Fix |
|---|---|---|---|---|
| W1 | S1 | **The gate is opt-in.** `gateContract` returns without checking when `Config.Contract == nil` or `next < ContractFromTier`; `DefaultConfig` leaves `Contract` nil. A loop built without a checker promotes ungated, and a caller can raise `ContractFromTier` to skip tiers. | READ | Refuse to construct a loop that can change the authoritative rule set without a checker; make `ContractFromTier` a constant, not a config field. |
| W2 | S1 | **Anchor, public cases and companion are not pinned.** `ExecChecker` pins only the script hash. `Anchor`, `PublicCases` and `Env` (`VERIFIER_PRIVATE_DIR`) come from the caller. Pointing the anchor at the candidate makes any candidate accept (v1: same binary as anchor and candidate gave ACCEPT). | CONFIRMED on v1 | **Fixed in verifier v2:** the verifier checks the anchor, public cases and both companion files by sha256 and exits 2 on mismatch (tested: weak anchor gives `pin mismatch: anchor`, exit 2). |
| W3 | S1 | **Module planting beats the script hash.** Python puts the script's directory first on `sys.path`. A `hashlib.py` next to `verify_retention.py` runs instead of the stdlib module, and the verifier exits 0 (accept) with its own logic never running, while the script still hashes to the pin. `PATH=/usr/bin:/bin` also picks the interpreter. | CONFIRMED | In `ExecChecker`: run `python3 -I -B` with an absolute interpreter path (tested: with `-I` the planted module is ignored and the verifier runs and rejects), and copy the verified script into a fresh read-only directory, hash the copy, and execute the copy (the hash-then-exec window is also a TOCTOU). The verifier cannot defend itself, because the hijack happens before its code runs. |
| W4 | S1 | **Nothing binds the binary to the proposed rule set.** The verifier tests whatever `Build` returns. A `Build` that returns the anchor binary gets ACCEPT for any rule. Also an open question: L1 candidates are shadow rules, so if the built binary's answers do not depend on them, retention is vacuous for them. | READ (anchor-as-candidate CONFIRMED) | `Build` must be gate-owned (not supplied by the party that proposes rules), log the binary's sha256, and the loop must check it equals `candidate_sha256` in the report. State what answer change a promotion is supposed to cause, and add a canary rule that must change the binary's answers. |
| W5 | S2 | **Reject and error are mixed up.** v1 exited 1 for an error verdict, which the loop reads as reject: a missing private dir or a broken data file silently disables the rule instead of halting. An uncaught failure at import also exits 1. | CONFIRMED (v1, missing private dir gave exit 1) | **Fixed in v2:** ERROR verdicts exit 2. The loop should also treat a reject with no report hash as an error. |
| W6 | S2 | **Replay trusts logged verdicts.** `Replay` re-applies `contract` events without checking that they came from the verifier. The log chain is unkeyed, so anyone who can write the log can forge an accept and recompute it. Only the report sha256 is logged, not checked. | READ | Keep the verifier's report outside the loop's write access and have the verifier sign (keyed MAC held by the custodian) each verdict; replay checks the MAC. |
| W7 | S2 | **Same-user execution leaks the hidden data.** The loop starts the verifier with `Env` including the path of the companion, as the same OS user. Anything running as the loop, including candidate-building code, can read it. This is the `custody: convention only` limit made concrete. | READ | Run the verifier as a separate OS user or container; the loop gets an exit code and a report hash only. |
| W8 | S3 | **Query cap resets.** `MaxQueries` counts in memory and defaults to 0 (no cap); restarting the loop resets it. Every query leaks bits of the companion. | READ | Persist the ledger outside the loop; default to a finite cap. |

**What holds.** Reject refuses the promotion, leaves the rule set unchanged and disables that rule. Error, unknown outcome and panic halt the loop (fail closed). Verdicts are logged in the hash chain. Since the gate runs before `Commit`, a reject needs no rollback, because nothing was committed; the `ContractViolation` path does roll back.

## Verifier v2 (this PR)

`verify_retention_v2.py`, sha256 `2fe8f8acc077cad8757f6a0446e790b8ec77fe74e2cf0180389a633a5a9047bd`. **The v1 pin (461a7f7b...9584) is superseded; the Engineer must repin.**

| Change | Why |
|---|---|
| Anchor, public cases and both private companion files pinned by sha256; mismatch is exit 2 | W2 |
| ERROR verdicts exit 2, REJECT exit 1 | W5 |
| CPU gate: median of 11 alternating pairs; if the ratio lands in (1.10, 1.25], one fixed extra batch of 22 pairs is pooled (a rule, not a retry until green) | CPU noise |
| A8 scaling slope measured on prefixes of the public cases (min of 9 runs per size) and **reported, with only a gross +0.5 guard enforced** | see below |

**A8 scaling is not enforced at the signed +0.10 margin.** On the anchor against itself, the CPU slope differs by up to 0.14 (1 false reject in 8 runs) because the runs are about 1 s. A gate that rejects the anchor is worse than none. Enforcing +0.10 needs longer inputs (a larger synthetic corpus), which Lee's data rules allow for synthetic inputs but which I have not built. **Still not implemented:** the A8 ceiling test, the 16 MiB single-flow growth test, and the named 271-case list.

Sensitivity control on the 599 sealed mutants, run on the pre-final text of v2 (the final file differs only in exit codes for ERROR, not in any verdict): 268 of 269 answer-changing rejected, 29 of 29 crash or hang rejected, 40 of 40 unchanged accepted. The one accepted loses a single hidden identification, inside the signed 0.995 floor. CPU noise after the borderline rule: not re-measured at scale; the earlier anchor-against-itself ratio ranged 0.90 to 1.17 (14 runs) with the median-of-11 rule alone.

If the L1 hook has not yet been wired to anything that builds an engine binary from a rule set (the Engineer says the build step is not done), none of this gates a real promotion today.
