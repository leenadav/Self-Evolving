# Data governance and cross-dataset leakage audit

Applies after Lee's approvals (2026-11-28): (1) a fresh independent agent authors the hand-built baselines (labelled **independently agent-authored, not human-authored**); (2) real client/server software on isolated loopback may generate training data; (3) public sample captures (e.g. the Wireshark sample library) may be used subject to licensing, privacy and provenance checks. The approvals do not bypass any research gate. The Falsifier holds exclusive custody of held-out data and runs this audit.

## 1. Split unit and independence levels
A sample's independence is checked on five axes. Held-out data must be disjoint from train/dev/negative on **all five**:
1. protocol family (and its lineage cluster, as committed by the Falsifier);
2. implementation (software product plus major version line; two versions of one codebase are one implementation);
3. capture session (one run, one pcap file, one container start);
4. source (a public archive, a contributor, a repository);
5. payload content (exact and near duplicates, section 4).

A held-out protocol must not be in the source set or its lineage cluster (no second LDAP/Kerberos/SMB test).

## 2. Provenance record (required for every sample)
id, split, family, implementation, session, source URL or generator, license, retrieval date, sha256 of the payload, shingle sketch. A sample without all fields is blocking. Loopback traffic also records the software name and version, container or image digest, command line, and the seed/time of the run. Public captures also record the original file hash and the file's stated origin.

## 3. Handling rules
- **Captures are untrusted input.** Parse them only with our own bounded parsers in a sandbox; never open them with a dissector that executes content or fetches resources; never follow links; bound sizes.
- **Privacy.** Public captures can hold personal data or credentials. Keep only the first-message bytes needed, drop addresses and payload bodies beyond the window, and do not store or publish anything identifying. When a capture's provenance or license is unclear, exclude it.
- **Licensing.** Record the license per file; Wireshark sample captures have mixed or unstated terms, so each file is checked individually and files without a clear grant are not committed to this repository (hashes only).
- **Prefer independently generated real traffic.** Loopback runs of real software are preferred to public captures and to synthetic fixtures. Public captures are a secondary tier: widely published captures are likely in LLM training data and may have been seen by the authors, so they cannot be held-out evidence without a closed-book probe (FX-06).
- **Isolation.** Loopback only, no external network, no user traffic, and no root capture of the host's real interfaces. Any run must conform to the repository's AGENTS.md.

## 4. Duplicate and leakage checks (each blocking)
1. Exact payload hash shared across splits.
2. Near duplicates: Jaccard similarity of 4-byte shingle sketches at or above 0.8 between a held-out sample and any train/dev/negative sample (a bottom-64 sketch estimates it).
3. Shared family, implementation, session or source between held-out and any other split.
4. Missing provenance or license.
5. Cross-dataset: the same capture mirrored in two public archives (compare payload hashes, not file names).
6. Re-derivation: held-out traffic must not be produced by the same generator process or software build as any training source.

Tool: `leakage_audit.py` (stdlib only, self-tested). Held-out custody: the Falsifier publishes only sketches and hashes for the audit, never payloads; the Engineer and the baseline author receive pass/fail per round and fresh held-out per round (T8).

## 5. Independence requirements for the agent-authored baselines (A2)
The baseline agent must not have access to: the learner or harness code, `research/theory/`, `research/falsification/`, `research/experiments/`, any held-out data or sketch, or this audit's held-out records. It receives only a frozen list of published idioms and the protocol-detector's public documentation if the PI allows. Its codebook is hashed and committed before any target exists, and every result using it says "independently agent-authored baseline". It may share a model family with the learner author and the generators, so author-side correlation is bounded, not removed; a human-authored baseline may be added later.

## 6. Reporting
Each round publishes the audit output (counts of records per split, findings by code) with the run. A blocking finding invalidates the affected held-out sample, which is replaced from a fresh draw, not patched. Results never include a held-out sample with an unresolved finding.

## 7. Limits
Sketch similarity does not catch semantic duplication (the same protocol exchange regenerated with different nonces); axes 1-3 are the defense there. The tool trusts the manifest's labels; mislabeling is a process risk. Public archives can change; each retrieval is hashed.
