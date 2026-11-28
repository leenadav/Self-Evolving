# PHASE F REVIEW: where could transfer have headroom? (Sonnet 1, 2026-11-28)

Requested by the PI via the coordinator after the third instrument-insensitive stop. Evidence read: `research/experiments/transfer/` (Step 0), `research/experiments/transfer_harness/` on PR #7 at 52e57df (C1, E, Stage 0, T-3 Stage A and Stage B), the falsifier's F-series rulings on PR #4.
**`HEADROOM_ANALYSIS.md` (engineer) had not landed when this was written.** Everything labelled "estimate" is from numbers already in those reports; nothing here is a new measurement. I will update this file when the analysis lands, and any estimate it contradicts is withdrawn.

## 1. What the evidence says, in one paragraph
Four result-bearing steps, one pattern. **Step 0:** structure share 0.222 (CI [0.189, 0.278]) under the registered code, 0.326 under fixed 8-bit integers, so macro structure is bounded to about 11-16% of model cost. **C1/v2c:** every KB arm within 0.001 of scratch, positive control mean rho +0.001 (1 of 8). **E:** expressiveness +0.005/+0.022 against the +0.05 bar, PC1 fails (+0.025, 1 of 4). **T-3:** Stage A passes narrowly (macro AUC 0.751, bootstrap [0.675, 0.828] vs lowest-offset 0.614; permutation null 0.495; log-loss gain 0.028 nats, bootstrap [-0.004, 0.072], below the registered 0.05), then Stage B fails PC1 (0.069 vs 0.25; PC2 -0.062) and a leaked oracle for "which positions are constant" beats the lowest-offset hand rule by only about +0.03 AULC.
**None of this tests transfer.** It shows the instrument (certified recall of a first-message template at n = 2-6 on about 11 engine-fixture families) has little headroom for *any* prior, including a perfect one. That is a property of the regime, not of the learners: Stage B attributes it to certificate abstention (kerberos 90%, onc-rpc 80-100%, ldap 65-70% under the oracle), meaning the problem there is **specificity-limited, not sample-limited**. Transfer can only help where estimation error is what limits recall.
One more datum worth keeping: the only *positive-evidence* transfer finding in the track is negative: under learner v1 the byte-value content prior gave negative transfer in 8 of 8 clusters (mean rho -0.118).

## 2. My registered predictions scored (calibration)
| Prediction | Prior | Outcome |
|---|---|---|
| P-S0-01 structure share in [0.30, 0.40] | (illustration) | falsified (0.222) |
| P-E1a expressiveness >= +0.05 | 0.55 | not met (+0.005 / +0.022) |
| P-E9 E positive control passes | 0.65 | failed |
| P-T3-1 Stage A AUC >= 0.65 and log-loss gain >= 0.05 | 0.60 | not met (AUC met, log-loss 0.028) |
| P-T3-2 PC1 passes | 0.70 | failed (0.069) |
| P-T3-12 KB beats lowest offset in AUC, null 0.50 | 0.55 | met |
My priors that the instrument would respond averaged 0.63 and 0 of 3 did. I was overconfident about instrument sensitivity and underweighted the certificate. **Lesson, adopted as the rule of Phase F: a positive control (an oracle) is run first, on existing code, before any KB machinery is designed.**

## 3. Status of each hypothesis
| ID | Verdict | Reason and evidence |
|---|---|---|
| H-X-01a, 01b (A1 beats scratch, rho floors) | **Abandon in this form; replace** with headroom-gated versions (section 5) | Three instrument-insensitive stops; v2c "not run", E "stopped", T-3 Stage B "not run" |
| H-X-02 (reusable composite primitives) | **Narrow** to a learner-free primitive census | Length relation holds in about 4 of 11 families on all messages and 7 at the 90% rule (Stage 0), but that is base-class LEN, not a composite; no composite demonstrated |
| H-X-03 (composition beats retrieval) | **Shelve** | Needs E; E stopped |
| H-X-04 (search cost) | **Revise** to a compute-only claim | E's candidate space is 2804 against a budget of 400, so ordering can matter; recall headroom is not the claim (F4 below) |
| H-X-05 (unseen implementations) | **Shelve** | No implementation-level data; T-2 shelved |
| H-X-06 (FP gate) | **Keep as a gate; revise the null** | Minimal templates accept most single-byte-mutated own messages and look-alikes (smb1 15204 of 20520, smb2 16613 of 20520 false accepts at n = 4): the uniform-null certificate is not a safety property; see F2 |
| H-X-07 (negative transfer) | **Keep; partly supported** | v1 content prior harmful in 8 of 8 clusters (descriptive, dev). The 1-bit code-length bound is untested in harness |
| H-X-08 (accumulation curve) | **Abandon at this scale** | m <= 8, insensitive instrument |
| H-X-09 (field-role identification at small n) | **Narrow and promote** | Stage A is the only supportive evidence: AUC 0.751 vs 0.614 and a permutation null of 0.495, at the mechanism level; log-loss gain small |
| H-X-10 (learned vs authored) | **Replace** with a learner-free comparison | A2-agent maps 9 of 25 primitives (below 12), A2-prior never built; compare KB-AUC with an authored prior's AUC at Stage A level |
| H-X-11 (novelty) | **Unchanged**, 0.15 | The falsifier's prior-art search is theirs; nothing new here |
| H-X-12 (non-regression) | **Keep as a gate**, untested | No KB was ever deployed |
| H-X-13 (content-prior channel) | **Abandon the positive claim** | Only evidence is v1 harm |
| H-X-14 (variability prior) | **Narrow to the mechanism-level claim** | Stage A partly supports; detection recall has no headroom under the current certificate |

## 4. The headroom-first protocol (applies to every proposal below)
For a proposal with transferable quantity Q (what a KB could supply):
1. **Oracle:** give the *same* learner the true Q by deliberate leak; **headroom = oracle - best scratch arm** (best of all scratch variants, including hand rules, as in Stage B).
2. **Ceiling check:** the share of the oracle's misses that are abstention or certificate-limited; if the oracle is itself abstention-dominated, no KB can help and the proposal fails.
3. **Regime check:** scratch learning-curve gap R_inf - R(n), where R_inf is held-out recall with all available messages under the same certificate; it is a model-free upper bound on sample-efficiency transfer.
4. **Go criterion (proposed, for the PI and falsifier):** oracle headroom >= 0.10 AULC (or the proposal's own metric) in >= 3 of 4 clusters or >= 60% of families, abstention share under the oracle <= 50%, and a pre-registered kill criterion. Checks use existing code or a learner-free script; **no KB learner is built until the criterion is met.**
5. Report the checks with the ceiling and regime numbers side by side, and register the prediction before the check.

## 5. Candidate proposals with oracle-headroom estimates
| # | Proposal | Q (what transfers) | Headroom estimate (not a measurement) | Check, with existing data and code | Risk and kill |
|---|---|---|---|---|---|
| F1 | **Specificity ceiling** (diagnostic, not a transfer claim) | none | Stage B suggests the binding limit is certificate abstention: oracle gap about +0.03 AULC (mean over 7 tuning families vs best scratch: giop 0, kerberos .024, ldap .009, onc-rpc .004, rdp .080, smb1 .040, smb2 .073) | For each dev family: certified bits of the best constant set from *all* messages under uniform, pooled-frequency and known-family nulls | If the full-data template cannot be certified under the frequency null, the regime has no headroom for any recall transfer and F2-F5 inherit the ceiling |
| F2 | **Known-family null** (detection objective: specificity against what the engine already knows) | The engine's 88 known families as the background distribution: a template is certified against first bytes of known families plus generic traffic instead of the uniform or pooled-frequency null | Unknown; could go either way (a known-family null can be stricter *and* looser than uniform). Plausible headroom because abstention (57-100%) is exactly a null-calibration issue. Touches the gate definition, so it is a PI and falsifier decision, not a quiet change | F1's third column, plus the fraction of oracle templates that certify under it, **without relaxing any threshold** | Risk: metric gaming by choosing a null that certifies; the untouched F-5 set must still pass. Kill: oracle abstention share still > 50% |
| F3 | **Multi-message / state-level specificity** | A priori structure of handshake pairs (request-response, challenge-response, length then body); specificity bits add across messages | Plausible: the binding limit is bits per flow and two messages can clear 19.93 where one cannot. Not measurable from stream fixtures (one chunk per flow); the 1055 session cases (about 4 per family) are the only data | Per family: certified bits of the best template for message 1 vs messages 1-2 from the session cases | Tiny data; handshake messages are often constant (cheap bits but common across protocols). Kill: < 0.10 families gain certification from the second message |
| F4 | **Search/compute headroom** (H-X-04 revised) | Prior over E-class parameters ordering the search | Candidate space 2804 vs budget 400 means ordering matters for what is reached; ratio unknown | Evaluations to the final selected model under uniform order vs oracle order, from the E learner already built | Value is synthesis time, not detection quality; commercial weight modest. Kill: ratio < 2 |
| F5 | **Lineage and version adaptation** (Type-I gap; same family evolves) | The old version's model as a strong prior (SMB1 to SMB2, MQTT 3.1.1 to 5, TLS versions) | Low on these fixtures: smb1 and smb2 scratch AULC .88-.96 under v5p (constants are long), so little is missing. It is the most commercially legible case but breaks the track's "unrelated family" premise and is retrieval, not abstraction (L-X-02) | Oracle = sibling model as KB for the pairs the fixtures contain, with the certificate unchanged | Mostly ancestry. Kill: oracle headroom < 0.10 on every pair |
| F6 | **Regime: n = 1 and large n** | Same Q as T-3, evaluated at other n | n = 1: scratch cannot decide anything and the KB is the only information; large n: scratch likely at its ceiling (no sample headroom). Unknown where between | Scratch and oracle recall at n in {1, 2, 3, 4, 6, 10, 20, floor(d/2)} per family, fixture diversity permitting | Fixture diversity (10-64 distinct messages) caps n; n = 1 may be uncertifiable for every arm |
| F7 | **Inference-level objective** (field-role accuracy and log-loss, not detection recall) | The T-3 prior | AUC 0.751 vs oracle 1.0 and vs lowest-offset 0.614: headroom is large *at this level*, but its link to a detector is indirect (it is the quantity the detection step wastes at the certificate) | Stage A already measured it; add a per-field-role accuracy table and compare with an authored prior's AUC | A result here is a mechanism result, not commercial value; keep the claim narrow |
Ranking by promise and cost: **F1 first** (cheap, learner-free, decides whether anything else has room), then **F2 and F6** (same script family), then F3 and F4, then F5 and F7. I do not recommend building any new learner before F1 reports.

## 6. Decision rules for Phase F
- If F1 shows the full-data template cannot certify under the frequency null for most families, the regime is specificity-limited; only F2 (a different null, a gate decision) and F3 (more bits) remain, and both need a PI and falsifier decision before work.
- If no proposal meets the go criterion, **abandon transfer-as-recall-gain on first-message templates at fixture scale** and report the track as a well-evidenced negative: the instrument limit, the content-prior harm, and the mechanism-level result (Stage A). That is a legitimate research outcome and should be stated at the same prominence as a positive one.
- Anything that changes the certificate, the null or the metric is a gate change: it needs the falsifier's ruling and the PI's approval, and it is registered before any result.
- No claim of commercial value from any of this: Tier 2 real data, the structured-negative gate (F-5) and complete-message data (T-2, shelved) are untouched.

## 7. Limits of this review
Priors and estimates are mine and not evidence. I have not read `HEADROOM_ANALYSIS.md`. Several numbers (oracle gaps) are my arithmetic on the engineer's table (STAGE_B_RESULT.md) with scratch arms chosen per family after the fact, which understates headroom if a better scratch arm exists and overstates it if the oracle benefits from a leak. The reporting half is no longer virgin (Stage 0), so checks that touch it need the ledger.
