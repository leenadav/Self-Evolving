# A6′.1 draft, revision 4: a reference set for s_lo, α split four ways, replacement rule, order of operations (Sonnet 1, 2026-11-28)

**Status: DRAFT amendment text for Lee's signature (D-050). Not signed, not in force. Supersedes `A6_PRIME_1_DRAFT_REV3.md` §2 to §3; rev 3 stays as the record.** The falsifier's review of rev 3 (`falsification/A6_PRIME_1_REV3_FALSIFIER_REVIEW.md`, PR #85) accepted ASM-3 and asked for the edits below; the PI's relays fixed them (the four-way split and the D-051 ruling on N_dec). The cap m₀\* stays a choice for Lee. Labels: **[M]** measured by others, **[T]** derived, **[G]** guess.

## 1. What changes from rev 3
1. **s_lo was circular.** A placement test calibrated on relations it found detects them by construction. s_lo is now the sensitivity of a **named test against a reference set the test did not produce**.
2. **Separate one-sided 95 % limits do not give a joint 95 %** (about 80 % for four, by a union bound). α is split four ways (PI decision): **1.25 % per limit** (q_dec,up, s_lo, μ_pl,up, q_c,up), each a 98.75 % limit, joint 95 %.
3. **Undecidable designs** now have a rule (replacement by hash rank, with a cap).
4. **N_dec inside N_flow (PI D-051, from the falsifier's overlap check #85):** only 71 of 150 UDP and 104 of 206 TCP R-5 names match registry v3.1. N_dec now counts **only designs that are in N_flow after the same collapse**: UDP **71**, TCP **104** (c_obs = 0 in both subsets, since it is 0 overall). The table is recomputed.
5. **Order fixed:** placement first, merge list second. Lineage is decided by the specification family.

## 2. DRAFT amendment text A6′.1 (rev 4) for Lee's signature
> **A6′.1 (Tier 0; amends §1.2(i) and the N_reg row of §4 of A6′; replaces the floor of 2,000).** ASM-3, the mixture, the condition ŝ_up ≤ T-S/M, M ≥ 3 declared before μ_pl,up, q_c,up and the lab null are read, and the label ESTIMATED are **as in rev 3 §2**, except for the points below, which replace the rev 3 text on the same points.
> **(1a) s_lo.** s_lo is the lower **98.75 %** limit of the sensitivity of **a named placement test** at the rule's placement and width, measured against a **reference set that the test did not produce**. Admissible references: (i) both-direction capture comparison at the placement, as reference for the **source** test; (ii) the specification reading, as reference for the **capture** test; (iii) about 30 hash-chosen designs whose echo the falsifier reads from the specification, independent of both tests. The label prints the test name, the reference's source and its size. Relations the extractor found, and recall, are not references. If the reference has fewer than 30 designs the limit is computed on what exists and printed; if it has none, s_lo is not evaluable.
> **(1b) Joint level.** q_dec,up, s_lo, μ_pl,up **and q_c,up** are each taken at **98.75 %** (α = 1.25 % each), so that ŝ_up holds jointly at 95 % by the union bound. The label prints each limit's level. (If a rule has no constants, q_c,up = 1 and its α is returned to the other three: 1.67 % each.)
> **(1c) Undecidable designs.** A design in the μ_pl,up sample or the s_lo reference is *undecidable* if it has no both-direction capture and its specification cannot be read to a yes or no at the rule's placement and width in the time the falsifier fixes in advance. The rule is fixed **before the draw**: an undecidable design is replaced by the **next design in hash rank**, and the **share replaced is printed**. **If more than 20 % of the sample is replaced the stratum is reported "not evaluable" and no label is issued.** (An undecidable design is never silently dropped and never counted clean.)
> **(3b) N_dec inside N_flow (D-051).** N_dec counts only designs that are in N_flow **after the same collapse**. A design that is in R-5 (or has a capture or a primary-source reading) but is missing from N_flow is added to N_flow **only through a registry v3.2 amendment, preregistered by the registry's author**; until then it is outside both N_flow and N_dec.
> **(4) Order of operations.** (i) The rule's placement and width are fixed and recorded; (ii) only then is the collapse and the hand-reviewed merge list applied, so the merge cannot be tuned to move c. **Lineage** for a merge is decided by the **specification family**, and the report says so. The three counts and the largest-q rule of rev 3 (4) stay.

## 3. Provisional margins at the new level [T, provisional]
Each entry is the **largest q_c,up a rule may have** (1.00 = a constant-free rule passes) with T-S/M = 10⁻³/3. Limits at 98.75 %: q_dec,up = 5.99·10⁻² (UDP, N_dec = 71, c = 0) and 4.13·10⁻² (TCP, N_dec = 104); N_und = 449 (UDP) and 381 (TCP); μ_pl,up = 7.2·10⁻² for 59 clean, 1.45·10⁻² for 300 clean; s_lo = 0.86 for 30 of 30 detected. The entries are the largest q_c,up limit (at 98.75 %) a rule may have. N_flow as rev 3: UDP 520, TCP 485.
| Stratum | s_lo, μ_pl,up | q_flow,up | m₀\* = 10⁻² | 3·10⁻² | 5·10⁻² |
|---|---|---|---|---|---|
| UDP | 0.45 (presence-level), 59 clean | 8.0·10⁻² | 0.42 | **0.14** | 0.08 |
| UDP | 0.86 (30 of 30), 59 clean | 7.1·10⁻² | 0.47 | **0.16** | 0.09 |
| UDP | 0.86, 300 clean | 2.2·10⁻² | 1.00 | 0.51 | 0.30 |
| UDP | 1.0, 0 (idealised) | 8.2·10⁻³ | 1.00 | 1.00 | 0.82 |
| TCP | 0.45, 59 clean | 7.6·10⁻² | 0.44 | **0.15** | 0.09 |
| TCP | 0.86, 59 clean | 6.7·10⁻² | 0.50 | **0.17** | 0.10 |
| TCP | 0.86, 300 clean | 2.2·10⁻² | 1.00 | 0.51 | 0.31 |
**Reading.** The margins shrink by about a quarter to a third against rev 3 (UDP 0.23 becomes 0.14 to 0.16 at 3·10⁻²; the smaller decided set is the larger part of the loss), as the falsifier predicted. The consequences stand: the gate is dominated by the undecided designs; a constant-free rule fails at 3·10⁻² unless μ_pl,up is near 1 % (about 300 clean at the placement); a rule with constants needs q_c,up of roughly 0.14 to 0.17 (about 2.6 to 2.8 bits) at the recommended cap. The s_lo = 0.86 row is **hypothetical**: it assumes a clean 30 of 30 on an independent reference that does not yet exist. Everything stays provisional.

## 4. Unchanged and open
- **m₀\*:** the text still carries it as an assumption with the estimate and interval beside it; 3·10⁻² is a recommendation for Lee, not part of the text. M = 3 stays declared post hoc (rev 3 §5); the falsifier would not go lower.
- **N_dec inside N_flow:** settled by D-051 (point (3b)); N_dec is 71 and 104. Deciding more designs inside N_flow (captures or spec readings of the other 449 and 381) is the route to a larger N_dec, and it moves the gate far less than a larger clean μ_pl,up sample.
- **q_c,up and E1 and E2 constant sets:** not yet measured on the lab pool.

## 5. One point for the falsifier
**The s_lo reference may be small.** The falsifier expects fewer than 27 qualifying designs. At 20 of 20 the 98.75 % limit is 0.80, at 10 of 10 about 0.65; any miss lowers it quickly (the table rows scale as q_dec,up / s_lo). That is stated, not hidden.

## 6. Ask
**To Lee (via the PI's card):** sign or change the text, and **choose m₀\***. I do not sign it.
