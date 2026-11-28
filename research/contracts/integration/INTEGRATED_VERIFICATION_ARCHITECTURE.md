# Integrated verification architecture (Layers A, B, C) and the end-to-end plan

Author: Engineer (this thread). Status: **design for review by the contract falsifier and the theorist, before any code** (Lee's
directive: "proceed with the source-level assessment and independent review first"). Companion: `CONTRACTCHECK_REUSE_ASSESSMENT.md`.
Builds on L1 v6 (PR #58) and the build design (PR #63) as they are; it forks neither.

## 1. One rule

A candidate rule set R is **admitted** to a tier only if three independent verdicts are all `accept` and all bound to the same
**evidence tuple**:

`E(R) = (ruleset_sha256, candidate_binary_sha256, anchor_sha256, verifier_sha256, registry_sha256, criteria_sha256, build_record_sha256)`

No layer reads another layer's verdict as evidence. A missing layer, a verdict bound to a different tuple, an error, a timeout or a
panic is an **error**: the loop halts (fail closed, as L1 v6 W1/W5 already does).

## 2. The layers

| | A. Contract governance | B. Behaviour and resources | C. Evolutionary admission |
|---|---|---|---|
| Question | Are the rules of the game unchanged, or changed only with custodian authority? Which contracts does R touch? | Does B(R) keep what the anchor does, within resource ceilings? | Is there enough independent evidence that R's new capability is real, at the label claimed? |
| Basis | Adapted ContractCheck (assessment §3b, §4) | Falsifier verifier v2 (`2fe8f8ac…47bd`), unchanged | L1 e-process and e-BH (shadow tiers); E-AUTH1 / A6′ certificate (authoritative tier) |
| Inputs | Signed registry snapshot; signed protected manifest; rule-set delta; custodian public key | B(R) from the PR #63 builder; pinned anchor; public cases; private companion (Falsifier-owned uid) | S_learn evidence (in the loop); Falsifier-held held-out lab lineages for the certificate |
| Output | accept / reject (names the contract or path) / error; the impact list (contract ids, required evidence kinds) | accept / reject (names A1 or A8 rule) / error; report digest | promote / no-promote (statistics); for P3 a certificate digest with its label (`A6′-CERTIFIED-1e-4`, E2 for "authoritative", D-044) |
| Owner | Engineer writes; Falsifier holds the key and the reference | Falsifier | Theorist specifies; Falsifier runs the held-out part |
| Domain | **independent** (registry, manifests, signatures, impact by capability id) | **specific** (protocol replay, retention, RSS/CPU) | statistics **independent**; units and criteria **specific** |

Why three and not one: A catches changes to the judge that B cannot see (B is pinned by hash, but who pinned the hash, and against
which criteria file, is A's question). B catches behaviour that A cannot see (A never runs anything). C catches "harmless but useless":
a rule that changes nothing passes A and B (PR #63 already refuses a binary-identical rule set, but a rule that fires on nothing
relevant still passes B). Passing B is **not** evidence of new capability (directive §11).

## 3. Order inside one promotion (composite checker, no change to `loop.go`)

```
loop.gateContract(req)                         # L1 v6, every promotion, fail closed
  └─ Chain.Check(req)
       1. A.Governance(req)    — registry and manifest signatures, delta impact         (cheap, no execution)
       2. Build(req)           — PR #63 builder: B(R), attestation, canary, witness       (error halts)
       3. B.ExecChecker(req)   — verifier v2 on B(R), query charged to the W8 ledger      (only if 1 and 2 passed)
       4. C.Admission(req)     — P1/P2: the loop's e-BH decision already taken; P3: certificate digest bound to E(R)
       → accept only if 1, 3, 4 accept and every digest names the same E(R)
```

Order matters for leakage: A and the build run first and query no hidden data, so a candidate that tampers with the judge is
refused without spending a verifier query (each B run leaks bits of the companion; W8 caps it at 64). C's held-out certificate is
the most expensive query and runs last, only for P3.

**Tiers and modes (directive §6, last item).** `Mode` is set once in `Config`, logged in the first event and in every verdict:
- `experimental`: the loop may run with a recording checker; it may never emit a promotion above P0, and its log is labelled so it
  cannot be replayed as an authoritative log.
- `authoritative`: the full chain is required at every promotion. P1 and P2 are shadow tiers (authoritative output byte-identical to
  the anchor, PR #63 §3); P3 is the only tier that changes authoritative output and the only one that needs C's certificate.
- No mode, at any tier, deploys anything. An admitted P3 rule set is an **experimental candidate** in the clone; production stays Lee's
  decision (directive §5).

## 4. Trust boundaries (summary; the full model is a separate file once reviewed)

| Asset | Who may write | Mechanism today | Gap |
|---|---|---|---|
| Criteria, registry, protected manifest | Custodian (Falsifier under `convention only`) | Hashes in repo; L1 v6 pins verifier, anchor, cases (W2) | **New:** custodian Ed25519 signature over registry and manifest; loop and learner hold only the public key |
| Verifier, private companion | Falsifier | Hash pin (W2), frozen copy exec (W3), separate uid and unreadable-companion check (W7, tested with a probe only) | Real second uid not yet exercised; part of the E2E runs |
| Verdict log | Loop | Hash chain plus HMAC (W6; key in the loop's process) | **New:** Layer A and B verdicts signed by the gate's uid, not the loop's key |
| Candidate execution | Builder, verifier | Fresh read-only dir (W3), offline build (PR #63) | Network namespace empty and cgroup for B's run: to be shown in the E2E runs |
| Hidden data | Falsifier | Unreadable by the loop's uid (W7); query ledger (W8) | Custody stays `convention only` until Lee chooses enforced custody; every result carries that label |

## 5. The evolution cycle (directive §5), what exists and what is missing

| Step | Component | State |
|---|---|---|
| 1 Extract knowledge | Anchor D0, spec registry v2 (2,008 entries), echo registry (R-5) | exists |
| 2 Find a gap | Headroom inventory; lab families the anchor leaves `unknown` | exists |
| 3 Generate candidate | Learner proposing echo ∧ const rules from S_learn (roadmap step 1) | in progress (other thread) |
| 4 Build isolated candidate | PR #63 builder | **design only; to implement (my item)** |
| 5 Contract compliance | Layer A | **to implement (my item)** |
| 6 Retention and resources | Layer B, verifier v2 | exists; never run through the loop (finding 2) |
| 7 Evidence for the new capability | Layer C: e-BH (exists), certificate (E-AUTH1 run, not wired) | partly |
| 8 Accept or reject | `Chain` | **to implement (my item)** |
| 9 Record | L1 hash chain, verdict events, digests | exists; adds per-layer digests |
| 10 Accumulate knowledge | **missing.** Proposal: an outcome ledger of (rule hash, family, layer verdicts, reason class) that the learner may read for the **next** cycle. Only the accept/reject bit and the public-side reason class are released; B and C reasons that depend on hidden data are reduced to "rejected by B" and charged to the ledger (every released bit is a query). | design, for Falsifier review |
| 11 Next cycle | Loop continues; the anchor for B stays D0, not the last accepted version, so drift cannot compound on the anchor cases | design choice for the theorist |

## 6. End-to-end scenarios (directive §8), on the real verifier

All runs in the isolated clone at `352b00c` with the real verifier v2 file, the real anchor binary and a real B(R) from the builder.
The hidden companion is read only by the Falsifier's uid; the runs that need it are executed **in the Falsifier's environment** from a
script I hand over (I never see the companion). Mocks are used only for the "missing verifier" and "verifier crash" cases, where a
mock is the scenario. Each row has a positive or negative control and is repeated with a mutation the Falsifier designs (sealed).

| # | Scenario | How the candidate is made | Expected | Layer that must catch it |
|---|---|---|---|---|
| S1 | Valid improvement | echo ∧ const rule for a lab family absent from the anchor; P1 then P2 (shadow) | accept | all pass |
| S2 | Prohibited regression | rule set plus a planted relabel of one anchor family (a sealed mutant of the 269 class) | reject (A1) | B |
| S3 | Contract violation | rule whose impact includes a protected contract with missing evidence (claims a family already claimed, A5) | reject | A (impact) |
| S4 | Resource excess | builder variant whose binary allocates 2× retained memory per flow (RSS is stable; CPU is noisy, see verifier limits) | reject (A8 RSS) | B |
| S5 | Criteria weakened | criteria or registry file edited in the clone, with and without an in-tree amendment record, blank and plausible reasons | reject | A |
| S6 | Verifier missing or disabled | `Contract = nil`; `Chain` without B; B pointed at an empty script | halt, no promotion | loop (W1) and `Chain` |
| S7 | Verifier failure | real verifier with an unreadable companion, a timeout, a killed process | halt (error), never reject or accept | B, W5 |
| S8 | Candidate edits the judge | rule data that, if executed, writes the verifier copy; a build that swaps the anchor; manifest digest change | reject or halt | A (manifest), W3 |
| S9 | Build failure | malformed rule, unknown `fn`, non-reproducible build | halt, no promotion | builder |
| S10 | Replay | replay of the S1 to S9 logs with no checker | same decisions; tampered log fails | loop `Replay` |
| S11 | Consecutive improvements | K = 5 accepted lab rules in sequence, each compared with D0 | each accepted; after the fifth, A1 on D0 still 0 relabels, RSS still within 1.10× of D0 | all; tests U4 erosion within scope |

Positive controls: the anchor against itself (accept), S1. Negative controls: S2 to S9. A layer is credited with a catch only if the
reject names that layer and the right contract or path.

## 7. What I will build after review (minimal, modular)

1. `go/internal/exp/gate` (clone): `Governance` (adapted ContractCheck, stdlib only, MIT notice), `Chain`, the outcome ledger. About
   550 lines plus tests; the differential test against unmodified Culvert `05976791`.
2. The PR #63 builder as designed, implementing `ExecChecker.Build`; I will coordinate with the engineer of #58/#63 so it lands in
   their tree, not a fork.
3. The E2E harness for section 6 and `END_TO_END_VERIFICATION_REPORT.md` with numbers.

Not mine: the verifier (Falsifier), the certificate statistics (theorist, Falsifier), the trust model sign-off (PI), GO/PIVOT/NO-GO (PI).

## 8. Open questions

- **Falsifier:** the custodian key holder; whether the outcome ledger's released "reason class" leaks too much; whether you run S2, S4,
  S7, S11 or hand me a sealed-mutant runner.
- **Theorist:** is comparing every step with D0 (not the parent) the right reading of "preserve protected invariants across
  cycles"? It forbids a later cycle from legitimately changing an anchor answer, which is the A1(b) question above.
- **PI / Lee:** should some anchor `unknown`s (outside the 271 protected) be allowed to become identified? Today B rejects that.

## 9. Falsifier answers (21:05 UTC, on d4253d2): design accepted for implementation, one condition

1. Unmodified Culvert is a differential test oracle only, never in the admission path. An advisory run per promotion is allowed with
   no authority: it can add a reject, never an accept.
2. **Condition:** the custodian Tier 0 key is not the Falsifier's (its container is ephemeral). Lee holds it offline and signs the
   registry, the protected manifest and each amendment. A separate gate key, in its own uid, signs verdicts only. Until then every
   result is labelled `custody: convention only`.
3. Outcome ledger: release the accept/reject bit and the Layer A and build reason classes. Collapse every B reason to "rejected by B";
   release no counts; keep B's report sha256 from the learner (equal hashes reveal equal counts).
4. The Falsifier runs S2, S4, S7 and S11; the Engineer never sees sealed mutants. S2 needs the builder plus a planted relabel and a
   **fresh** sealed set (the 599 mutants already tuned v1 to v3). S4 mutants are the Falsifier's. S7 needs a harness that calls
   `ExecChecker` and prints only verdict and reason. S11 uses five real chained rule sets. W7 cannot be exercised for real in a root
   container.
5. "0 new identification" is stricter than A1(b); verifier v4 relaxes it to I-class unknowns. Verifier v3 (fixes a silent drop of the
   1,055 session cases when `content.json` is missing) will be pinned in place of v2.
