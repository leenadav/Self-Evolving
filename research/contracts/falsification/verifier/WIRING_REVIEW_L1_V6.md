# Re-verification of the L1 v6 contract wiring (Falsifier)

Reviewed: PR #58 at 1485e1a (L1 v6, W1 to W8) and c3942a7 (content.json pinned and copied). I read the Go source and **ran the real verifier through the invocation layout `ExecChecker` uses** (frozen read-only directory, `python3 -I -B`, stripped environment, copies of script, anchor, cases and candidate). I did not build or run the Go package.

## Verifier v3 (frozen)

`verify_retention_v3.py`, sha256 `4d9b257cb5494ba5f8fa51bad64cdeb4cb07a27146769935621d51e7fae56c38`. **The Engineer must repin from v2 (`2fe8f8ac...`) to this.**

| Change from v2 | Why |
|---|---|
| The anchor's public results must hash to a pinned digest, or the run is ERROR (exit 2, loop halts) | New finding below |
| The scratch directory is removed after each run | v2 left about 37 MB per run; 1,414 leaked directories filled this container's disk, and a full disk made candidates crash, which reads as a reject |

Sensitivity control on the 599 sealed mutants, run on the frozen v3 text: 268 of 269 answer-changing rejected, 29 of 29 crash or hang rejected, 40 of 40 unchanged accepted. The one accepted loses a single hidden identification, inside the signed 0.995 floor. The anchor against itself: ACCEPT. A known limit stays: when the disk is full the candidate fails to write and the verifier reports REJECT, not ERROR.

## New finding V6-1 (S1, CONFIRMED): the cases file alone drops 1,055 public cases silently

`replay` resolves the 1,055 session cases through a `content.json` next to the cases file. `ExecChecker` v6 copied only `public_cases.json` into the fresh directory. With no sibling `content.json`, those 1,055 cases come back "unsupported" for the anchor and the candidate alike, so the comparison sees them as equal. In my simulation of the layout, a mutant with **988 public answer changes was accepted**. The v2 verifier cannot see this. Fixes: v3 turns it into an error; and the Engineer's c3942a7 pins and copies `content.json` beside the cases (this matches my simulated layout; I have not run the Go test).

## The other v6 items

| Item | Status |
|---|---|
| W1 gate mandatory, W5 exit 2 halts, W8 persisted cap | Read; consistent with the intent. Not executed. |
| W2 pinned anchor and cases | Confirmed on the verifier side (it pins them too). |
| W3 frozen copy, `-I -B` | Confirmed: with `-I` a planted `hashlib.py` is ignored. |
| W7 uid separation | **Cannot work as written (READ).** The probe checks only whether the loop's user can list the companion directory (`Readdirnames`); a directory with execute but no read permission passes while files with known names stay readable. `RunAs` needs the loop to be root or hold `CAP_SETUID`; as root the probe reads everything and fails, and with `CAP_SETUID` the loop (or code in it) can switch to the verifier's uid itself. Uid separation inside one container is not a boundary. A separate service or container is. |
| `accepted` map (binary-unchanged check) | In memory only; after a restart the parent's binary is unknown and the check is skipped. |

## What must close before any authoritative promotion

The Engineer's stated limits, ranked:

1. **Real end-to-end run through `ExecChecker`** with a real build and the real verifier. **Blocking.** Today the real verifier has never gated a real promotion, and my layout probe found a coverage hole that no mock could have shown.
2. **The rule-set-to-binary build and the canary rule.** **Blocking.** Without it no promotion is real, and for shadow rules it is not shown that the binary's answers change at all, so retention may be vacuous.
3. **Key and data custody: verifier, companion and signing key in a separate service or container, not the loop's process or uid.** **Blocking for authoritative.** The HMAC key in the loop's process protects only against a log writer without the key. Until then every result is `custody: convention only`, and no promotion may be called authoritative.

Not blocking for advisory promotions, but still open: the A8 ceiling, 16 MiB growth and the signed +0.10 scaling margin (needs longer inputs); the named 271-case list; the persisted `accepted` map; relaxing 0 new identification to the I-class unknowns (v4).
