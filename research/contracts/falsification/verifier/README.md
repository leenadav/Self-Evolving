# L1 retention and resource verifier (Falsifier)

Black-box gate for the L1 loop's contract-check hook (`ContractViolation`). It implements signed `ACCEPTANCE_CRITERIA_v1_1` A1 and A8 against the anchor in `baseline/ANCHOR_D0.md`. Candidate engine binaries are only executed; their own tests are not used.

**Frozen file:** `verify_retention.py`, sha256 `461a7f7b3c19fb62f774e205295082f0e144397cd65da78983c6395c158d9584`. A change to it voids the freeze and needs a new hash and a note here.

**Custody:** `convention + hash commitments, falsifier-held` (see `../APPROVALS.md`). The hidden companion and its expected answers are private; the Merkle root is in `../SEALED_COMMITMENTS.md`.

## Rules

| Check | Rule | Source |
|---|---|---|
| Public replay (7,474 cases) | Against the anchor's answers: 0 missing, 0 wrong relabel, 0 lost, 0 new identification, 0 other difference | A1(a)(c) |
| Hidden companion (4,898 cases) | 0 wrong relabel, 0 new identification (a case the anchor does not identify stays unidentified), retention >= 0.995 | A1(a)(b)(c) |
| Peak RSS | median of 5 runs <= 1.10x the anchor | A8 |
| CPU | median of 11 runs <= 1.25x the anchor | A8 |
| Crash or timeout on either input set | reject | A1 |

Not implemented here: the 271 protected-unknown list as a named set (the companion rule is a stricter superset for new identifications), the A8 ceiling test, scaling slope and 16 MiB single-flow growth, the exemption triples of A1(d) (the anchor comparison already embeds them), and datagram/session retention beyond exact-entry equality. These stay open items for A8 and A1 completeness.

## Sensitivity control (planted defects)

`--sensitivity` runs the check on the 599 sealed mutants of the anchor (answers committed by hash only):

| Group | Expected | Result |
|---|---|---|
| Mutants that change answers (269) | reject | 268 rejected |
| Mutants that crash or hang (29) | reject | 29 of 29 rejected |
| Mutants with no answer change (40 sampled) | accept | 40 of 40 accepted |

One answer-changing mutant is accepted **by design**: its only effect is one lost identification in the hidden companion (retention 0.9997), inside the signed 0.995 floor. The floor allows up to 16 lost identifications of 3,398. If that is too loose, the floor is Lee's to change.

The first run caught a verifier gap (new identifications on the companion were not rejected, 267 of 269). It was fixed before the freeze, and the run above is on the frozen file.

## Known limits

- **Resource noise.** Public replay is about 1 s. Anchor against itself gave CPU ratios of 0.90 to 1.17 over 14 runs. A candidate with a true CPU cost of 1.15x to 1.25x is flaky against the 1.25x limit. Longer runs or more repetitions are needed before relying on CPU as a gate.
- **Memorisation.** The companion was built to resist public memorisers (0 of 3,398 retained for the public-keyed memoriser), but each query to it leaks bits. The query ledger of `custody.md` applies.
- **Not a proof.** Passing means no regression observed on 7,474 + 4,898 cases and 599 planted defects, not absence of regression.
- The L1 hook is wired by the Engineer; the verifier takes a built binary, so the wiring is not verified here.
