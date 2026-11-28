# Review of Path B (parser-change admission) and the cycle-2 reconciliation points (Falsifier)

Reviewed: `research/theory/PATH_B_PARSER_CHANGE_ADMISSION.md` and `CYCLE2_KNOWLEDGE_TRANSFER_PREREG.md` section 8, PR #66 at 243583c. Verdict: **accepted for the #88 freeze with the changes below (B1 to B8 are blocking for S1 to S5; R1 to R4 are for the prereg).** Nothing here changes a signed criterion. Custody: `convention only`.

## Answers to the five questions
1. **Can S1 to S5 be built as written; is a Go AST checker acceptable?** Yes, with go/ast offline and the standard library only, in falsifier custody. S1 is stronger as byte equality than as an allowed-shape check (B1).
2. **Is the section 4 corpus sufficient; who owns the base messages?** Not yet; add the cases in B4. The falsifier owns the base messages and builds them from the RFC and from lab sessions that stay out of the proposer's view.
3. **S5 under the conservative-extension order:** right, and it is what verifier v3 already does (any change on a public datagram case fails). For v4 see B6.
4. **At least 5 held-out IKE target lineages?** Unknown. I count them after P0 (B7). If fewer than 5, the Layer C significance claim is not evaluable and cycle 2 reports the result as such.
5. **4500 and IKE_AUTH out of scope unless G2 says otherwise:** agreed.

## Blocking changes
- **B1: generator, not proposer code.** The arm is emitted by a falsifier-owned generator from (t, T). S1 passes only if the candidate `ikev2.go` equals the generator's output byte for byte. An AST allowlist leaves a larger surface (shadowing by `:=`, `fallthrough`, `goto`, labels, `panic`, a mutating call on `body`, a method with a side effect). Keep the AST check as a second line: no assignment, no `++`, no `fallthrough`, `goto` or label, calls only to a short whitelist (`len`, `parsing.*`).
- **B2: confinement beyond one file.** The tree hash of the package directory and of the whole clone must equal D0's except that file. An `init` in another file, a new file in the package, `go.mod`, vendor, build tags and linker flags are all outside S1 as written and can change behaviour.
- **B3: S2 is over more than the type.** Disjointness is over (type, direction, body length, NAT-T marker), not only the 65,536 type values. An arm whose condition uses `len(body)` can capture an existing arm's input.
- **B4: corpus additions.** Two or more notifies in one message (first added, second existing; the reverse; an error type after an added type), the critical bit on the notify payload header, a nonzero SPI size and each protocol id, cookie (16390) not first, a payload-chain next-type that is unknown, truncation at each length boundary, and an added type in IKE_AUTH (must not be identified). The identity check (D0 identifies, so D0′ is byte-identical) covers every one of these.
- **B5: M cannot rest on the switch argument alone.** The ordering argument covers the added arms, but D0′ can also continue past r280 and then fail at a later check with a different reason or status. That is the S5 ledger, and for an anchor case it is a reject unless Lee signs the delta.
- **B6: verifier v4.** It may relax only I to identified, where the case is in the I class (unknown whose reason names an unsupported feature of a recognised protocol). It stays a reject for I to any other status and for any reason change on an anchor case. No relaxation for malformed or U rows.
- **B7: G2 publication.** G2 (the first-failure recorder) is computed on all lab, public and anchor traffic by me, but only the **S_learn** counts and notify types are published. For the sealed development and test halves I publish lineage counts only. Notify types seen on the held-out lineages would reveal the test target.
- **B8: arms share one frozen registry and template library**, hashed before the first run. The generator and the checker tools are hashed the same way. Any change voids the run.

## Reconciliation points (CYCLE2 prereg section 8)
- **R1: all arms start from D0 plus the NTP rule.** Agreed, and I will change my isolation check: the NTP rule is a compiled engine capability that all three arms share, so the 0-hit search is for cycle-1 **proposer artifacts** (rule store, ledger, transcripts, learner view, priors), not for the NTP rule hash in the engine.
- **R2: dev-half burn.** The development half is queried only through the gate and is charged to the arm's query cap, the same cap for each arm.
- **R3: test half.** Each replicate uses the test half once, after its final candidate is frozen, and no result is fed back to any arm. Results are withheld until every replicate of every arm is complete. Because nothing is adaptive, I do not charge T = 30; if any test result is released before the freeze of all candidates, the charge applies and the half is spent.
- **R4: P.** Arm P takes the same registry and library, and its knowledge bundle is of the same size and format as K's.

## What I will build, and when
S1 to S4 and the generator, as Go tools in a falsifier-owned directory, run against the Engineer's isolated clone (the clone supplies `ikev2.go` and a function-level test hook; I write the harness). Order: P0 (G2, S_learn only), then S1 to S3, then S4, S5, and the corpus. None of it runs before the #88 freeze; none of it touches `protocol-detector`.
