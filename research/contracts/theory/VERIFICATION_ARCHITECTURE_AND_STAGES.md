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

## 3. Stage plan

Each stage has owner lanes, an exit criterion, a stop rule and the approval needed. Stages are sequential at the gates; unrelated tracks continue in parallel (project instruction). No stage starts without its entry condition.

| Stage | What (Lee's step) | Entry | Exit criterion | Stop rule | Approval |
|---|---|---|---|---|---|
| **S0** theory and falsification review (now) | theory (this folder); independent source-level challenge of the Culvert assessment and the theory (step 1) | brief | Falsifier report on G1 to G10 and on the hypotheses; PI reads both; unresolved disagreements listed | PI finds the approach does not help: stop at S0 and keep only the written findings | none beyond the current brief |
| **S1** protected baseline (step 3) | Engineer freezes the anchor; inventories contracts into E/I/U; records `Pi_0` typed; Falsifier takes custody of held-out and commits hashes; owner signs the anchor | S0 exit and PI go | `Pi_0` committed and hashed; a list of E, I, U with the owner's decisions on U items that matter; acceptance criteria hashed *before* any candidate exists | the essential set cannot be agreed (then the approach has no object) | **Lee** (anchor, `Pi_0`, thresholds); Phase C design approval already required by the project |
| **S2** minimum verification core (step 2) | in this order: certifier, regex analyser, governance model, wrapper-kernel proof if applicable (FORMAL_VS_EMPIRICAL §4); executor around `replay`; Tier 0 pinning | S1 exit | H-C-15 met; H-C-16 (a) and (b) met; certifier and analyser cross-checks clean | a tool needs an unapproved dependency (stop and ask); size bound exceeded | engineering lane; any new dependency needs the owning lane and licence review |
| **S3** gate red-team (step 5) | Falsifier runs the defect suite D1 to D10 against the gate; Engineer repairs; at most three rounds | S2 exit | H-C-14 rates met, H-C-17 met | after three rounds a D4 or D5 miss remains: the gate is not fit for S6 | Falsifier reports to PI; Lee informed at the decision point |
| **S4** variants A to D under the gate (step 4) | run the four variants as the first use case, experimental verdicts separate from authoritative ones | S3 exit | H-C-18; results classified by contract and attributed by ablation | variant A fails any contract: the harness is wrong, stop | the existing 10% stop applies to A only |
| **S5** decision point | PI and Lee decide whether the gate is demonstrably effective and whether to proceed to autonomy | S3 and S4 exit | written decision against the PI rule of H-C-12 and H-C-14 | no go: keep the gate as a verification service for the detector and stop here | **Lee**; nothing autonomous starts without this |
| **S6** autonomous proposal and iteration (step 6) | proposer agents generate, implement and evaluate architecture-level candidates inside the harness; budgeted gate channel; error spending; red-team proposer runs | S5 go | H-C-19 to H-C-21 as stated; every accepted candidate has a ledger and evidence record | any Tier 0 violation accepted (H-C-21): halt S6, return to S3; ledger budget exhausted: stop and refresh the pool | Lee at S5; budgets and pool sizes fixed in advance |
| **S7** reuse study for other Culvert products | paper study only: classification of Culvert's registry (H-C-22), WAF rule collision on public rules (H-C-23, licence review first), core/adapter boundary design (H-C-24, H-C-25) | S5 go (earlier on paper if cheap) | design note per product with explicit limits | no implementation in another product without Lee's separate decision | **Lee** for any change outside the detector |

**Order of cost and value.** S1 and the first half of S2 (certifier, governance model, Tier 0 pinning, anchor) deliver most of the protection (closes G1 to G3, G9, G10 and the leakage channel) for modest effort. The mutation ratchet (H-C-05) and the collision analyser are
next. S6 is where most of the uncertainty and risk is and is deliberately last.

## 4. Acceptance criteria summary (for the PI)

1. **For continuing past S3:** D4 and D5 rejection rate 1.0 under the stated threat model; D3 at least 0.9; false rejection at most 0.1; ledger consistent with access log; certifier and analyser cross-checks clean.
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
