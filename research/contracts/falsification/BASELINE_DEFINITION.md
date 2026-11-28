# Protected behavioural baseline definition (Falsifier)

Status: PROPOSED. Defines what the baseline is and how it is pinned. It does not copy measurements; the Engineer owns measurement and the inventory in `research/contracts/engineering/ASSESSMENT.md`.

## 1. Anchor D_0

The anchor is the tuple below. A candidate is judged against it, never against its predecessor (stepwise comparison allows drift, Theorist Prop. 3.2).

1. Engine source: `leenadav/protocol-detector` at `352b00cce317ec513494ce4ce0e93fc25643ba63`, recorded together with a tree hash computed by the Falsifier from an independent checkout. The original repository is never modified.
2. Frozen answers: `migration/fixtures/cases.json`, `migration/fixtures/golden/`, derived from tag `python-final` (`5cb35d2`). 7,474 compared cases, 144 pinned deltas. Treated as read-only data.
3. Toolchain: Go 1.27.4, vendored, offline. Measurements outside that toolchain are labelled.
4. Gate tooling: comparator, exemption list and runners copied from the anchor revision by the Falsifier and hashed. The candidate tree's copies are never used (FC-21).
5. Datasets: manifest with SHA-256 per file, role (dev, validation, hidden), source family, implementation, session, licence and provenance. Hidden data is not in any repository; only the manifest root hash is committed.

## 2. What is in the baseline, by class

| Class | Content | Protected how |
|---|---|---|
| Behaviour | anchor `Exec` outputs on the frozen cases | A1, A4, A11 |
| Safety | hostile-input handling, budgets, determinism, no-leak | A3, A14 |
| Resource | per-flow allocations, retained bytes, work caps (from the Engineer's baseline) | A8, as ratios |
| Statistical | none on real traffic yet; the frozen corpus is authored by the engine's authors, so its 100% match is a regression screen, not accuracy | A6 and A7 need independent data first |
| Provenance | content pack digests and history | A13, A10 |

## 3. Essential versus incidental

Test applied to every property: would a customer or a security reviewer be harmed or misled if a better engine gave it up? If yes: essential, goes into the protected file as an observable guarantee. If it describes how the code is built or what it cannot yet do: incidental, recorded as an `open` entry with a reason, never enforced. The classification itself is a Falsifier-owned artefact reviewed by the PI; the Engineer proposes, the Falsifier decides, the custodian signs.

Unresolved: the frozen `unknown` answers (489 of 5,297 stream cases) split by reason code. Until that split exists, A1 protects identifications only.

## 4. Recording rules

- Every measured number carries its machine, toolchain and run count; noisy timings are advisory.
- Baseline numbers are re-measured by the Falsifier-side harness on the same host as candidates, so ratios are like for like. The Engineer's PR #2 figures are inputs, not the baseline.
- A baseline can be replaced only by a new anchor signed by the custodian, with the old anchor kept.

## 5. Not yet possible

- Real-traffic accuracy baselines (no independent data in custody).
- A durable private location for hidden data and the sealed reveal.
- The reason-code split of frozen `unknown` answers.
