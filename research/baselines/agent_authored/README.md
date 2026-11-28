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
- `rules/`: B-HUM-style rules (added once the PI supplies the protocol draw; none yet).

Status: draft. Rules pending the draw.
