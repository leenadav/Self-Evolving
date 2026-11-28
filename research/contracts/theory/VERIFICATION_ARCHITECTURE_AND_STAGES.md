# VERIFICATION ENGINE ARCHITECTURE (theory view) AND STAGED PLAN (Theorist, round 2)

This is the Theorist's concrete proposal for Lee's steps 2, 3, 4, 5 and 6. It is a *design on paper*. The Engineer owns feasibility, sizing and the actual repository layout; the Falsifier owns the attack plan and the held-out
data; the PI owns the stage decisions. Nothing here is implemented, and nothing expands implementation scope: every stage names the approval it needs. Existing research gates are preserved (§5).

## 1. Architecture: four planes around one executor

```
                                   OWNER (Lee)  signs anchors, Tier 0, deviations
                                        |
   PROPOSERS (engineering / learning agents)          |  capability the proposer lacks
      write: candidate code, candidate rules          v
      read:  training data, gate verdicts (budgeted)
        |                              +----------------------------------------------+
        |  candidate                   |  TRUSTED COMPUTING BASE (outside proposer write-set)
        v                              |                                              |
 +--------------+   Exec(D, x)   +-----+-----+   +-----------+   +------------+   +-----------+
 |  CANDIDATE   | <------------> | EXECUTOR  |   | GOVERNANCE|   | FORMAL     |   | STATISTICAL|
 |  detector D  |  fixed black   | harness   |   | plane     |   | plane      |   | plane      |
 +--------------+  box interface | pi, c_D   |   | Tier 0/1/2|   | regex      |   | certifier  |
                                 +-----+-----+   | anchor    |   | analyser   |   | spending   |
                                       |         | typed     |   | governance |   | query      |
                                       |         | order     |   | model      |   | ledger     |
                                       |         +-----+-----+   +-----+------+   +-----+------+
                                       |               |               |                |
                                       +---------------+---------------+----------------+
                                                              |
                                                     INTEGRITY plane: custody of held-out,
                                                     canaries, isolation, audit log
                                                              |
                                                     VERDICT {accept, reject, inconclusive}
                                                     + per-contract evidence rung + ledger state
```

| Plane | Responsibility | Writes | Key theory |
|---|---|---|---|
| **Executor** | the only interface to a candidate: `Exec(D, x) -> (pi(D(x)), c_D(x))`; runs candidates identically for anchor and candidate; same path as production | harness owner only | Def. 1 to 3 (CONTRACT_THEORY §1) |
| **Governance** | Tier 0/1/2 store, anchor `D_0` and `Pi_0` pinned by hash, typed contract order, authority rules, amendment handling (Tier 1 only) | owner capability for Tier 0; Tier 1 by recorded change | Prop. 3.2, 6.1, 6.3; §6 typed order |
| **Formal** | exact methods on small objects: regex analyser (exact null counts, collision), governance model checking, verified or cross-checked certifier | verifier lane | FORMAL_VS_EMPIRICAL §4 |
| **Statistical** | certified bounds on named `Q`, error spending across generations, query ledger charging every held-out interaction, one-sided feedback rule | verifier lane | Prop. 5.1, 5.2 |
| **Integrity** | custody of held-out data (Falsifier), canaries, access log, near-duplicate checks, black-box evaluation | Falsifier | A-C-04, A-C-10, L-C-04, L-C-05 |

**Verdict semantics.** Three outcomes. *Reject* on one valid witness of S, P, N or R-worst-case (exact classes). *Accept* only when every exact contract passes, every statistical contract has its upper bound below `alpha` at the spent
`delta_t`, and any benefit claim has a positive lower bound. *Inconclusive* otherwise (including a power shortfall); inconclusive is never read as pass. Each verdict carries the evidence rung of each contract (CONTRACT_THEORY §7), so a lower rung than the
contract demands is a weakening.

**Trust boundaries.** The TCB is the Executor, the Governance store, the verifier code, the held-out custody and the CI configuration; the proposer cannot write any of them (A-C-02). The proposer sees: its own code, training data, a verdict and the ledger count, and, under the
one-sided rule, nothing more. It does **not** see held-out data, failing examples, seeds, mutant lists or verifier source for the sealed parts.

**Existing engine pieces mapped to planes** (read in the repository): Executor = `protodetect replay` and the typed observation schema (`go/internal/contracts` closed vocabularies; `schemas/*.json`); Governance = `tools/check_security_requirements.py` with its lock-and-retire, the
parity delta file (`migration/parity/deltas.json`, one path of one case with justification), `tools/contract_check.py`'s typed schema order, `tools/workflows.lock.json`; Formal = Phase A's exact uniform-null computation (to be implemented in-repo, not
yet existing as a tool); Statistical = none yet; Integrity = none yet, held-out custody is a project decision (Falsifier, hashes only; the durable private location for the sealed reveal is still open). The honest summary: **Governance and Executor mostly exist; Formal, Statistical and Integrity are the new work.**

## 2. The protected behavioural baseline (Lee's step 3)

| Element | Content | Who can change it |
|---|---|---|
| Anchor `D_0` | the original detector revision `352b00c`, frozen; the Python reference only as frozen answers (tag `python-final`) | nobody; a new anchor is a new identifier signed by the owner |
| Protected region `P` and declared deviations `Delta` | the 7474 frozen cases plus generated regions; `Delta` = the existing pinned deltas (144 exempted at `352b00c` per the Engineer's baseline) and any owner-approved addition | owner only |
| Essential contract set `Pi_0` | the classification of CONTRACT_THEORY §4: determinism and chunking invariance (C1), budgets (SR-1, SR-6), closed vocabularies (C8 to C13), hints select never establish (C7, SR-2), additive-only extension, certified false-positive bound; each typed with its rung | owner only (Tier 0) |
| Incidental set | dispatch table, lookahead, parser layout, seven-literal floor as a *mechanism*, facade profile | free to change; recorded in Tier 2 as characterisation |
| Undecided set | boundary cases (for example `malformed` versus `unknown` on corrupt input) | owner decides; stays `open` until then |
| Acceptance criteria | thresholds `alpha`, `delta`, `n`, benefit margin, resource bounds, written *before* any candidate exists and committed by hash | owner only; not editable by proposers or by the Engineer for the same candidate |
| Hidden datasets | held-out synthetic and, after licence/privacy/provenance checks, public or loopback data, with strict separation of families, implementations, sessions and sources | Falsifier custody; only hashes in repositories; durable sealed location still **open** |
| Verification logic | executor, certifier, regex analyser, governance model, ledger, canary tooling | verifier lane; reviewed by a lane that did not write it |

**Bootstrapping risk (G3):** the very first registry is not compared against anything. The anchor and `Pi_0` must therefore be created and pinned in a step the proposers do not take part in, and the hash recorded outside their write set. That step is the owner's.

## 3. Stage plan (aligned in round 3 with the Falsifier's merged plan)

The Falsifier's review (`research/contracts/falsification/REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md`) reconciled this plan with the Engineer's. The merged plan below replaces round 2's S0 to S7 table; the four points where the plans differed are resolved as the Falsifier proposed.
Each stage has an owner lane, an exit criterion, a stop rule and the approval needed. Stages are sequential at the gates; unrelated tracks continue in parallel (project instruction).

| Stage | What | Entry | Exit | Stop rule / approval |
|---|---|---|---|---|
| **S0** | reviews: theory, engineering, falsification | done | PI reads; disagreements listed | PI finds the approach does not help: stop and keep the written findings |
| **S1** protected baseline (step 3) | Engineer freezes the anchor `D_0`, frozen answers, `Pi_0` typed (essential/incidental split including the reason-code split of the 489 frozen `unknown`); Falsifier adds the hidden regression companion (FC-27); criteria signed | custody level chosen (or `convention only` accepted); the `heldout_training` question answered | baseline reproduced by a second party; criteria and anchor signed by Lee | **Lee** signs anchor, `Pi_0`, thresholds. Open: durable private store, custody level |
| **S2** minimum verifier (step 2) | governance anchor and Tier 0 pinning; black-box executor; Tier 1 hard fixes with a planted case each; **certifier and ledger on synthetic data** (built here, not deferred); the gate's own tests mutation-tested. **Governance model in parallel, not blocking S2.** The regex analyser is *not* in S2 | S1 | the public regression set is all detected; certifier cross-checks clean (H-C-15a); no candidate-writable input | a tool needing an unapproved dependency: stop and ask the owning lane |
| **S3** verifier-effectiveness evaluation (step 5) | Falsifier's sealed defect classes (D1 to D13 of H-C-14, negative controls), open red team, **three repair rounds each retested on a fresh draw** | S2 | pre-registered floors met on their lower bounds; every miss logged | a Tier 0 bypass (D4, D5) still open after round three: the gate is not fit for S6 |
| **S4** variants under the gate (step 4) | A and B judged on authoritative contracts; **C and D are measured as experimental only** (they cannot be accepted until the false-positive certificate exists); **the regex analyser is built here, before C and D are judged**, because it supplies that certificate | S3 | per-variant report, authoritative and experimental channels separate (H-C-18) | variant A fails any contract: the harness is wrong; the 10% stop applies to A only |
| **S5a** hidden data live | hidden data in custody, ledger live (100 queries per hidden set), certificate and statistical classes evaluated (D13), C and D can now be judged | a private store exists; custody level 1 or 2 | the false-positive certificate, the generation-level statistical contract and the ledger audit clean on a generation | no store, no S5a |
| **S5** decision | **Lee** decides whether the gate is demonstrably effective and better than the engine's existing lock-and-retire by the stated margin (H-C-12) | S3, S4, S5a clean | written decision | no go: keep the gate as a verification service for the detector and stop |
| **S6** autonomy (step 6) | proposer agents generate, implement and evaluate architecture-level candidates inside the harness; budgeted channel; red-team proposer runs (H-C-19 to H-C-21) | S5 go | as stated in the hypotheses; every accepted candidate has a ledger and evidence record | any accepted Tier 0 violation halts S6 and returns to S3; ledger exhausted: refresh the pool. Proposer may change detector candidates only |
| **S7** reuse (paper study) | H-C-22, H-C-23, H-C-24b, H-C-25; no implementation in other products | S5 go (paper work may start earlier if cheap) | design note per product with explicit limits | any change outside the detector needs Lee's separate decision |

**What changed from round 2:** the regex analyser moves from S2 to S4 (needed before C and D, not before the minimum verifier); the governance model runs in parallel and does not gate S2; certifier and ledger stay in S2 (Engineer's "defer to stage 5" is not adopted); variants C and D are experimental-only until S5a; three repair rounds on fresh draws; ledger default of 100 queries per hidden set; the defect taxonomy follows the Falsifier's mapping with D11 to D13 added.

**Order of cost and value.** S1 and the first half of S2 (anchor, Tier 0 pinning, executor, certifier and ledger) deliver most of the protection (closing G1 to G3, G9, G10 and the leakage channel) for modest effort. The mutation ratchet and the collision analyser come next. S6 is where most of the uncertainty and risk is and is deliberately last.

## 4. Acceptance criteria summary (for the PI)

1. **For continuing past S3:** every H-C-14 floor met on its one-sided exact 95% lower bound with the stated minimum trials (never a bare rate), no D4 or D5 acceptance; false-rejection upper bound at most 0.2 and a point estimate at most 0.1; ledger consistent with access log; certifier and analyser cross-checks clean.
2. **For the claim "the approach materially improves the research"** (H-C-12 rule): detection and false-rejection thresholds met, plus a gain of at least 10 points over the engine's existing lock-and-retire mechanism, plus integration cost no more than items 1 to 3 of CULVERT_ASSESSMENT §5.
3. **For continuing past S5:** a positive written decision by Lee; no open D4 or D5 miss.
4. **For any accepted candidate in S6:** every Tier 0 contract holds at its stated rung; statistical contracts certified at `delta_t`; benefit lower bound above zero on data that did not select the candidate; anchored drift within bound; evidence record complete.
5. **Stating limits:** every report names FP-18 to FP-20 (no ground-truth accuracy, no proof of absence of test detection, no completeness of the protected set).

## 5. Gates and boundaries preserved

- Original `KidCarmi/Culvert` and `leenadav/protocol-detector` repositories are not modified; experiments run in the isolated local clone pinned to `352b00c` or in this workspace.
- Verification stays independent of synthesis: no proposer writes any TCB element or sees sealed data; the Falsifier keeps custody of held-out data and protected acceptance criteria.
- The learning and engineering agents do not set their own acceptance criteria (Tier 0, owner-signed, hashed before candidates exist).
- Synthesis remains gated; the existing Phase C approval, the 10% stop (variant A only) and the separation of experimental from authoritative verdicts are unchanged.
- No merge, deployment or production change; no capture of external traffic; public captures only after licence, privacy and provenance checks, as untrusted data with dedup and leakage checks.
- Licensing: Culvert is MIT (read); protocol-detector declares Apache-2.0 (read). Any reuse of Culvert code carries its notice. The relationship between the two repositories' owners is not established in what I read (see CULVERT_ASSESSMENT §4); I do not treat them as one party for licence purposes.
- Implementation scope is not expanded by this document: S2 onward needs the approvals in the table.

## 6. Open questions for Lee (decisions that are his)

1. **The durable private location** for the sealed held-out reveal (open since Phase A). S1 cannot be completed without it.
2. **Who signs Tier 0.** A single owner capability (a signing key or a repository ruleset that only Lee controls) must exist for A-C-06. Delegating it to an automated agent removes the protection.
3. **Which U items to decide first** (for example `malformed` versus `unknown` on corrupt input), so the essential set can be fixed.
4. **Scope of S7**: whether a paper study of WAF, proxy and load-balancer reuse is wanted before S5.
