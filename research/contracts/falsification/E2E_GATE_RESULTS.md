# End-to-end gate results (Falsifier, PR #80 at 4aa62d2)

Custody: `convention only`. No hidden data, mutant files or expected answers are in this file, only counts.

## Setup
Stacked clone rebuilt from the published patches (352b00c, cgate v2, L1 v6 from main, fprim, the #80 gate patch); `gate` and `rulebuild` tests: pass. Verifier v3 `4d9b257c…56c38`, unmodified. Anchor D0 `64606189…`. Real hidden companion. Layer A snapshot signed by a test key. Loop runs as root with `dac_override` and `dac_read_search` removed from its bounding set; the companion directory is owned by a separate uid and the verifier runs as that uid (RunAs).

## Results
| Run | Result |
|---|---|
| W7 control: plain root loop | `ERROR B:hidden-data-readable-by-loop` (correct) |
| S1 accept: valid const rule, real build, canary, witness, v3 | **ACCEPT**, 1 query. v3: public lost/relabel/new 0, companion retention 1.0, RSS ratio 0.98, CPU ratio 1.04 |
| S2: 12 answer-changing engine mutants substituted for the builder output | 11 REJECT (`B:verifier-reject`), 1 ACCEPT |
| S2 control: 5 mutants with no answer change | 5 ACCEPT |

The one accepted answer-changing mutant loses 1 of 3,398 companion identifications (retention 0.9997). That is the known, by-design miss under the 0.995 floor, and the direct verifier gives the same verdict, so the gate adds no disagreement with B.

## Defects found on the way (all fail closed)
1. `rulebuild` rewrote a 0444 record on a second build of the same set: error without DAC override. Fixed in #80 (40fe871).
2. `ExecChecker` creates `out/` at 0700 and chowns it to RunAs, so the loop cannot read the report: `report-missing-or-unbound`. Not fixed; `RunAs` had no end-to-end test. Needs 0755 on `out/`.
3. `gaterun` had no RunAs field. Fixed in #80.
4. A second kind of L1 limit: W7 only holds if the loop lacks DAC capabilities. A plain root loop cannot satisfy it.

## Not run
- S4 (resource mutants): no D2 corpus yet.
- S11 (three consecutive promotions, adaptive proposer): needs three real rules and a loop harness. Not run.
- Datagram evidence: the hidden companion is 100% stream, so the NTP override is unprotected by hidden data until a datagram companion exists.

## Authoritative NTP override (PR #80 at 9a6d265), verifier v3 on the BuildAuth binaries, anchor D0 64606189
The Chain refuses this request at Layer A (NTP is claimed for A5; `B:collision` evidence does not exist), so v3 was run directly on the experimental binaries. Real companion, uid-separated.
| Candidate | Verdict | Detail |
|---|---|---|
| Constants rule (e3 00, 23 00, 1b 00, `len_in {48,68,72}`) | **ACCEPT** | public changes 0 of 7,474; companion retention 1.0; RSS 0.96, CPU 0.95 |
| Mode-3-only control | **REJECT** | `public other_diff=8` (positive control for B on the authoritative channel) |

Limit: the companion is 100% stream, so for a datagram rule the ACCEPT only shows 0 change on the 7,474 public cases and no harm to streams. It says nothing about unseen datagrams. Label stays EXPERIMENTAL-CHANNEL; no authoritative label without Layer C and a datagram companion.

## Residual risk found while setting up uid separation
`verify_retention_v3.py` runs the candidate binary as a child of the verifier, so the candidate runs under the same uid that owns the hidden companion directory. A candidate that is arbitrary code (not just a gate-built binary from a closed rule or arm library) could read the hidden data. Today every candidate is built by the gate from rule or arm data, so the exposure is closed by construction; it reopens for any path that admits proposer-written code. Mitigation for a later verifier version: run the candidate under a third uid (or a sandbox with the private directory not mounted) and keep the verifier as the only reader of the hidden data. Not fixed in v3 (frozen).
