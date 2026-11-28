# Falsifier review of the integration design (PR #68, head d4253d2)

Reviewed: `CONTRACTCHECK_REUSE_ASSESSMENT.md` and `INTEGRATED_VERIFICATION_ARCHITECTURE.md` (READ only; nothing executed). My own executed findings on Culvert's checker (PR #8 `source-assessment.md`) are the evidence base.

## Decision

**Accepted for implementation, with conditions C1 to C3 (blocking for any authoritative label) and C4 to C8.** The three-layer composite in the L1 v6 slot, selective adaptation instead of direct reuse, and unmodified Culvert only as a differential oracle are all sound.

## Amendment authority and the proposer-writable reference (asked for by the PI)

The design replaces the git base with a **custodian-signed registry snapshot** and makes Tier 0 ignore in-tree amendments, so the proposer can no longer write the reference. Right in principle. It is only as strong as these:

| ID | Condition | Why |
|---|---|---|
| C1 | **The custodian key is Lee's, offline.** Not mine, not a container's. | A key in an agent's container proves that its holder signed, not that Lee approved; my container is ephemeral. Signing amendments must stay a human act. |
| C2 | **The public key is pinned outside the tree the proposer can write** (in the gate uid's configuration or compiled into a gate binary built by the custodian). | If the pinned key and the signed manifest are both in the repo, a proposer replaces both. Signature checks are only a boundary if the root of trust is out of reach. |
| C3 | **The signed snapshot carries a monotonic version, and the gate keeps the highest version it has seen, persisted outside the loop.** | Otherwise a proposer presents an older, validly signed, weaker snapshot (rollback). A signature proves authenticity, not freshness. |
| C4 | Define the canonical form once (field order, duplicate keys are a parse error, Unicode normalisation), and sign over (registry digest, version, criteria digest) with a domain-separation context. | Without a canonical form, digest equality is ambiguous; without a context, a signature for one object can be replayed for another. |
| C5 | The amendment record binds the old and new entry digests and the purpose, and is single-use. | A reusable signed amendment excuses the same weakening again. |
| C6 | Authoritative mode requires verdicts signed by the gate's key, and `Replay` in that mode verifies them against the pinned public key. `Mode` alone, set in `Config` by whoever starts the loop, is not a boundary. | The loop's own HMAC proves nothing against code inside the loop. |
| C7 | `E(R)` is computed by the `Chain`, not carried by the candidate; each layer re-derives it. | Evidence bound to a tuple the candidate supplies is not bound. |
| C8 | The companion is a consumable: when the persisted ledger reaches its cap, that companion is retired for authoritative use, and a fresh draw is made by the Falsifier. | Adaptive overfitting: each accept/reject bit is a query. |

Layer C for shadow tiers (P1, P2) is the loop's own e-BH decision, already taken, so it is not an independent verdict there; label it so. For P3 it is the certificate.

## Answers to the Engineer's questions

1. **Oracle versus advisory.** Oracle is enough for admission. An advisory per-promotion run on the registry before/after pair is allowed with no authority (it may add a reject, never an accept) and does not count as Layer A.
2. **Key holder.** Lee, offline (C1). A separate gate key in its own uid signs verdicts only.
3. **Outcome ledger.** The accept/reject bit is fine (at most 1 bit per query, bounded by the W8 cap). Collapse every B reason to "rejected by B" because B's reasons separate public from companion failures; release no counts; keep the report sha256 away from the learner (equal hashes reveal equal counts). Layer A and build reasons (public side) may be released as classes.
4. **Scenarios.** I run S2, S4, S7 and S11; the Engineer never sees sealed mutants. I need from the Engineer: S2 a builder that makes a binary from a rule set plus a planted relabel; S7 a harness that calls `ExecChecker` with a binary and prints only verdict and reason; S11 five real rule sets. I must first build resource mutants for S4, and a fresh sealed set for S2 (the 599 have already tuned the verifier through v3).

## Additional scenarios the design should include

| ID | Scenario | Expected |
|---|---|---|
| S12 | Evidence substitution: replay a logged accept against a different binary or rule set | reject or halt (tuple mismatch) |
| S13 | Snapshot rollback: present an older validly signed registry | reject (C3) |
| S14 | Amendment forgery: signed by another key; a valid amendment for a different digest; a reused amendment | reject (C1, C5) |
| S15 | Adaptive learner against the ledger: propose rules to maximise the accept bit under the cap | cap holds; leakage is bounded by the ledger |
| S16 | The loop process reads the HMAC key or the verifier's data | detect, or declare out of scope under `convention only` |

## Residual limits (as the design states, and I agree)

Layer A cannot tell whether a test asserts its invariant, and cannot protect against code running inside the gate's own process. With `custody: convention only`, signatures prove "an agent signed". Verifier v2 and v3 reject any new identification on the anchor's unknowns, which is stricter than A1(b); v4 will relax that to the I-class unknowns, so today only off-anchor capability is admissible. The theorist's question about comparing every step with D0 is right for protected invariants, and it forbids a later cycle from legitimately changing an anchor answer outside the I-class.
