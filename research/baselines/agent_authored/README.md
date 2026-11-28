# Independently agent-authored baselines (NOT human-authored)

Every artifact under this directory was written by a fresh Claude agent context. None is human-authored.
Genuine human-authored baselines may be added later and must live in a separate directory.

## Isolation
The author did not read: research/theory/, research/experiments/, research/engineering/, any other
falsification file, the learner code, or any held-out data. Allowed sources: STAGE2_BASELINES.md (procedure),
SIGNATURES.md in protocol-detector (DSL), training fixtures named by the PI, and general protocol knowledge.
protocol-detector was not modified.

## Contents
- `primitives/codebook.json`: hand-authored primitive library (transfer-track arm A2), see `primitives/README.md`.
- `PROVENANCE.md`: every source consulted and time per protocol.
- `rules/`: B-AGENT rules for the draw H03 H05 H06 H08 H09 H12 H13 (reported as agent-written, never as B-HUM), see `rules/README.md`.

Status: draft.
