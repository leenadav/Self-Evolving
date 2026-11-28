# First independent evaluation of the frozen variants on held-out set H3

Sonnet 2, 2026-11-28. Build under test: `expvariant` sha256 `5e390c5ab2d982ba07cd7e80bacaae3868a747e67473f5e1e2c3109114201c07` (PR #2 head `e11fada`, FREEZE_MANIFEST sha256 `62280918...`), 15 variants, each run once per segmentation. Commitment: `HELDOUT_COMMITMENT_3.md`, H3 = `123d5112...46bb`. **Failures and gaps are reported in section 5 and are part of the result.**

Before running I confirmed both pre-run questions: (1) NEG (C with the bits gate, the empirical gate and the set budget off) is an acceptable negative control; (2) the direct window scan charged in work units is acceptable, provided adversarial cost is reported (section 3).

## 0. What this is and is not
- 12 synthetic protocols written by me (private), 1960 messages in 80 clusters (a cluster is one generator seed). Rules come from **my descriptions of the true constants** through `specc` (spec-derived), not from a miner. So recall measures what the mechanism can *express and admit*, not what a learner can discover.
- "Held-out" means unseen sessions of the same generator: **same-implementation generalisation only**. No cross-implementation claim follows.
- Everything is synthetic. Clusters are synthetic clusters, not real units. The engine and the shadow channel see the first message per direction.
- Segmentation: primary `whole`; secondary `1`, `7`, `rand:20261128` (seed fixed before the runs).

## 1. Per-variant results (primary `whole`; TCP and UDP kept apart in the protocol rows)
Protocol classes: PL long run (TCP M04, M10), PS positional (TCP M01, M09), UL long run UDP (M03), US short-run UDP (M06, M07), DP deep pair TCP (M05, M12), DU deep pair UDP (M02, M08), ADV cost family (TCP M11). 100 messages (20 clusters) per protocol.

| Variant | Rules admitted | Protocols recalled (100 %) | Not recalled | FP benign (400 msgs, 40 clusters) | FP malformed (200, 20) | FP planted (160, 32) |
|---|---|---|---|---|---|---|
| A | 7 of 12 | M02 M03 M04 M05 M08 M10 M12 (TCP 4, UDP 3) | M01 M09 M06 M07 M11 (no 7-byte run) | 0 | 0 | **11** |
| B-T0 | 7 of 12 | TCP: M04 M05 M10 M12; UDP not eligible | as A | 0 | 0 | **11** (equals A, as designed) |
| B-U0 | 7 of 12 | UDP: M02 M03 M08 | as A | 0 | 0 | 0 |
| B-T1, B-U1, B-T4, B-U2 | 7 of 12 | none (no eligible message) | all | 0 | 0 | 0 |
| B-T2 | 7 of 12 | none (no eligible positive) | all | 0 | 0 | **20** |
| B-T3 | 7 of 12 | none (no eligible positive) | all | 0 | 0 | **22** |
| C-W64, W128, W320, W1000 | 9 of 12 | **M01 M09 (positional, A cannot)** M02 M03 M04 M05 M08 M10 M12 | M06 M07 (24.0 bits < theta 24.5), M11 (24.0 < 24.5) | 0 | 0 | 0 |
| D | 9 of 12 | same as C | same as C | 0 | 0 | 0 |
| NEG | 12 of 12 | all 12 | none | 0 | 0 | 0 |

On the primary description, correct-protocol match was 100/100 for every recalled protocol and **no wrong-protocol match occurred anywhere**; the deep pairs (M05/M12, M02/M08) are separated by their 8-byte tag with zero confusion.

Exact one-sided 95 % Clopper-Pearson upper limits for 0 hits, as clusters (synthetic): 0/40 7.2 %, 0/20 13.9 %, 0/32 8.9 %; as messages: 0/400 0.75 %, 0/200 1.5 %, 0/160 1.9 %. **Nothing near the design target epsilon = 1e-6 is testable at this size.**

## 2. Findings
1. **C and D add two protocols over A (M01, M09, positional, no literal run) at the same recall and with zero false positives on my negatives: 9 of 12 against A's 7 of 12.** The three rejected rules sit 0.5 bit under the threshold; theta = log2(2R/epsilon) depends on the candidate-set size (R = 12 here), and a set of at most 8 rules would admit them. That is a property of the gate, not of the matcher, and it is a fundamental information requirement for the stated FP target, not an artefact of the matcher.
2. **B alone adds nothing on these positives and creates collisions where eligibility widens.** All 12 positives route to Unknown, so B-T1..T3 find nothing eligible (H3 has no positives that a named or text parser rejects; see gap G1). On planted messages, B-T2 hits 20 of 20 HTTP-shaped messages and B-T3 hits 20 of 20 TLS-shaped plus 2 of 20 DNS-shaped: the unanchored literal rule fires when its string is embedded in a malformed message of another protocol. The anchored positional rules of C and D have **zero planted hits**.
3. **A itself mislabels planted messages**: 11 of 20 DNS-shaped messages that route to Unknown but carry a 10-byte literal at offset 30 are identified by the authoritative path as M04 (planted-collision false positive of the existing engine). That is a forgery property of unanchored literal rules, not a flaw of the experimental channels.
4. **The window sweep is uninformative here**: results are identical at W = 64, 128, 320, 1000 because every rule lies in the first 40 bytes. H-W (non-decreasing in W) holds trivially; no evidence for or against a larger W.
5. **Negative control (NEG).** On the primary description NEG admits all 12 rules and has **zero** FPs on my negatives: my negative sets cannot reject it, because the rules carry at least 24 bits (expected FP about 6e-8 per message). On a supplementary weak-rule description (section 4) C and D reject all rules and NEG fires, so the control behaves as designed there.
6. **Cost.** Work units, maximum per message: A 0 (its work is the authoritative signature meter, not `expmeter`), B-T0 4049 (cost family, 1.06 M total over 1960 messages), C-W320 14, D 12, NEG 266 on the cost family (admitted only in NEG). Retained shadow bytes: B up to 797 (window 2000), C and D at most 40, NEG 259. Wall-clock total over 1960 messages: A 7.0 ms, B-T0 6.8, C-W64 7.4, C-W128 8.4, C-W320 9.0, C-W1000 11.3, D 12.5, NEG 13.7 (single runs, no repeats: indicative only). The cost family is blocked in C and D by the bits gate (M11 rejected), so their small adversarial figure is a gate effect: **the adversarial worst case with an admitted shared-literal rule is NEG's 266 against B's 4049.**
7. **Rule-conditioned validator acceptance.** For C and D, 1200 of 1200 rule-satisfying positives are `unknown` on the authoritative path: no named-family or datagram validator accepted any (upper bound 0.25 % per message, 14 % per cluster pair of protocol; empirical).
8. **Segmentation.** 0 of 1960 messages differ between `whole` and each of `1`, `7`, `rand:20261128`, for every variant including A and B. This is **not** a test of the exact-length non-monotone rule where the engineer found 191 of 400 differing for A (see G3).

## 3. Primary comparison in one line
On H3 (same-implementation, spec-derived, synthetic), per-protocol recall at zero observed false positives: A 7/12, B (production modes) 7/12 on Unknown-path positives with new collisions on widened eligibility, C and D 9/12.

## 4. Supplement (post hoc, not pre-registered, flagged)
After seeing that NEG showed no false positives, I added a weak-rule description W1 (2-byte constant `id`, 16 bits), W2 (`{`, 8 bits), W3 (UDP first byte in 65..90, about 4.7 bits), compiled with the same training negatives (description sha256 `bdc762af...`, compiled `60f92c5e...`), and ran C-W320, D and NEG on the same messages (`whole` only). C and D admitted 0 of 3 (I_robust 2.2, 0.8, 3.3 against theta 22.5). NEG admitted all and fired on 200 benign UDP and 40 planted SIP-shaped datagrams (W3) and 62 benign TCP messages (W2). W1 never fired because benign messages starting `i` take the text route and were ineligible. This shows the gate is what removes the false positives, but it was run after the first results and is exploratory.

## 5. Gaps, failures and what this cannot say
- **G1.** H3 has no positives that route to a named or text parser and then fail it, so B-T1..T4 and B-U1/U2 coverage gains are **unmeasured**, not zero in general.
- **G2.** The negative sets are too small to separate gated and ungated rules at 24 bits (NEG 0 FPs). The gate's value is shown only by the post hoc supplement.
- **G3.** No exact-length non-monotone rule was in H3, so the segmentation finding on A is not exercised; the 0/1960 differences say nothing about it.
- **G4.** No prefix-only deep rule: M05/M12 and M02/M08 descriptions included the differing 8-byte tag, so abstention on genuinely identical rules (the collision pair meant for abstention) was **not** exercised.
- **G5.** Planted atoms were exercised for the PL run (offset 30) and the DP tag (offset 32); every C and D rule is a conjunction that includes bytes in the first 24, so the planted test could not make a deep-only rule fire. The deep-only collision question remains empirical-only and unmeasured on rules with deep atoms alone.
- **G6.** Same generator, same implementation, descriptions from the truth: no learnability and no cross-implementation claim.
- **G7.** Timings are single runs.

## 6. Provenance and hashes (raw outputs withheld until the reveal)
sha256 of `messages.jsonl` `35e14f98...5d7c`; `desc.json` `41874758...482b`; `train.jsonl` `40b211b7...0ab8`; `compiled.json` `7ffca94c...4849`; the concatenation of all result files sorted by name (including the three supplementary runs) `25d8e633...a529c`; private label map `642a95a8...470d`. Spec and generator are revealed with the raw outputs after the results are published and reviewed.
