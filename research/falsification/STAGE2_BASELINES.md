# Stage 2 baselines: human-written rule (B-HUM) and memorization (B-MEM)

Status: **draft for pre-registration**. Nothing here has been run. It adds to the MVE baselines B0, B1, B2, B5, M (and optional B6) and implements review item T9. Protocol-neutral: no held-out specifics appear.

## 0. Common rules

- Same harness, same DSL output (the engine's signature JSON), same splits (leave-one-source-out), same negatives (unknown-path only, counted in independent units; review T3), same metrics as the MVE.
- Every baseline gets exactly the training pool M gets, no more. No baseline sees held-out sources or negatives.
- Each result carries n_eff (distinct sources) and n_distinct (distinct messages).
- Decisions use confidence limits; an interval that spans the threshold is **inconclusive**.
- Any change to this file after the first Stage 2 run is a decision-log entry made before results are seen.

## 1. B-HUM: a person writes the rule

**Purpose.** The commercial question is whether the loop beats a person who writes a rule by hand. B1 and B2 are algorithms; a person can also notice what an algorithm cannot (for example a field that varies by session).

**Who.** A person on the project (Lee or a reviewer Lee names) who has not seen held-out data. If no person is available, run **B-AGENT** instead and label every result `agent-written, not human`: a fresh agent context given only the DSL documentation and the same training pool. B-AGENT is never reported as B-HUM.

**Protocol per target protocol.**
1. Receive the training pool (hex view, in capture order) and the DSL documentation (`SIGNATURES.md`). Nothing else: no learner output, no other baseline's rule.
2. Time limit **15 minutes** per protocol. Record wall-clock minutes.
3. Output one signature document in the DSL, or write `no proposal`.
4. The harness evaluates it exactly as it evaluates M.

**Scope.** Human time is scarce, so the set is fixed in advance: at least 5 protocols from the in-scope stratum, chosen by a seeded draw that is hashed before the draw, plus at least 2 from outside the in-scope stratum as a check that `no proposal` is used correctly.

**Design.** Paired by protocol (the same protocols for B-HUM and M). Report per-protocol differences and a paired interval; with about 5 pairs the interval will be wide, so a claim of "M beats B-HUM" needs the lower confidence limit of (M - B-HUM) above 0, otherwise the result is inconclusive.

**Secondary metrics.** Minutes spent; review minutes a second person needs to approve the rule (review T9 / F-12); whether the human noticed the session-constant trap (a long run constant within a session but not across sessions) when it is present.

**Interpretation.**
| Outcome | Reading |
|---|---|
| B-HUM >= M within the interval, at lower or equal cost | The loop has no measured advantage over a person in this DSL |
| M > B-HUM by a clear margin on recall at matched FP | Learning adds value here; check it is not the B1 effect (compare with B1) |
| B-HUM uses `no proposal` where M proposes a rule that later fails held-out | M over-proposes; report FP at the proposed rules |

## 2. B-MEM: memorization (leakage detector and floor)

**Purpose.** Two jobs. (a) Floor: how much recall comes from remembering exactly what was seen. (b) Leakage detector: if memorization already reaches near M's recall on held-out sources, the held-out set is not testing generalization.

**Variants** (all trained on the same pool, evaluated on held-out sources):
- **MEM-k** for k in {8, 16, 32, full}: the set of distinct first-k-byte prefixes seen in training; an input matches if its first k bytes are in the set. This is evaluated **outside the DSL** (a plain lookup, unbounded size) as the diagnostic.
- **MEM-DSL**: the same prefixes emitted as literal-prefix rules in the DSL, subject to the DSL's 7-byte literal floor, rule-count and instruction limits; rules that cannot be emitted are dropped and counted. This is the version that can actually be deployed.

**Leakage index.** For each protocol, LI = fraction of held-out first messages whose first 16 bytes appear in the training pool. Report LI beside every recall number.

**Pre-registered reading.**
| Observation | Reading |
|---|---|
| MEM-16 recall on held-out >= M recall minus 5 pp | Held-out data is too similar to training, or the protocol is a constant prefix. M's recall does not show generalization on that protocol. Mark it `leaky` and exclude it from any claim about learning (still report it) |
| LI >= 0.5 for a protocol | Same: `leaky` |
| MEM-DSL recall far below MEM-16 | The DSL limits (7-byte floor, size) are binding, not the learner |
| MEM-16 recall near 0 while M's is high | M generalizes beyond seen prefixes (the intended case); verify against B1 |

## 3. Joint reporting table (one row per protocol and split)

`protocol | stratum | n_eff | n_distinct | LI | B0 | B1 | B2 | B5 | M | B-HUM (or B-AGENT) | MEM-16 | MEM-DSL | recall | FP upper limit (independent unit count) | rule size | minutes`

## 4. What this does not settle

- With few protocols and few independent sources, most comparisons will be inconclusive. That is a legitimate result and must be reported as such, not rounded to "equivalent".
- B-HUM measures one person's skill. Report who and how experienced.
- Everything is limited to first-message detection in the signature DSL, as in the MVE.
