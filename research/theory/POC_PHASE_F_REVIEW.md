# POC PHASE F REVIEW (Sonnet 1, 2026-11-28)

Inputs: falsifier `VARIANT_RESULTS_H3.md` (fbd81b4) and `VARIANT_RESULTS_H4.md` (b79aa4b); engineer `VARIANT_DESIGN.md` §12-13;
transfer-track headroom-first rule (`research/theory/transfer/PHASE_F_REVIEW.md` §6, on its branch). Evidence labels: **[M]** measured in H3/H4,
**[T]** derived here from stated formulas, **[G]** guess. Priors and estimates are mine, not evidence. No prior, threshold or gate is changed by this review.

## 1. Conclusion
1. **G-V2 is not met and Stage 2 stays blocked.** On H4 (14 labelled real protocols) no variant covers a protocol that A does not; the paired sign test has no discordant pair (p = 1). The sample, not the architecture, is the main reason: minimal descriptions (the falsifier's own caveat), 24 of 40 headings undescribed, one capture for most. [M]
2. **Central question: the bits gate is refusing for a mostly fundamental reason, conditional on a policy number.** At ε = 10⁻⁶ the shortfall of the three near-miss protocols is 10-13 bits, and the multiplicity term R accounts for at most 5.4 bits of it (§3). Removing R completely still rejects all six. What *is* a choice is ε, which encodes an assumed prevalence of the target among eligible flows. [T]
3. **The numbers that would settle the rest are cheap and not yet reported:** per-rule I_unif / I_marg / I_trigram / event bits, and per-rule hits in NEG-ALL (§5). Nothing here needs a new held-out look.
4. **A-ANCH is the one clear positive:** it removes A's planted forgeries at no recall cost on H3 and changes nothing on H4. It should become the A baseline from now on. [M]

## 2. Verdicts
Verdict words: **supported** (direction and strength), **not supported**, **refutation clause met (weak sample)**, **inconclusive**, **not run**. "Weak" means the evidence is real but small or synthetic.

### 2.1 H-T hypotheses
| ID | Verdict | Basis |
|---|---|---|
| H-T-01a gap detection is a unit test | stands | Stage 0 (906/906); not touched by H3/H4 |
| H-T-01b nuisance-structure discrimination | not run | Stage 2 |
| H-T-02 MDL ≈ CV/BIC | not run | Stage 2 |
| H-T-03 uniform-null calibration only | stands as a unit test; **its use as a deployment certificate is not supported** | gates-off rules matched other protocols' traffic (§2.2 V7). I_unif per rule is not reported, so the size of the gap is unknown |
| H-T-04 Good-Turing recall ceiling, report n_eff | illustrated, not tested | Nano's 285 messages are one capture, i.e. one unit; most protocols have one capture |
| H-T-05 specificity budget | **supported in the F1 form** (bits needed, not literals). The "2⁻⁴⁵ from a 7-byte literal" floor was an implementation guard (I3) and is replaced by θ(R, ε) | H3 and H4: C/D reject exactly the rules below θ; gates off they misfire |
| H-T-06 deployability at n_units ≥ 300 | inconclusive (below 300 units by construction) | H4 units are 1-30 per protocol |
| H-T-07 first message ≥ 80 % of information | deferred | no new evidence; H4 suggests the first message of the weak protocols carries too few *certifiable* bits, which is a different statement |
| H-T-08 drift codelength | withdrawn | |
| H-T-09 noise / poisoning replication | not run (optional) | |
| H-T-10′ isolation | partial | H4 `auth` field byte-identical for the 15 non-A variants over 1150 messages; the runner compares final status only, not the emission index (falsifier C-M4), so G-V1 is **not decided**. Stage 1 (i) and the inner-phase finding stand |
| H-T-11′ exact vs independent exact | not run in H3/H4 | |
| H-T-11b′ ≥ 10 % of certified rules fail empirically | **no evidence either way** | H4's misfires are from rules *below* θ; the hypothesis concerns rules certified ≤ 10⁻⁹ |
| H-T-12 | dropped | |
| H-T-13 | withdrawn; open prior-art question belongs to the falsifier | |
| **H-COV** coverage ≥ 30 % | **inconclusive, as the falsifier reads it** | point 2.5-5 %, exact upper 11.3-14.9 %; G0 neither stops (upper > 10 %) nor proceeds. See §4 for why counting the 24 undescribed as zero is the wrong direction to be conservative in |
| **H-B1** learning value | not run | Stage 2 blocked |

### 2.2 Variant predictions V1-V19 (H3 scored in `VARIANT_SCORING_H3.md`; H4 added)
| ID | Verdict after H3 + H4 | Basis |
|---|---|---|
| V1 B reach | **inconclusive** | B reaches failed-parser positives (Nano 285 and TDS 9 end `malformed`; 5 such protocols, 2 measurable) but A's DSL cannot express their rules, so Δ_B = 0. Zero discordant of 14 gives a 95 % upper limit of 19 % on the discordant share, above the 10 % refutation bar |
| V2 B-UDP | consistent, no power | B-U0/U1 = A on UDP |
| V3 C ≥ +10 pp | **untestable on H4** (falsifier's correction; Δ_C = 0 with minimal descriptions has no power either way) | H3: +2/12, synthetic and spec-derived. H4: 0 of 14. The causes in H4 are bits (6 protocols) and already-identified or already-expressible protocols (8), not a matcher failure |
| V4 D ≥ max(B, C) + 5 pp | **untestable on H4** (same reason; the numeric clause Δ_D ≤ max is met only because all deltas are 0) | Δ_D = Δ_B = Δ_C = 0. What the data show about the interaction: B alone reaches but cannot express, C alone expresses but is not eligible, D reaches and expresses and the gate refuses. That is the pattern the combination was meant to expose, with no covered protocol at the end of it |
| V5 loss attribution ≥ 0.6 | **undefined on H4 (0/0)**; H3 supports (ratio 1.0) | H4: Cov_fund under the *given* descriptions equals A's coverage, so there is no gap to attribute |
| V6 Cov_fund ≥ 0.5, Cov_D ≥ 0.8·Cov_fund | **not supported** | 4 of 16 described headings have spec bits ≥ θ (SIP, PostgreSQL, NFS, ACN), 10 % of 40 if undescribed count as 0. Three of the four are already identified |
| V7 bits predict collisions | **supported in aggregate, weak** | gates off (NEG-ALL): 414 matches, 8 labelled S7COMM messages matched another protocol's rule, 36 unlabelled cross-matches; every gated variant: 0 labelled cross-matches. The per-rule AUROC is not computable from the report |
| V8 robust null beats uniform | not run | needs the per-rule table |
| V9 efficiency η | not run | needs b_spec per protocol and rule bits |
| V10 CPU ratio ≥ 3 | **mixed** | wall-clock: whole-corpus CPU 5-9.5 ms for all variants, single runs, no ratio claimable (my prior assumed 2 000-byte buffers re-scanned per update). Work units: C 17 vs B 26 192 per worst message. So the cost *shape* favours C and the wall-clock prediction is not supported |
| V11 memory ≤ 320 B | **supported** | C and D retain 20 B (H4) and ≤ 40 B (H3); B 2000 B (100×) |
| V12 latency | not run | `decision_offset` not reported |
| V13 dispatched overhead | not run | |
| V14 isolation | partial (see H-T-10′) | |
| V15 conflicts ≤ 0.5 % | consistent, weak | gated 0 labelled cross-matches; 2 unlabelled H.223-headed messages that look like SIP are not adjudicable |
| V16 abstention | not scoreable | 1 ambiguity abstention in D against about 10 matches is one event |
| V17 UDP multiplicity | not run | |
| V18 stable evaluation | supported, low power | 0/1150 (H4) and 0/1960 (H3) differences; non-monotone case not exercised in either |
| V19 worst-case cost ≥ 100× | **supported in work units** | worst message: B-T0 26 192 units vs C-W320 17 (1 500×). A's wall-clock worst case (1.2 s) was not re-measured, and H4 messages are not adversarial |

Tally: **V6 not supported; V10 mixed; V3 and V4 untestable on H4 (they were not refuted by H4, only by nothing); V1 inconclusive.** The safety and memory predictions (V7, V11, V18, V19) hold, weakly. (An earlier version of this review listed V3 and V4 as refutation clauses met; the falsifier's correction is adopted.)
My coverage priors (V3 0.4, V4 0.3, V6 0.3 after D-010) were already low; V6's was still too high for this sample. Calibration note: this is the second track (after transfer) where my priors that the instrument would respond were too optimistic.

## 3. The central question: fundamental or implementation?
**3.1 Decomposition of the threshold.** θ = log₂(2R/ε) = log₂(1/ε) + log₂ 2 + log₂ R = 19.93 + 1 + 5.36 = 26.3 bits at R = 41, ε = 10⁻⁶. [T]

| Protocol (robust bits) | shortfall at R = 41 | shortfall at R = 1 | ε that would admit it at R = 41 | at R = 1 |
|---|---|---|---|---|
| Harman HiQnet (16.0) | 10.3 | 4.9 | 1.3 × 10⁻³ | 3.1 × 10⁻⁵ |
| Nano (14.4) | 11.9 | 6.5 | 3.8 × 10⁻³ | 9.3 × 10⁻⁵ |
| TDS (12.9) | 13.4 | 8.0 | 1.1 × 10⁻² | 2.6 × 10⁻⁴ |
| iSCSI (9.1) | 17.2 | 11.8 | 0.15 | 3.6 × 10⁻³ |
| OpenFlow (6.7) | 19.6 | 14.2 | 0.79 | 1.9 × 10⁻² |
| NTP (3.0) | 23.3 | 17.9 | no useful ε | 0.25 |

- **R is not the cause.** Setting R = 1 removes 5.4 bits; every one of the six is still short, by 5-18 bits. The set budget Σ 2^(−I_i) ≤ ε/2 gives the same verdict, because a single rule at 14.4 bits already contributes 4.6 × 10⁻⁵, 90× the whole budget. Reallocating the budget between rules cannot rescue them.
- **ε is the real lever, and it is a policy, not a fact.** For recall r, target prevalence π among eligible flows and a required precision P, the flow-level FP must satisfy ε ≤ π r (1 − P) / ((1 − π) P). ε = 10⁻⁶ corresponds to π = 10⁻⁴ at P = 0.99. At π = 10⁻³ it is 10⁻⁵ (θ = 23.0 at R = 41); at π = 10⁻² it is 10⁻⁴ (θ = 19.6). Even the loosest of these still rejects Nano, Harman and TDS at R = 41. **θ is therefore "too conservative" only under a prevalence far above the one the 10⁻⁶ target assumed.** Which prevalence applies to unknown-path traffic is not measured anywhere in this programme.
- **A fundamental part remains for any ε:** a rule whose robust bits are b misfires on about 2^−b of null messages. At 13-16 bits that is 10⁻⁴-10⁻⁵ per message and direction, and real traffic is not uniform (F1, F2). H4 shows the cost: with gates off, 8 labelled S7COMM messages were matched by another protocol's rule. That is one capture, so about one unit, and I do not claim a rate from it.
- **Whether the gate is under-protected is unmeasured.** The nulls were trained on **77 TCP negative messages** (falsifier, weakness 4), so the excess test has little power at moderate null probabilities (at 77 units a 3× excess on a probability near 0.02 goes undetected, about 1.6 bits). That is a reason to enlarge the negatives (H-6), not evidence that the robust bits are too high. The S7COMM misfire came from rules below θ that the gate already rejects; it does not show that any *admitted* rule is under-protected. The per-rule null table (H-1) is what would show whether the nulls or the descriptions bind. [T]

**3.2 Answer.** The refusals are correct at the authoritative standard (ε = 10⁻⁶), and they are a fundamental limit **of those descriptions at that standard**. Two things are implementation or policy: (i) the choice of ε and the single tier; (ii) the minimal descriptions, which hold only the constants the description author was sure of. Neither is a defect of the matcher.

**3.3 What I would change, as a proposal that needs your and the falsifier's decision (nothing here is applied).**
- A **two-tier output** in the shadow channel: `authoritative-grade` at ε = 10⁻⁶ (unchanged), and `advisory` at a stated looser ε (for example 10⁻⁴ with π = 10⁻²), always labelled as such, never merged into verdicts, with its own reported precision. This is consistent with Lee's separation of experimental from authoritative output. It would admit Harman, and Nano and TDS only if their other fields were described (§5). It must be pre-registered before the next look, with its own set budget, so it is not a post hoc retuning.
- **No change to θ for the current gate**, for the reason in `VARIANT_SCORING_H3.md`.

## 4. G0 and missing data (for Lee)
The 24 undescribed headings are counted as not covered. That is conservative for "proceed" and **permissive for "stop"**, the direction N-F forbids missing data to push. The honest statement is partial identification: coverage lies between 2/40 (2 covered, all undescribed uncovered) and 26/40 (all undescribed covered), so G0 cannot decide, which is the falsifier's "inconclusive". Restricted to the 16 described headings, 1-2 covered gives an exact 95 % upper limit of about 25-34 %. For G0 to be able to stop at an upper limit below 10 % with zero covered, 30 described protocols are needed (rule of three). So the decision is **not stop**, and the data to decide it cost descriptions, not engineering.

## 5. Headroom-first: what would raise the number of real protocols in reach
Rule applied (transfer review §6): oracle first, then ceiling, then go/kill, before any build. Fixtures and minimal descriptions can veto but never support a go.

| # | Direction | Oracle check (cheap, no new look) | Ceiling | Go criterion | Kill |
|---|---|---|---|---|---|
| H-1 | **Per-rule null table** | Engineer reports I_unif, I_marg, I_trigram, event bits and θ for all 41 rules; falsifier supplies per-rule NEG-ALL hits | shows whether the null or the description binds | enables V7 AUROC ≥ 0.8, V8 | none (diagnostic) |
| H-2 | **Richer descriptions** | A spec-writer who sees the specifications, not the captures, writes the *full* fixed structure of the first message (constants, enums, length relations, fixed padding). Compute b_spec(full) with `specc` | b_spec(full) per protocol | ≥ 3 of the 6 weak protocols reach ≥ θ under I_robust; compare with minimal | fewer than 2 reach θ at R = 41, ε = 10⁻⁶ |
| H-3 | **Length-consistency bits** (`length_bits`, not implemented in the frozen gate) | Count, in the 6 weak protocols, fixed length fields whose consistency with message length is rare in the negatives | up to about 16 uniform bits per 2-byte field, much less under an empirical null | adds ≥ 6 bits for ≥ 3 protocols with the empirical event null | adds < 3 bits |
| H-4 | **Longer windows** | None needed: C-W64..W1000 results are identical in H3 and H4 because every described structure lies in the first bytes | 0 on current descriptions | only if H-2 finds fixed fields beyond byte 24 | nothing found beyond byte 24 |
| H-5 | **Multi-message / both-direction evidence** | For protocols with a deterministic handshake, take conversations from independent implementations; compute the joint null from negative *flows*, not messages | bits add only if null masses multiply; within-flow correlation breaks that; the union term N_states grows | gain ≥ 6 bits over message 1 under the empirical null in ≥ 3 of 4 clusters | no gain, or needs more flows than can be collected |
| H-6 | **Larger, diverse training negatives** | Use licensed public captures (Lee-approved, with the leakage checks), thousands of independent units rather than 77 | makes the robust bits trustworthy; will lower some | needed for any claim below about 10⁻² | none |
| H-7 | **Advisory tier (§3.3)** | Re-score existing NEG-ALL/gated outputs at the pre-registered advisory θ, labelled post hoc | admits Harman only at R = 1; others need H-2/H-3 | pre-registered precision ≥ 0.9 on the advisory tier | advisory FP exceeds its own pre-registered bound |

Estimates [G, labelled, not evidence]: H-2 and H-3 together could plausibly lift Nano, Harman and TDS to or near θ (TDS pre-login headers and Nano's frames have fixed header fields beyond the first constants), but I have not read those specifications and my track record on "the instrument will respond" is poor (priors 0.63, three stops). H-5 needs complete conversations and is gated by the falsifier (F-14 conditions): a gate change with its own registered certificate. Longer windows (H-4) have zero measured headroom.

**What I would not do:** raise ε to admit weak rules in the authoritative tier; widen R's budget; synthesise (Stage 2) before H-1 and H-2; count undescribed protocols as uncovered for a stop decision.

## 6. Field atoms in the frozen gate (engineer, VARIANT_DESIGN §18, e198534)
Checked against `C_GATE_NULL_SPEC.md` §3 and §5 and the engineer's `EvaluateWithFields`, `FieldP` and `eventP` (`full_clone_v2.patch.txt`); I did not review `Field.pUnif()` or the oracle rules themselves.
- **Composition: as specified.** Blocks reading disjoint bytes multiply (spec §3 "Composition"); the rule's p_cert is floored at its uniform probability (spec §4 check 6, I_robust ≤ I_unif). `IRobust` exceeding the displayed terms was a reporting artefact of that product, now fixed by an additive report; on the 54 oracle rules IRobust, PCert and IUnif are unchanged.
- **"Capped by the analytic value" is conservative, with one qualification.** The code sets `PEv = pa` unless the cluster Poisson test rejects, then `PEv = max(pa, UCL)`. So a field's probability is **never below the analytic value**: the event test can only raise it. (A `min` would have been anti-conservative; it is not.) For `length_rel` the analytic `pa` is the measured-length-distribution value of spec §5.
- **Qualification 1: only the analytic and event nulls are applied to field blocks.** The spec (§3) also takes the sum of per-value Q_pos / Q_bigram cells for a field and then the max over the four nulls. For field blocks the frozen code applies the event test alone. The event rate is the direct empirical quantity and has more power than a product of byte marginals when the null probability is tiny (one hit rejects), so the two rarely differ much. They can differ when the field's accepted value is built from individually common bytes whose joint is rarer in S than their product, where the spec value would be larger. Immaterial unless shown otherwise; it is a **gate-version property of `cgate-v1`**, not a defect.
- **Qualification 2: power.** The event test cannot detect small excess at moderate null probabilities with 77 negative units (F2). Same remedy as H-6.
- **Check requested, not a change:** on the 54 oracle rules, report the spec-style Q_pos / Q_bigram value for each field block next to the event value. If no rule moves by more than 0.5 bit, record the departure as immaterial. If any does, that rule is reported with the larger p as a second figure; the frozen gate is not edited (any change is `cgate-v2`).
- `from_end` fields are an engineer extension (spec §5 does not define them). Acceptable as an eligibility rule (messages shorter than the offset are ineligible), but it should be listed as extension in the gate's version notes.

## 7. Requests and next steps
1. **Engineer:** H-1 (per-rule null bits for the 41 rules of H4) and a compare-by-emission-index mode for G-V1 (falsifier C-M4).
2. **Falsifier:** per-rule hit counts from NEG-ALL; H-2 descriptions by a spec-reading agent (labelled, not human); adjudication or removal of the unlabelled cross-matches; a ruling on the advisory tier and on counting undescribed protocols.
3. **PI:** G0 goes to Lee as `inconclusive` with the partial-identification interval (§4); Stage 2 stays blocked; any new look is a new variant label with its own registration.
4. **Me:** `cgate-v2` is not needed; the D-013 deep-offset diagnostic is moot until descriptions have deep fields (H-2 will say).
