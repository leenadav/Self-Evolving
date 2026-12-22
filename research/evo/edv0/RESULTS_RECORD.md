# EDv0 dev results record, 16 to 22 Dec 2026

Rev 1.1 (Baselines lane, 22 Dec 2026, for the PI; rev 0 e4e21e59 kept as RESULTS_RECORD_rev0_e4e21e59.md). **Every result here is DEV, NOT COUNTED.** Almost all are
SELECTED-ON: the 22 dev families were studied many times before and during this period. No result here is evidence
about unfamiliar protocols or about the counted bars.

Ground rules for this record:
- Families appear only as opaque tokens, and only pooled numbers are given. There are no family names, no row bytes and
  no row ids.
- No sealed, reserve, floor or key-holder custody file was read to write it. KH-held figures are quoted as the KH
  released them (ledger seq).
- Shas are the first 8 hex digits of sha256, taken from the project-files copies under `edv0/` (`phase2/`, `synth_b/`,
  `structure/`) on 22 Dec, or from `main` where a path starts with `research/`.
- "Re-derived" names who recomputed the numbers after the run. "Not recorded" means this record has no evidence of a
  re-derivation. It does not mean the numbers are wrong.
- CF tier-1 check of this record (22 Dec): the CF matched the shas to files. It compared these rows' numbers with their
  result files: GAP-2, SEL-REF, SEL-A, SEL-B, TLV-NEST-1, DATA3-COVER, XFER-2, and the rows changed in rev 1. The CF did not
  re-check the other numbers, including section 0, most of section 3, section 6 and Fable's all-22 figures.

## 0. Denominators and the comparator

| universe | positives | "!" rows | other-family negatives |
|---|---|---|---|
| all 22 dev families (Fable harness, grouped 5-fold outer CV) | 266 (198 groups) | 9,922 (451 per family) | 7,390 |
| SEL-DESIGN, 15 families (SPLIT.md rev 2.1 aa441ff2) | 189 (138 groups) | 451 per family | per family |
| SEL-FINAL, 7 families (one pass per lane) | 77 (60 groups) | 451 per family | per family |

Numbers are written **TP / "!" FP / other FP**, in rows, unless the entry says otherwise.

- **Comparator from 19 Dec:** fable-b0 = Fable's learner (main 67d1ed8e) plus the SEL-DESIGN-only prior patch
  (fable_b0.py 772bf462, PINS.md c1942883). On SEL-DESIGN, balanced is **109 / 22 / 0** and strict is **43 / 4 / 0**
  (b0_design_v3 result.json d7127776, design traffic 115086d6).
- **The "!" FP pool:** of fable-b0's 22 balanced "!" FP, 17 sit in cells that also hold a TP and 5 do not.

## 1. Fable learner and the rule-selection phase (19 Dec)

| id | owner | rule | result | numbers | verdict | re-derived |
|---|---|---|---|---|---|---|
| FABLE learner (#526, merged 67d1ed8e) | Fable (external run) | research/evo/edv0/fable_dev/RULE.md 4c581bde | fable_dev/RESULT.md ed4f345f, result.json db863937 | all 22, one outer pass: strict 56/3/0, balanced 120/20/1, loose 136/41/3 of 266; shuffled labels 0 TP | bar NOT met: 0/22 families at recall >= 0.90 with 0 FP. Became the new dev baseline (Lee, 19 Dec) | CF tier-1 (headlines, SHA256SUMS); KH leak read clean; M1 FABLE-REPRO-1 exact (phase2/fable_repro1/RESULT.md 01db3010, 108/108 tests, byte-identical result.json) |
| SEL-SPLIT | Prereg | phase2/sel/SPLIT.md aa441ff2 (rev 2.1) | n/a | 15 SEL-DESIGN / 7 SEL-FINAL, public seed (draw.py 720b23bd) | split fixed; FINAL is exposed, not unseen | CF + red team OK |
| SEL-REF | Baselines | n/a | phase2/sel/REF_DESIGN.md 24f9eca4 | Fable's published outer outputs on SEL-DESIGN: balanced 104/14/0, strict 55/3/0 of 189 | reference only, not the FINAL comparator | CF wording points |
| FABLE-BASE-1 (fable-b0 arm, #528) | M1 | phase2/fable_base1/RUN_RULE_B0.md 5a2873e6 | RESULT.md 65159e68, ATOMS.md 370f6217 | fable-b0 on SEL-DESIGN 109/22/0 balanced, 43/4/0 strict; 0 of 110 Fable fold rules map exactly to profile/1 | comparator defined | CF tier-1 |
| GAP-2 | M1 | n/a | phase2/fable_base1/GAP2.md 9d8cf1ab | profile/1 with ft + payload + tlv + kif: 107/24/0 vs native 109/22/0 (SEL-DESIGN) | the atom gap is nearly closed | not recorded |
| SEL-A (invariant reliability score) | SYNTH-B | none filed | synth_b/sel_a/DESIGN_RESULT.md c2cbabce | best design run balanced 106/24/1; others at or below fable-b0 | design-negative; no RULE; FINAL pass unspent | not recorded |
| SEL-B (per-family operating point) | Synthesis | structure/sel_b/RULE.md e3aa317f (rev 2) | RESULT.md 50d06732 | **SEL-FINAL one pass**, pre-set primary comparison: SEL-B (eps 0.015) 13/7/0 of 77 vs fable-b0 wide 9/4/0. For reference, fable-b0 balanced 16/6/1 | no decidable difference; moves along Fable's frontier | p1_check 0 differences (7 fam x 6 points); CF tier-1 on RULE |
| SCOUT-AFD-1 | Synthesis | structure/scout_afd1/RULE.md 73bf232c | RESULT.md 9eb3c882 | AFD equals fable-b0 at every point (strict 43/4/0) | NO PASS, vacuous on these rules | CF no objection + red team OK before the run |

## 2. profile/1 atoms and the end-to-end chain (19 to 20 Dec; engine rule language, not scores)

| id | owner | evidence | what was shown | merged |
|---|---|---|---|---|
| TEXT-1 (ft atom, #530) | M1 | phase2/text1/RESULT.md f6ed1d45 | byte-exact port of Fable's text checks | 61d4b1e5 |
| FRAME-1 (TCP payload frame, #531) | M1 | phase2/frame1/RESULT.md b45d3f08 | frame mode + end hooks; fuzz split-invariance green on final head | 2ab82712 |
| KIF (keyed implication, #532) | SYNTH-B | vs1/e2e_fable/kif_532/RESULT.md 0e977742 | 0/722 disagreements with Fable's atom | 8f277562 (20 Dec) |
| TLV-1 (tlv atom, #533) | Synthesis | phase2/tlv1/RESULT.md c0d2c2dc | parity 0 differences on 646,391 checks over 799 rows; combined dev pin compile.py eefdcbdf | 540f257d (20 Dec) |
| E2E-FABLE | Loop | vs1/e2e_fable/RESULT.md 6a44dc75 (first run: 2 of 5 pass); kif re-run vs1/e2e_fable/kif_532/RESULT.md 0e977742 | after KIF, on one whole-family dev set: 3 of 5 stages pass; stage 4 stub gate rejects (known token reason); stage 5 0 regressions of 7,469. Stage 4 addendum in the same file: one diagnostic isolated v2 gate read (KH OK, ledger seq 147) ACCEPT, gain 14, holdout 14 of 20 with fp 0, 150 negatives fp 0, go test 10 = 10 (edv0/gate_scope_v2/wfb_diag2_results/verdict_diagnostic.jsonl 47f74884). KH caveats: same holdout rows as read 1, selected-on, holdout mostly generator rows | "chain runs a Fable-derived rule end to end; not acquisition evidence, not a score" |

Each atom carries the disclosure "(R) generic structure atom, no protocol constants, no family names". Each one had KH and
CF tier-2 DEV OKs before its merge. None is a counted pin.

## 3. Astra and Scout proposals on fable-b0 (19 to 21 Dec, SEL-DESIGN, outcome tests)

The bar in each RULE was set before the run. "NOT EXERCISED" means the label-free opportunity count was below the stop
rule, so there was no scored run (process from 20 Dec 08:10Z). **None of the 39 entries passed.** Some entries are diagnostics or calibrations, not proposals.

| id | owner | rule | result | numbers (balanced unless stated) | verdict | re-derived |
|---|---|---|---|---|---|---|
| ASTRA-COVER-1 | Baselines | phase2/astra_cover1/RULE.md fa9e8f83 | REPORT.md 80551004 | rules found 3/295 cells; audit veto 63/66 | REFUTED | CF + RT |
| ASTRA-PAIR-1 | Baselines | astra_pair1/RULE.md 49493ce8 | REPORT.md acf75352 | AB arm: 74 rules from 13 families, 92 hits, "!" FP 52 (bar <= 10), other 0 | REFUTED (P3) | CF + RT |
| PERTURB-1 | SYNTH-B | synth_b/perturb1/RULE.md 69845a85 | RESULT.md ddc25d70 | 87/20/0; AUC 0.41 < 0.70 | NEGATIVE | CF + RT pre-reads; not recorded |
| XFER-VAL-1 | SYNTH-B | xfer_val1/RULE.md a3fad92c | RESULT.md 370f5266 | 103/16/0 (bar "!" <= 15); shuffled control 104/16/0 | FAIL; the transfer adds nothing | CF |
| GT-LOCK-1 | SYNTH-B | gt_lock1/RULE.md 5104ce5f | RESULT.md ce1705ca | design 105/17/0 | undecidable; FINAL pass kept unspent | not recorded |
| SCOUT-IMPL-1 | SYNTH-B | scout_impl1/RULE.md 5f143681 | RESULT.md c3f2c968 | 107/21/0 and 109/21/0 | both arms FAIL | not recorded |
| ASTRA-MASK-1 | Baselines | astra_mask1/RULE.md a5c165b5 | REPORT.md 26fde804 | mask 97/22/0, control 86/22/0, 0 "!" removed | REFUTED | CF |
| ASTRA-CEIL-1 (oracle, report-only) | Baselines | astra_ceil1/RULE.md 8a1045bf | REPORT.md 1fe9b619 | 20/22 "!" removable; min TP loss 0 for k = 1..6 | REFUTED as worded; oracle freedom | CF arithmetic |
| ASTRA-CEIL-1b (calibration) | Baselines | astra_ceil1b/RULE.md 5b50ab4b | REPORT.md 2ae812cf | pseudo-FP draws also lose 0 (p0 0.995 pooled, 0.94 cell-matched) | no "!"-specific signal shown | CF |
| ASTRA-REPAIR-1 | Baselines | astra_repair1/RULE.md f8245ad0 | REPORT.md 560b5454 | 107/22/0, 0 "!" removed; control 95/22/0 | REFUTED | CF |
| SCOUT-FLIP-1 | SYNTH-B | scout_flip1/RULE.md feedddef | RESULT.md 7915e6d5 | union of 10,007 legal swaps 130/58/8 | FAIL | not recorded |
| LEN-DIR-1 | Baselines | len_dir1/RULE.md db1876e4 | REPORT.md 292ceadd | LOWER 104/19/0; ALL 40/12/0 | REFUTED | CF + RT |
| REL-1 | Baselines | none | rel1/COUNTS.md a6d1ca4f | 0 vetoes of 131 | NOT EXERCISED (vacuous) | CF light |
| PAIR-DELTA-1 | Baselines | none | pair_delta1/COUNTS.md 6456773c | 3 TP-cell "!" fire, need 6 | NOT EXERCISED | CF light |
| UNION-1 (diagnostic) | Baselines | none | union1/UNION1_RESULT.json 476b8061 | union 102/18/0; XOR 103/20/0 | no Boolean passes | not recorded |
| SCOUT-SEQ-1 | SYNTH-B | scout_seq1/RULE.md 6e2c2b71 | RESULT.md a5bcea32 | 104/21/0 and 101/21/0 | FAIL | not recorded |
| FLIP-VOTE-1 | SYNTH-B | flip_vote1/RULE.md 40bd4c28 | RESULT.md b08408d4 | 111/25/0 | FAIL | not recorded |
| SCOUT-POS-1 | SYNTH-B | scout_pos1/RULE.md b9f669e9 | RESULT.md 337a9da0 | offset arm 0 flagged; second arm 85/17/0 | FAIL | not recorded |
| SCOUT-JEP-1 | SYNTH-B | scout_jep1/RULE.md 4efd829c | RESULT.md 5cbe86ce | 1 of 8 needed | INSUFFICIENT COVERAGE | not recorded |
| SCOUT-NEM-1 | SYNTH-B | scout_nem1/RULE.md 211fd34a | RESULT.md e77b1eab | 2 of 8 | INSUFFICIENT COVERAGE | not recorded |
| SCOUT-PREV-1 | SYNTH-B | scout_prev1/RULE.md 9e9b1a17 | RESULT.md b8f126aa | 1 of 8 | INSUFFICIENT COVERAGE | not recorded |
| SCOUT-MASK-1 | SYNTH-B | scout_mask1/RULE.md cc7680cf | RESULT.md 63a63506 | 2 of 8; descriptive 110/23/0 | NOT EXERCISED | CF + RT |
| SCOUT-VS-1 | SYNTH-B | scout_vs1/RULE.md 81a60bac | RESULT.md 8a8ac606 | 2 REJECT, need 6; descriptive 108/21/0 | NOT EXERCISED | CF + RT |
| SCOUT-HORN-1 | SYNTH-B | scout_horn1/RULE.md d2d45f7c | RESULT.md 6a3af349 | 0 flags of 131 | NOT EXERCISED | CF + RT |
| TERNARY-1 | Baselines | none | ternary1/OPPORTUNITY.md f5484f87 | opportunity 5 < 6 | NOT EXERCISED | RT |
| DFA-1 | SYNTH-B | dfa1/RULE.md 516fdd4d | RESULT.md 3fca1227 | 3 flags, need 6; 107/21/0 | NOT EXERCISED | CF + RT |
| SUBST-1 | SYNTH-B | none | subst1/RESULT.md 097a8f4f | 0 of 65 pool rows | NOT EXERCISED | CF + RT |
| XPARSE-1 | SYNTH-B | none | xparse1/RESULT.md c5294de9 | rescue set 7 < 8 | NOT EXERCISED | CF + RT |
| COMBO-CEIL-1 | SYNTH-B | none | combo_ceil1/RESULT.md 33735783 | best combination of 6 rescue bits: ceiling 7 < 8 | bits retired | CF + RT |
| ORDER-1 | Baselines | none | order1/STOP.md 6a1cb09c | opportunity 12, 0 label-free vetoes | NOT EXERCISED | CF + RT |
| MAXPLUS-1 | Baselines | none | maxplus1/STOP.md ded4cd9e | opportunity 8, 0 vetoes | NOT EXERCISED | CF + RT |
| GAP-1 | SYNTH-B | gap1/RULE.md e6a39720 | RESULT.md 15eb9924 | 115/31/3 (bar 117/22/0); rescues at chance | FAIL | CF + RT |
| PCOST-1 | Baselines | pcost1/RULE.md b8a95c79 | REPORT.md 0dd430e5 | 106/19/0 (3 TP + 3 TP-cell "!" vetoed) | FAIL (P2, P4) | CF + RT |
| SPARSE-1 | Baselines | none | sparse1/STOP.md 09ce61dc | veto set identical to PCOST-1's (6/6) | FAIL by identity, no run | CF + RT |
| LCS-1 | SYNTH-B | lcs1/RULE.md ecbf36ea | RESULT.md 9a01625c | union with PCOST-1 103/19/0 (3 new vetoes, all TP) | FAIL | CF + RT |
| OCC-1 | SYNTH-B | none | occ1/RESULT.md ef308d2e | 0 vetoes | NOT EXERCISED | CF + RT |
| OCT-1 | Baselines | none | oct1/STOP.md 3ccc2b9d | 29 new vetoes > 21 (too broad) | NOT EXERCISED | CF + RT |
| ENV-1 | Baselines | none | env1/STOP.md 570929cb | 0 of 29 survive | NOT EXERCISED | CF + RT |
| LT-1 | SYNTH-B | lt1/RULE.md f54becb4 | RESULT.md 0bc30561 | 120/30/0 (11 TP / 8 "!" = null) | FAIL | CF + RT |

## 4. Diagnostics on fable-b0 (20 to 21 Dec)

| id | owner | rule | result | finding | re-derived |
|---|---|---|---|---|---|
| NEARMISS-CURVE-1 | SYNTH-B | nearmiss_curve1/RULE.md 4a59b0c9 | RESULT.md db9078be | more training groups per family: max TP 20 -> 109, "!" FP 18 -> 22; recall < 0.90 in all 15 | CF + RT |
| NEARMISS-CURVE-2 | SYNTH-B | nearmiss_curve2/RULE.md 5dede499 | RESULT.md 318cddd7 | at matched TP, "!" FP roughly halves with more groups at low recall, flat at high recall; best 118/189 | CF + RT |
| RECALL-GAP-1 | SYNTH-B | recall_gap1/RULE.md 2052db81 | RESULT.md 75020fc4 | 80 misses: value slot 28, structural 32 (tlv 24), length 3, combinations 17, abstain 0 | RT |
| STRUCT-RECALL-1 | SYNTH-B | step2/SELECTION.md 4fd35fe5 | RESULT.md 7d0c19d8 | all 7 support-gated variants worse (best 107/33/0) | CF + RT |
| VALUE-2 (R1) | SYNTH-B | none | value2/RESULT.md b727e88c | 723/761 value atoms closed under Good-Turing support; guarded widening reaches at most 19 held-out rows of any label | STOP at step 1; CF + RT |
| TLV-NEST-1 (R2) | Synthesis | structure/tlv_nest1/RULE.md 17ee8e8a | RESULT.md b3eed749 | 24/26 tlv misses are fitted value sets, 0 involve nesting; HULL post-build 118/26/0 (design, SELECTED-ON) | not recorded |
| JOINT-1 (R3, oracle) | M1 | phase2/joint1/RULE.md b1472dde | RESULT.md 67fa11d7 | oracle ceilings O-COMBO 131/50/6, O-CD 184/83/8, O-CDW 184/70/4 | CF + RT |
| HULL-NL | Synthesis | none | structure/hull_nl/NOTE.md f9a8aef1 | single value-set hull arms +2 and +1 TP; judged very unlikely to reach 117 TP from 3 families | NOT VIABLE, no run; not re-derived (CF supplied the wording) |
| DATA3-COVER | Synthesis | none | structure/data3_cover/RESULT.md f8e20563 | 11/22 "!" FP rows are within 1 to 3 mutation operators of a valid row | CF re-summed (not re-run) |
| POWER-2 / T_f | Baselines | n/a | phase2/power2/POWER2.md 61f3e654, T_F.md 92271091 | T_f = 29 positive groups per family (all hit, LCB 0.90); "!" side needs 5,944 seed groups, which is unreachable | CF re-derived 29 and 5,944 by hand; POWER2 n80 and counts not re-derived |

## 5. More dev data (21 Dec)

| id | owner | rule | result | numbers | verdict | re-derived |
|---|---|---|---|---|---|---|
| DATA-2 (third-party implementations on loopback) | Prereg + KH | phase2/data2/RULE.md 6667607e (rev 7), D3 pin MEMORISE_NN_PIN.md d284f03d | KH STEP0_COUNTS (released counts, seq 152-160) | step 0: 64 flows, 32 new groups before D3; pooled MEMORISE-NN 25/32 = 0.78 > 0.50 | STOPPED: "not independent by D3", 0 new groups, no bulk generation | CF + RT OK on the pin; KH computed D3 once; CF re-summed STEP0_COUNTS (32 groups, 25 hits, 0.78); the hits are KH-attested |
| DATA-3 / XFER-2 (transferred mutant "!" prior) | Prereg + KH + SYNTH-B | phase2/data3/RULE.md 77172062 (rev 3.3); arm synth_b/xfer2/RULE.md cf27e319 | synth_b/xfer2/RESULT.md 0b279b49; KH counts DATA3_COUNTS.md 9b04d99d | 756 mutants: 167 kept-"!", 153 kept-valid; inner AUC 0.586 / 0.577 < 0.70 | NOT EXERCISED (S0 stop); FINAL pass unspent | CF tier-2 + RT OK before the run. CF re-summed the per-fold S0 means (0.586, 0.577), S-shift and the 756/167/153 class counts from the files; the count was not re-run (veto count 7 is SYNTH-B's) |

## 6. Earlier in the period (16 to 18 Dec, all 22 families, before the split)

| id | owner | rule | result | numbers | verdict |
|---|---|---|---|---|---|
| ASTRA-Q1 (bounded OR split) | SYNTH-B | synth_b/astra_q1/RULE.md c3a52fcc | RESULT.md f6ab1e8c | 60/23/1 of 266 (stack C 171/163/46) | precision up, recall down; 0/22 at the dev bar |
| BANG-2 (value-novelty filter) | SYNTH-B | bang2/RULE.md 75c00958 | RESULT.md de7ef8ee | V2 114/81/7 vs stack C 171/163/46 | novelty can't separate unseen-valid from invalid |
| LC-1-DEV (learning curve) | Loop | phase2/lc1/RUN_RULE_DEV.md d42b2a2a | RESULT_DEV.md 0cb9196f | 5 families, held-out recall in rows n = 5/10/15: 18-21 / 26-40 / 34-44 of 133 | no steady rise; abstention limits 3 families |
| PRIOR-0-DEV | M1 | phase2/prior0_dev/RUN_RULE.md fb14adb7 | RESULT.md ce219dc8 | B0 = PRIOR-0: 40/198 groups; 0/480 thetas qualify | no effect; B0 abstains in 82/110 cells |
| LOOSE-1 | M1 | phase2/loose1/RULE.md 4db967be | RESULT.md 739d63ac | k = 0/1/2/4: TP groups 40/56/66/76 of 198; all-"!" FP 3/16/29/43 | no k recommended |
| SEP-1 | Synthesis | structure/sep1/SEP1_RULE.md 279a7569 | RESULT.md da1cfcf2 | sub-records +8/399 recall, adds FP | abstention confirmed in 2 families, refuted in 1 |
| SEP-2 | Synthesis | none | structure/sep2/NOTE.md b31d305c | 0/22 checksums; relations near chance | not run |

Re-derivation for section 6 is not recorded here. The CF did tier-1 reads of the rules before the runs.

## 7. What the period shows (dev only)

- No method passed. The binding limits are recall on these small families (recall < 0.90 in every family under every
  tested arm) and near-miss "!" rows that share every learned atom with valid rows.
- Selection, vetoes, rescues, transferred priors and more third-party data all failed or could not be exercised.
- SYNTH-B's single SEL-FINAL pass is still unspent (ledger synth_b/SEL_FINAL_LEDGER.md 129d4dad). Synthesis spent its pass
  on SEL-B.
