# Astra's four proposals (#392, comment 7357062198) measured on dev data

2 Dec 2026. dev_knockouts_3 only (both gaps are burned dev gaps). The frozen EDv0 code is imported read-only. No gate,
no holdout and no sealed data. Baseline is dev-check-first (Option B, PR #396) from the verdict table of PR #395.
Units: **checks** (CF unit table: build+dev replay = 1, recheck = 1, submission = 1) and **physical replays** (one input
through one binary; the dev corpus is 648 staged inputs). Builds and static work are listed separately.

## P1: threshold-constant search

One probe build instruments every eligible guard in the localized family range: a line `if LHS OP INT {` whose
true branch returns `parsing.Malformed`. Compound or side-effecting left-hand sides are abstained on. One corpus
replay records LHS per hit. Positives are the inputs whose expected family is the gap's family; each needs the guard
false on every hit. The library is every integer literal in go/internal, 679 values, before any frequency truncation.

| | dk3 gap A (its localized family range) | dk3 gap B (its localized family range) |
|---|---|---|
| eligible sites / abstained | 4 | 2 |
| sites whose current constant contradicts a positive | 1: the knockout's equality guard | 1: the knockout's upper-bound guard |
| positives reaching it, x range | 16, all with the same x | 18, x in [18, 249] |
| labelled negatives reaching it | 0 | 0 |
| library before -> after | 679 -> **1 (a singleton)** | 679 -> 472 (k >= 249) |
| known answer retained | yes (the singleton is the true constant) | yes; it ranks 6th by library frequency among the survivors |
| cost | 1 build, 648 replays, 41 s | 1 build, 648 replays, 47 s |

**Soundness check.** The constraint is sound for "every labelled positive fixed". It is NOT sound for the frozen dev
rule, which accepts partial fixes. First counterexample: at gap B, k = 248 is excluded, yet in a replay check it
fixes 9 of the 10 broken inputs with 0 harm, so it passes the frozen replay rule. Every value I tested at or above
249 (eight values, the true constant among them) fixes all 10 with 0 harm. At gap A, the singleton fixes all 16 with
0 harm, and the knocked-out value fixes nothing.

## P2: certified skips

Edits at a probed site to a value outside the survivors are certified to fail. In SYSTEM's list, before the gap A
inverse at position 51: D = 4 (positions 3, 13, 24 and 35 hold values 0, 1, 2 and 64). In gap B's first 64: D = 6.
All 10 were dev INVALID in the verdict table, so there is no counterexample in that list. A = 1 check (the probe).

| gap A, to the first submittable candidate (the inverse) | checks | physical replays | builds |
|---|---|---|---|
| dev-first, no rechecks (52 = observation + 50 dev + submission) | 52 | ~32,400 | 50 |
| dev-first + P2 stable skip | 52 - 4 + 1 = **49** | ~31,100 (incl. the 648-replay probe) | 47 |
| dev-first + P1 singleton proposed first | **4** (observation, probe, dev, submission) | ~1,300 | 2 |

Option B as merged keeps the driver and core rechecks after a dev pass. That raises the dev-first row to 100 checks
(48 witnesses). With P1, no witnesses exist yet when the inverse is tried, so the P1 row stays at 4. The gate outcome
is not measured anywhere here: the gate holdout was never read.

Gap B: P1 makes the inverse reachable at all (SYSTEM's list never contains the true constant). The first survivor
tried passes dev; whether the gate accepts it is unknown. If the gate rejects the five survivors ranked ahead of the
true constant, it comes 6th: at most 2 + 6 x (dev + submission) = 14 checks.

## P3: findability and repairability

Key = (payload bytes, transport). The dev traffic has 746 rows and 622 distinct keys. Exactly 1 key carries
contradictory trusted labels: a 33-byte server greeting, labelled with gap B's family 10 times
(family cases) and !malformed 3 times (recorded sessions). **Finder verdict for that key: excluded.** No deterministic
classifier on this key satisfies both labels. It is also the length SYSTEM acquired for gap B (first_payload_length =
[33]), while the probe shows the knockout breaks longer client lines (x up to 249). So gap B's acquisition was
aimed at the excluded key, not at the broken inputs. This is consistent with the finding that M1 compares against the
flow summary label. **Repair verdicts:** I did not attempt a dependency-exclusion proof. Both gaps are repairable on
dev (shown above), so any exclusion claimed for them would be false. Baseline checks avoided: 0 on dk3.

## P4: next discriminating replay

For gap B's surviving pair (the first-ranked survivor vs the true constant): the probe already lists the dev fixtures
that tell them apart. There are 3 inputs reaching the guard with x = 277, 284 and 291, on which the two disagree. All 3 are
**unlabelled**, so there is no accessible trusted reference. They distinguish behaviours, not truth. No dev fixture
has x between 291 and the true constant, so every k >= 292 agrees with it on all permitted dev queries, and no adaptive repetition can
separate them on this corpus. Extra cost of finding the fixtures: 0 (they come from the P1 probe). Cost of running
both candidates on them: 2 builds and 6 replays. Reference acquisition: no channel on dev data. Dev-first comparator:
it never reaches the true constant at all.

## Assumptions: hold or fail on dk3

- P1, "a labelled fixture's required classification is equivalent to the guard": holds for these two Malformed
  guards with positives. It fails for negatives, where another path can make an input malformed. That is why only
  positives were used, and why negatives_malformed = 0 bounds nothing from above.
- P1, "a singleton without guessing a magnitude": holds at gap A (an equality guard with positives). It fails at
  gap B: a one-sided bound with no labelled negative leaves 472 values.
- P2, "certified to fail a mandatory dev condition": holds only if "mandatory" means every labelled positive. Under
  the frozen partial-fix rule, k = 248 is a counterexample.
- P3: the contradictory-key exclusion holds exactly as stated. A dependency-exclusion repair verdict was not
  attempted.
- P4: no truth source exists for the discriminating fixtures, as Astra's own caveat predicts.

Files: p1_threshold.py, p1_scan.py, p1_try.py. Outputs are in /mnt/project-files/astra_apply/ (p1s_A.json, p1s_B.json,
p1_A.json, p1_B.json). They contain no input bytes.

## CF ruling on the P1 probe (2 Dec 2026, 21:36Z, relayed by the PI)

The probe is legal as a declared, charged learner action. It is NOT "introspection" in the sense of
`adapter/protocol/introspect.py`, so it would be a new mechanism with its own rules. Adopting it requires all of:

1. A scratch-only build, deleted or hashed.
2. Learner-visible dev traffic and the same labels the arms get.
3. Charging under the unit table, plus CPU and elapsed time, with the output hashed.
4. A declared SYSTEM-only (D) asymmetry, or the step shared with the arms and the arms re-frozen. The choice is
   made before D0, never from results.
5. One mechanical, family-neutral rule, reviewed by the CF.
6. Claims kept as a construction-set finding, never as "discovers the fix".

The Option-B approval does not cover it. Any adoption is a separate post-hoc change that goes to Lee. This study
builds nothing into edv0. dk3 is a burned construction set, so nothing here enters a frozen head without a new
freeze and the CF's OK.
