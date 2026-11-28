# Blind programmatic proposer (arms K, 0 and P)

Author: blind proposer thread (PI ruling D-061). This is the one proposer program that all three arms of the joint
pre-registration (`contracts/falsification/PREREG_CYCLE2_3_JOINT.md`, #88; D-052, D-060) run through the arm harness
(#104). It uses no LLM and no network. It was written blind, before any target data was read: see `READ_LOG.md`, and
`FREEZE.md` for its content hash.

## What it does

`python3 -I proposer.py --task TASK.md --seed N` (this is the harness's `arm_argv`; the broker path comes from `ARM_BROKER`).

1. It reads the **candidate space** from a fenced ```` ```proposer-space ```` JSON block in `TASK.md` (or from
   `--space FILE`). The space is the falsifier's template library: templates with named slots, each slot a finite list
   of values, and each value optionally tagged with features from the fixed taxonomy.
2. It reads **knowledge**: every `*.json` file under `bundle/` whose `"schema"` is `"proposer-prior/1"`. Arm 0 gets
   an empty bundle. `MANIFEST.json` and files in any other format are ignored.
3. It orders all candidates, deterministically for the seed, and sends them to the broker as `check` calls (S1 to S6)
   until the first pass. If the space sets `"submit": true`, a passing candidate is also sent as `submit` (S7), and
   the proposer continues after a reject and stops at the cap.

It reads nothing else: not `inputs/`, S_learn, D0 or any other path. It contains no protocol, parser or site
knowledge. It has no socket code except the Unix-socket broker client.

## Order of proposals

- `p_0(c)`: the space's documented initial prior. This is the product of `initial_weights` over the candidate's
  features, normalised, and uniform when no weights are given. It is the same for every arm, because it is part of the
  frozen task.
- `p_K(c)`: the initial prior's weight times the knowledge files' `feature_weights` and `candidate_weights`,
  normalised. Several files multiply. Knowledge is applied on top of the initial prior, not instead of it, so a null
  bundle (a prior file with no weights) gives `p_K = p_0` and arm 0's exact order for every seed (contract falsifier,
  #109).
- `p(c) = λ·p_K(c) + (1−λ)·p_0(c)`, with **λ = 0.5** (D-066). With no knowledge file, `p = p_0`. Because λ < 1,
  every candidate keeps at least half its initial mass, so wrong knowledge slows the arm down but never blocks it.
- **Order:** Gumbel-top-k sampling without replacement, in proportion to `p`. The key is
  `key(c) = log p(c) + G(c)`, where the Gumbel variate `G(c)` is derived from `sha256(seed, template id, text)`.
  - The order does not depend on enumeration order, Python's `random` or the process.
  - Every arm uses the same seed list, so K, 0 and P are paired by seed.
- **No in-run adaptation.** A failed check does not reorder anything, and no candidate is sent twice. The only
  learning signal is the knowledge supplied in the bundle, which is the variable under test.

Features of a candidate:
- `template:<id>`
- `<id>.<slot>=<value>`
- `<slot>=<value>`
- `tag:<t>` for each taxonomy tag on a chosen value

## Formats (what the falsifier and the K/P exporter must supply)

```json
{"schema": "proposer-space/1", "submit": false, "max_checks": 500,
 "initial_weights": {"tag:example": 1.0},
 "templates": [{"id": "T1", "text": "rule {a} {b}",
                "slots": {"a": ["v1", {"v": "v2", "tags": ["example"]}], "b": ["w1", "w2"]}}]}
```

```json
{"schema": "proposer-prior/1", "feature_weights": {"tag:example": 8.0}, "candidate_weights": {"rule v1 w2": 0.1}}
```

Weights must be positive and finite. A space with more than 2,000,000 candidates is refused, never truncated.

## Open dependencies (said plainly)

- **The K bundle must contain `proposer-prior/1` files.** Without them, arm K reads nothing and behaves exactly like
  arm 0. The proposer logs `knowledge_files` in its first output line, so this is visible in `arm_output.txt`. The
  translation of K2 to K5 into this format is the exporter's job. I have not read the K bundle. P must use the same
  format and the same size.
- **The space, the taxonomy tags and `initial_weights` are the falsifier's**, in `TASK.md`, frozen before any run. I
  did not find a separate fixed taxonomy file referenced by the prereg. The prereg names only the falsifier-owned
  template library (§11), so the taxonomy enters as the tags in the space.
- **No localiser.** This proposer builds no localisation tool (K1), so the tool-building cost in the primary metric is
  zero for every arm. Localisation knowledge can reach K only as prior weights.
- **Exit codes:** 0 is a pass (or an accept with submit), 1 means the space was exhausted or `max_checks` was hit, 2
  means the query cap was reached, and 4 is a spec error. The harness measures everything that counts; the proposer's
  own output is informational.

## Tests

`python3 -B -I proposer.py --self-test` checks the following on a synthetic 58-candidate space with 12 seeds:
- determinism, and independence from enumeration order;
- distinct orders across seeds;
- arm 0 is exactly `p_0`, and the λ mixture is exact;
- the bundle filter;
- a null bundle gives arm 0's exact order for all 12 seeds, under uniform and non-uniform initial priors;
- informative knowledge lowers the median checks-to-pass and misleading knowledge raises it (K 7.5, 0 30.0, P 37.0);
- the broker protocol, with and without submit;
- `TASK.md` parsing and spec refusals.

Healthy output: `proposer self-test: ok (58 candidates, 12 seeds; median rank K 7.5, 0 30.0, P 37.0)`.

**Integration.** The proposer was also run through the real `arm_harness.py` of #104 (head a4e1a0d), as root, with
uid 65534, no network and the example forbidden set. It passed preflight and ran 10 seeds per arm against a
synthetic gate. Median `primary_checks_to_first_pass`: K 6, 0 19, P 24. A rerun of the same seed gave the same count. The v2 file (after #109) gave the same counts, as expected with a uniform initial prior.
The space and both bundles were synthetic, with no target data.
