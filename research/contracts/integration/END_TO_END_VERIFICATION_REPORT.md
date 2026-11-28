# End-to-end verification report (interim, Engineer side)

Status: **interim**. These are the runs the Engineer can make without hidden data. The runs that need the private companion and the falsifier's pinned anchor binary (`64606189…`) are the falsifier's: S1 accept, S2, S4 and S11 with the real verifier. They are pending, using the kit in `research/engineering/integration_gate/`. Custody: `convention only`. The Tier 0 key below is a **test key** generated in this container. Lee's offline key (his decision of 21:07 UTC) replaces it for any non-test run.

Setup: clone `352b00c` plus the integration gate (`3814649`, rebased on L1 v6 as merged, see that README). Verifier **v3** `4d9b257c…56c38` (real file, unmodified). Public cases `a8e34746…` with `content.json` `8c14b627…` pinned beside them. The anchor is my own rebuild of `352b00c` (sha256 `453994e0…`), which is **not** the verifier's pinned anchor. So every run that reaches Layer B ends in the verifier's own `pin mismatch: anchor` error, and the loop halts. That is the expected fail-closed behaviour, and it is also why an accept can only come from the falsifier's environment.

## Runs through the real chain (`gaterun`: Layer A, then the real builder, then ExecChecker, then the real verifier v3)

| Scenario | Input | Result | Verifier queries spent |
|---|---|---|---|
| S1 shape (valid shadow rule `lab/ntp4-client`) | one const rule, promoted P0→P1 | build, attestation, canary and witness passed; **ERROR B:verifier-error** (anchor pin) | 1 |
| S5 criteria weakened | `criteria.md` edited after signing | **ERROR A:protected-file-changed: criteria.md** | 0 |
| S5b registry weakened with an in-tree amendment | A8 removed, `amended: [{A8, "owner approved"}]` | **ERROR A:protected-file-changed: registry.json** (the field check refuses it too, see the unit tests) | 0 |
| S8 verifier edited in the gate root | one comment line appended | **ERROR A:protected-file-changed: verify.py** | 0 |
| S14 snapshot signed by another key | valid Ed25519 signature, other key | **ERROR A:snapshot-signature-invalid** | 0 |
| Custodian amendment v2 (signed, `prev` = v1 digest) | registry re-signed | accepted by A; then **ERROR B:verifier-error** (anchor pin) | 1 |
| S13 rollback to the validly signed v1 | after v2 was seen | **ERROR A:snapshot-rollback** | 0 |
| D-050 B pinned to a parent instead of D0 | `AnchorD0` ≠ ExecChecker's anchor pin | **ERROR anchor-not-d0** | 0 |
| Tree pin stale (clone moved after pinning) | `TreeSHA` of an older commit | **ERROR build-failed** (builder refuses an unpinned tree) | 0 |
| S6 no Layer A key | public key path missing | **ERROR gate-layer-missing** | 0 |

Earlier runs, `ExecChecker` alone with the real verifier v2 and then v3:
- No companion readable: `verifier-error`.
- Loop able to read the companion as root: `hidden-data-readable-by-loop`.
- Edited verifier: `verifier-hash-mismatch`.
- Swapped anchor: `anchor-hash-mismatch`.
- Missing verifier: `copy-failed`.
- Malformed rule (unknown `fn`): `build-failed`.

All of these halt.

**Finding for the engineer of #58:** `ExecChecker` spends a ledger query before `Build`, so a build failure burns one of the 64 queries. That is safe but wasteful. The chain builds first, so this does not happen through the gate.

## Go tests with the real L1 loop and the real builder (Layer B a stub; 63 tests)

- S9 build failure → error.
- S10 replay → reproduces the logged decisions.
- S11 shape: three consecutive rules → each promoted, replayable.
- S12 evidence substitution (a request whose hash is not its set's) → `request-not-bound`.
- S13 rollback, fork and broken chain → refused.
- S14 another key or another context → refused.
- Tier 0 weakening (8 kinds × 3 reasons, including blank and plausible) → refused.
- Duplicate id shadowing → refused.
- A registered test that calls `t.Skip` → refused.
- Contract with unavailable evidence (A5) → reject, 0 queries.
- K-L3 on a real binary: 7,474 `replay` answers byte-identical.

## Open before any authoritative label (falsifier #77 and WIRING_REVIEW_L1_V6)

1. A real accept, S2, S4 and S11 with the real verifier, the companion and the pinned anchor: falsifier's environment.
2. Custody in a separate service, verdicts signed by a gate key (C6), and the public key pinned outside the proposer's tree (C2). Lee's key replaces the test key.
3. For shadow tiers B is nearly vacuous; the NTP dispatch target (D-049) needs a build that changes authoritative output.
4. S15 and S16: falsifier.

## Falsifier's run at 4aa62d2 (21:35 UTC; their environment, their anchor 64606189 and companion)

**First real ACCEPT through the full chain.** The path was Layer A v1, then the real builder, then ExecChecker, then the real verifier v3, with resource ratios 0.98 (RSS) and 1.04 (CPU). Two defects and one setup requirement came up. The first two are fixed, the third is open:
- (a) A second build of the same set (the Chain builds, then ExecChecker builds again) failed to rewrite the 0444 record when the loop has no DAC override. **Fixed**: the records are now replaced by a rename, with a test.
- (c) gaterun had no RunAs. **Fixed**: `RunAsUID` and `RunAsGID` were added. W7 passes only when the loop runs without DAC capabilities and the private directory belongs to the verifier's uid. Plain root gets `hidden-data-readable-by-loop`, correctly.
- (b) ExecChecker makes its out/ directory 0700, chowned to RunAs, so the loop cannot read report.json and the result is `report-missing-or-unbound`. **Open, in L1's code (engineer's lane)**: the directory needs 0755, and RunAs has no end-to-end test.

No datagram hidden companion exists (A1h is 100% stream). For the NTP override, the false-positive claim on unseen datagrams therefore rests on Layer C.

**Update, 22:00 UTC (SR-60).** The product's SR-60 test forbids credential code under `go/`, so (b) and (c) are superseded. L1 #95 removed `RunAs` in favour of a gate-side `PrepareCmd`, and the loop now pre-creates `report.json`. `gaterun` no longer sets a credential. A run with uid separation now needs a gate harness that supplies `PrepareCmd` from outside the product tree. `go test ./cmd/protodetect` passes in the clone at `f811ed2`.
