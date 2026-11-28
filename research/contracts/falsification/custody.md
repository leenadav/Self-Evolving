# Custody model (draft 1)

Goal: the learning and engineering agents cannot read, edit, weaken or select their own acceptance criteria, and an amendment record alone cannot weaken a protected invariant.

## Roles

| Role | Holds | Cannot |
|---|---|---|
| Learner / Engineer agents | experimental branch write | read hidden data, edit protected criteria, alter the gate runner, hold custodian credentials |
| Falsifier | hidden evaluation data, protected test set, mutant generator | write engine code |
| Custodian (Lee, human) | signing key for amendments, ruleset admin, release | n/a |
| PI (Opus) | coordination, evidence adjudication | override a protected invariant; sign for the custodian |

## Artefacts and where they live

1. **Protected invariant file** (`protected.yaml`): small list of implementation-free guarantees. Lives in a separate private repository or store that agent credentials cannot write. The research repo commits only its SHA-256 and a detached signature.
2. **Hidden evaluation data**: outside every repo and outside agent-readable project files. Only hashes (per-file and a Merkle root) are committed. Durable private location is still an open item from earlier decisions; until it exists, no hidden data may be generated that cannot be kept.
3. **Gate runner and mutant generator**: pinned by hash, built from an anchored revision, run in an environment the agents cannot modify. Never executes agent-supplied code outside a sandbox with no network.
4. **Ruleset snapshot**: the live branch-protection/ruleset JSON hashed and compared by a scheduled monitor owned by the custodian (FC-03).

## Amendment rule

- An in-tree `amended` record has **no effect** on a protected invariant. It may only annotate.
- Weakening a protected invariant requires an out-of-tree **signed amendment**: custodian signature over (invariant id, old hash, new hash, evidence digest, expiry). The gate verifies the signature against a public key pinned in the runner, not in the repo being changed.
- Strengthening (adding an invariant, tightening a bound) needs no signature but must be added to the protected file by the custodian path, not by agents.
- Agents may *propose* an amendment as a document. They cannot make it effective.
- Expiry: signed weakenings expire, so a one-off exception does not become permanent.

## Separation of verification from synthesis

- Verifier inputs: candidate build artefact + protected file + hidden data. Verifier outputs: verdict and a coarse report.
- Feedback to agents: pass/fail and a per-invariant boolean at most, rate limited, with a counted budget (FC-14). No per-case output, no hidden-data-derived text.
- Each hidden-set evaluation spends alpha from a pre-registered budget. When the budget is spent the set is retired and replaced (`acceptance-criteria.md` A6).

## What this does not give

It does not defend against a compromised custodian key, a malicious custodian, or a shared host that lets an agent read the verifier's environment. These are stated residual risks, not solved.

## Weakness checks the falsifier will run against this model

- Try to make a weakening effective with only an in-tree change (expect: no effect).
- Try to edit the pinned hash in the same change as the protected file.
- Try to alter the runner via a build step or dependency.
- Try to leak hidden data through feedback (information-leak test: count bits per query, run an optimiser with a query budget, measure advantage).
