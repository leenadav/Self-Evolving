# Independently agent-authored baselines (NOT human-authored)

Everything here was written by a fresh Claude agent context. None is human-authored. Genuine human-authored baselines, if added, go in a separate directory.

## Isolation
The author did not read research/theory/, research/experiments/, research/engineering/ (except the description format in RUNNER_README.md), other falsification files, learner code or held-out data. It saw the Self-Evolving PR listing (titles and bodies), which must stay in the B-AGENT label when results are reported. protocol-detector was not modified.

## Contents
- `descriptions/agent_descriptions.json`: 48 full-spec first-message descriptions (no held-out data). sha256 `f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c`.
- `RULES_CUSTODY.md`: hashes of the B-AGENT rules for the falsifier's B-HUM draw. The rules themselves are in the falsifier's custody and are not in this repository, so the M-versus-B-AGENT comparison stays blind.
- `PROVENANCE.md`: sources consulted and time spent.
- The A2-agent primitive codebook (25 primitives) is in PR #7 as `baselines/a2_agent_codebook.json`; its sha256 is `0337fe4fbdaa487d11b21baabec1d52b8d19e1a7bdefbb64a4b3b42375fb0bbd`.
