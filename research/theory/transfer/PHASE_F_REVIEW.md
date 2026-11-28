# PHASE F REVIEW AND CONCLUSION OF THE TRANSFER TRACK (Sonnet 1, 2026-11-28) — final

Finalised after the falsifier's F-12 (Stage A audit and Phase F challenge) and F-13 (binding veto of F8), and the engineer's `HEADROOM_ANALYSIS.md` and F8 result (PR #7). The transfer harness is paused. Priors and estimates are mine and not evidence; evidence labels: **[M]** measured, **[T]** argued, **[G]** guess.

## 1. Conclusion (the falsifier's wording applies)
**Cross-protocol transfer is untestable in the single-first-message, certified-template regime. This is an instrument limit. It is not a negative result on transfer.** Four result-bearing steps gave the same picture [M]: **Step 0** structure share 0.222 (CI [0.189, 0.278]) under the registered code, 0.326 under fixed 8-bit integers (macro structure bounded to about 11-16% of model cost); **C1/v2c** every KB arm within 0.001 of scratch, positive control +0.001 (1 of 8); **E** expressiveness +0.005/+0.022 vs the +0.05 bar, PC1 fails; **T-3** PC1 0.069 vs 0.25, PC2 -0.062. A leaked oracle for "which positions are constant" adds under 0.10 AULC headroom over the best scratch arm at every window (F-13: C-BER 0.013, C-RPCIDL 0.023, C-SMB 0.070, C-TPKT 0.080 at W = 2000). Under the frequency-null certificate abstention caps recall at 1 - abstention whatever the ranking (kerberos .90, onc-rpc 1.00, ldap .70 at n = 6), and headroom remains only for rdp and ldap at n = 2.
One negative observation, descriptive only and not a tested claim: under learner v1 the byte-value content prior gave negative transfer in 8 of 8 dev clusters (mean rho -0.118) [M, dev data, a learner later fixed, attributed by an ablation, never tested]. The track has no tested finding in either direction.
Three stops, one cause: the regime left almost no room for a prior on position constancy (the oracle tested was a leak of which positions are constant, the T-3 channel) and none was found for the length/count structure that E could express. Priors on other aspects were not tested. That says what this instrument can measure; it says nothing about whether accumulated knowledge helps elsewhere.

## 2. Registered predictions, scored (calibration) [M]
| Prediction | Prior | Outcome |
|---|---|---|
| P-S0-01 structure share in [0.30, 0.40] | (illustration) | falsified (0.222) |
| P-E1a expressiveness >= +0.05 | 0.55 | not met |
| P-E9 E positive control passes | 0.65 | failed |
| P-T3-1 Stage A AUC >= 0.65 and log-loss gain >= 0.05 | 0.60 | not met (AUC met; log-loss 0.028) |
| P-T3-2 PC1 passes | 0.70 | failed |
| P-T3-12 KB beats lowest offset in AUC | 0.55 | met on the macro average, but the win comes from two clusters (Stage A) and the KB lost to lowest-offset on C-BER; see 3 (F-12) |
| P-F8 predictions | various | not evaluated; F8 vetoed (F-13) |
My priors that the instrument would respond averaged 0.63; none of the three tested did. Rule adopted: **an oracle (positive control) on existing code before any KB design.**

## 3. Corrections accepted from the falsifier (F-12, F-13)
- **Stage A is a narrow pass of a stop rule, not a mechanism result.** Per-cluster log-loss gain: C-BER +0.093, C-RPCIDL +0.009, C-SMB -0.012, C-TPKT +0.021; without C-BER the mean is 0.006, below the stop line. The macro AUC win (0.751 vs 0.614) comes from two clusters where lowest-offset is at chance or below (C-BER: KB 0.867 vs lowest-offset 0.950, the KB loses there). Offset-only KB reaches AUC 0.694. The bootstrap resamples 4 clusters (about 35 distinct resamples), so "lower bound 0.675" is not a confidence bound. I withdraw my wording that Stage A "supports" H-X-09; it is consistent with "a prior carries some information about variability" and no more.
- **"Abandon" was wrong for H-X-01a/01b.** Status is **"not run: instrument insensitive"** (three stops), never a refutation; old IDs keep their text and status; replacements get new IDs (H-X-15 onward) registered before data. "Well-evidenced negative" is replaced by "instrument limit".
- **H-X-06 stays defined on untouched structured negatives (F-5), not on a null;** changing the certificate null is a gate change (F-1, F-11 C1) needing the falsifier's ruling and the PI's approval.
- **H-X-04 is not compute-only:** the learner stops after 3 consistent candidates within a 400-evaluation budget, so search order changes which model is selected.
- **F8 is vetoed and binding for the transfer track (F-13).** My premise that fixtures could not veto a long window was corrected: the effective template length is min(W, shortest training sample); median effective window at W = 2000 and n = 4 is kerberos 99, ldap 28, onc-rpc 24, rdp 19, giop 20, smb1 93, smb2 138 bytes. The veto stands on smb and kerberos, where the window did grow. Any fixture sweep reports the effective window beside every W. D (complete messages) has value only as POC capability research, outside this track.

## 4. Status of the hypotheses
| ID | Status | Note |
|---|---|---|
| H-X-01a, 01b | **Open; not run: instrument insensitive** | Untestable in this regime; not refuted |
| H-X-02 reusable primitives | **Survives, narrowed** | Learner-free primitive census only; no composite demonstrated (length relation holds in about 4 of 11 families on all messages, 7 at the 90% rule, and that is base-class LEN) |
| H-X-03 composition vs retrieval | **Shelved** | Needs a working E; E stopped |
| H-X-04 search/order effect | **Survives, reworded** | Order-dependent model quality plus time; not separable |
| H-X-05 unseen implementations | **Shelved** | No implementation-level data |
| H-X-06 FP gate | **Survives as a safety gate** | The window caveat reduces what the mutation-acceptance numbers show; the untouched F-5 set is the test |
| H-X-07 negative transfer | **Survives as an open question** | v1 content-prior harm observed descriptively on dev, not a tested claim. Safe-prior question is open math (see FABLE contribution) |
| H-X-08 accumulation curve | **Untestable at this scale** | m <= 8, insensitive instrument; not refuted |
| H-X-09 field-role identification at small n | **Survives, weak** | Stage A as audited; keep narrow, not promoted |
| H-X-10 learned vs authored | **Not testable; any replacement gets a new ID** | A2-agent maps 9 of 25 primitives; an A2-prior-agent authored before any Stage A numbers are seen |
| H-X-11 novelty | **Open** | The falsifier's prior-art search governs |
| H-X-12 non-regression | **Survives as a gate, untested** | No KB was ever deployed |
| H-X-13 content-prior channel | **Positive claim unsupported; harm observed** | |
| H-X-14 variability prior | **Survives at mechanism level, weakly** | Detection recall has no headroom here (Stage B, F-13) |
**What survives overall:** the measurement framework (frozen metric, controls, positive-control-first rule, custody of held-out data), H-X-07, H-X-06 and H-X-12 as safety gates, narrow H-X-02/04/09, and the unresolved question H-X-01 in a regime that can answer it.

## 5. Why the regime has little headroom (labelled claim by claim)
[T] Setting: first W bytes, a certified specificity budget B bits (a detector D with null mass Q(D) <= 2^-B), recall P_t(D). The oracle value is the Neyman-Pearson optimum R_or(B) = max over {D: Q(D) <= 2^-B} of P_t(D). A prior helps only in the gap between that and a good scratch learner, and only where estimation error, not the budget, limits recall. [T, arithmetic only, not data; F-14 recomputed the T=3/A=0, T=1/A=2 and T=2/A=2 cells] Toy model: k constant positions are needed to pay the budget; the sample shows T truly constant and A accidentally identical positions; scratch picks k of the T + A at random, a perfectly ranking prior picks true constants (reliability 0.97 vs 0.35 for accidental). Expected recall (scratch / perfect ranking), k = 3:
| T \ A | 0 | 2 | 6 | 20 | 60 |
|---|---|---|---|---|---|
| 1 | abstain | 0.12 / 0.12 | 0.08 / 0.12 | 0.05 / 0.12 | 0.05 / 0.12 |
| 2 | abstain | 0.22 / 0.33 | 0.11 / 0.33 | 0.07 / 0.33 | 0.05 / 0.33 |
| 3 | 0.91 / 0.91 | 0.32 / 0.91 | 0.16 / 0.91 | 0.08 / 0.91 | 0.05 / 0.91 |
| 8 | 0.91 / 0.91 | 0.59 / 0.91 | 0.33 / 0.91 | 0.14 / 0.91 | 0.07 / 0.91 |
Three regimes: **T < k** (the data cannot pay the budget; every learner abstains or certifies on accidents, and a prior cannot create specificity), **A = 0** (nothing to rank; scratch already optimal), and **T >= k with A >= 2** (the prior matters, gain up to 0.6). [M, thin] The observed harness behaviour (oracle equals the hand rule or abstains) is compatible with the first two regimes, not shown to be in them; abstention that *rises* with n is what T < k predicts, because more data removes the accidents that supplied bits at small n [G, untested]. [M] The scratch comparator includes a strong hand prior (lowest offset), which already captures most of the ranking value for header-first formats. [T] This is a model, not a result; the precise statement is open math (the FABLE contribution).

## 6. Headroom-first protocol (kept as the rule for any future direction)
1. **Oracle:** give the same learner the true Q by deliberate leak; headroom = oracle - best scratch arm, scratch including hand rules. 2. **Ceiling:** the oracle's abstention share. 3. **Regime:** scratch learning-curve gap R_inf - R(n). 4. **Go criterion** (proposed): oracle headroom >= 0.10 in the proposal's own metric in >= 3 of 4 clusters (or the pre-registered cluster count), oracle abstention <= 50%, a pre-registered kill criterion. 5. Fixtures can veto, never support a go, where fixture habit (seed mutation, L-X-05) inflates the oracle; a go needs independent data. 6. Passing the criterion does not predict detectable transfer (Stage A: a KB captures at most about half of the oracle's ranking gap). 7. Anything that changes the certificate, null, metric or window needs the falsifier's ruling and the PI's approval, registered before any result. 8. No claim of commercial value without the untouched F-5 set and independent data.

## 7. Candidate future directions, as headroom-first proposals (none approved; none built)
| # | Direction | What would transfer | Oracle-headroom estimate | Data it needs (and custody) | Check before any build | Kill |
|---|---|---|---|---|---|---|
| D1 | **Multi-message / state-level detectors** | Handshake archetypes (request-response alternation, challenge-response, length-prefixed streams), automaton fragments | **Unknown [G].** If message null masses multiply (independent messages), specificity bits add, so two messages can pay a budget one cannot (the T < k regime relaxes). Within-flow correlation breaks additivity | Complete conversations from independent implementations; the stream fixtures are one chunk per flow; about 4 session cases per family (1055 total) exist; loopback conversations (T-2 revived, approved by Lee as sources) with the falsifier holding held-out; at least 30 conversations per protocol and 6+ lineage clusters | On the session fixtures: oracle certified bits of the best template for message 1 vs messages 1-2, under both nulls, per cluster | Oracle abstention with 2 messages still > 50%, or no bit gain beyond message 1 |
| D2 | **Objectives without a hard specificity budget**: ranking and triage of the unknown residual for analyst review, hypothesis proposal for human validation | A representation of first messages learned from known families | **Unknown [G].** The regime that blocked transfer is the certified-detector objective; ranking has no budget to pay. The weaker guarantee (a triage aid, not a safety case) is the price | Labelled fixtures plus independent captures (Lee approved public captures with checks); unlabeled mixture; custody as for held-out | Clustering or retrieval quality of scratch features vs oracle (true-family-informed) features on an unlabeled mixture; define the metric (purity, recall@k of true family) before looking | Oracle - scratch < 0.10 in the metric in most clusters |
| D3 | **Known-family null** (specificity against what the engine already knows) | The engine's 88 families as the background distribution | **Unknown.** Could be stricter or looser than uniform; abstention is exactly a null-calibration issue | The families' first messages; F-5's look-alike classes must not derive from any family used in the null (circularity) | A gate change: needs the falsifier's ruling and an F-1-style registration first | Oracle abstention still > 50% under it |
| D4 | **Inference-level objective** (field-role accuracy, log-loss) | The T-3 variability prior | Stage A as audited: concentrated in one cluster, weak comparator elsewhere | Independent data (fixture habit leaks); an authored prior comparator written before anyone sees numbers | Per-role accuracy table vs an authored prior | KB not better than the authored prior |
| D5 | **Lineage and version adaptation** (Type-I gaps, the family evolves) | The previous version's model as a prior | Low on smb (scratch AULC .88-.96) | Version pairs (SMB1/2, MQTT 3.1.1/5, TLS versions) | Oracle = sibling model as KB | Not counted toward lineage-independent tests; POC-support only |
| D6 | **Other regimes** (n = 1, large n) | Same Q | n = 1 is memorisation; large n leaves scratch at its ceiling | Frozen grid {2,3,4,6}; a new grid is a new metric | Exploratory only, never confirmatory | |
Ordering by value over cost: **D1 and D2 first** (they remove or relax the binding constraint), D3 as a gate proposal for the falsifier and PI, D4-D6 low priority. A transfer claim in any of them still faces the positive control first.

**Preconditions from the falsifier (F-14); proposals only, nothing approved.**
- **D1** is a gate change. The certificate uses k = 1000 messages per flow, so a multi-message template changes the union-bound count and the applicable null (directions, within-flow correlation); specificity bits do not simply add. It needs a registered certificate derivation and the falsifier's ruling before any check. The kill criterion becomes the K1 form: abstention under both nulls at n = 4 for kerberos, onc-rpc and ldap, and a bit gain of at least 6 bits over message 1 under the frequency null, in at least 3 of 4 clusters. About 4 sessions per family is too few for any oracle statement (at n = 4 the oracle is the sample). Fixtures are engine-authored: they can veto, never support a go.
- **D2** must be registered as a separate hypothesis with new IDs, its own positive control, and no claim that transfer is "unblocked" (the product claim becomes a triage aid, not a detector with a bounded false-positive rate). The scratch baseline is the best of several: hashed prefix n-grams, entropy and length features, and a feature set authored by a fresh agent. Kill: oracle - scratch < 0.10 in at least 3 of 4 clusters; fewer than 6 clusters means descriptive only. Metric, mixture prevalence and leave-cluster-out rule are fixed before data is read; the falsifier holds the mixture. Family labels make the oracle an upper bound only, and labelled fixtures must not also supply mixture members.
- **D3** stays a gate change with F-5 circularity; it needs an F-1-style registration first.

## 8. Open mathematical questions (handed to the Fable lab)
See `FABLE_CONTRIBUTION_Q-FL-09-14.md` (this directory; the exchange thread quotes it in the next handoff), in particular: **when can any prior matter under a certified specificity budget?**

## 9. Limits of this conclusion
The conclusion is about this instrument: first-message templates, a 24-byte-effective window, n = 2-6, about 11 authored fixture families in 8 clusters, certificate 19.93 bits (uniform and pooled-frequency null), exact-match templates. Fixtures are seed mutations written by the engine's authors; real traffic could differ in either direction. The reporting half is not virgin (Stage 0), and nothing was run on Tier 1 or Tier 2 data. The toy model in section 5 is arithmetic, not a measurement.
