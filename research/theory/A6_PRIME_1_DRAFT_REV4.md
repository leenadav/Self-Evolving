# A6′.1 draft, revision 4: a reference set for s_lo, α split three ways, replacement rule, order of operations (Sonnet 1, 2026-11-28)

**Status: DRAFT amendment text for Lee's signature (D-050). Not signed, not in force. Supersedes `A6_PRIME_1_DRAFT_REV3.md` §2 to §3; rev 3 stays as the record.** The falsifier's review of rev 3 (`falsification/A6_PRIME_1_REV3_FALSIFIER_REVIEW.md`, PR #85) accepted ASM-3 and asked for the edits below; the PI's relay fixed them. The cap m₀\* stays a choice for Lee. Labels: **[M]** measured by others, **[T]** derived, **[G]** guess.

## 1. What changes from rev 3
1. **s_lo was circular.** A placement test calibrated on relations it found detects them by construction. s_lo is now the sensitivity of a **named test against a reference set the test did not produce**.
2. **Three one-sided 95 % limits do not give a joint 95 %** (about 85 % by a union bound). α is split: **1.67 % per limit** (q_dec,up, s_lo, μ_pl,up), each a 98.33 % limit, joint 95 %.
3. **Undecidable designs** now have a rule (replacement by hash rank, with a cap).
4. **Order fixed:** placement first, merge list second. Lineage is decided by the specification family.

## 2. DRAFT amendment text A6′.1 (rev 4) for Lee's signature
> **A6′.1 (Tier 0; amends §1.2(i) and the N_reg row of §4 of A6′; replaces the floor of 2,000).** ASM-3, the mixture, the condition ŝ_up ≤ T-S/M, M ≥ 3 declared before μ_pl,up, q_c,up and the lab null are read, and the label ESTIMATED are **as in rev 3 §2**, except for the points below, which replace the rev 3 text on the same points.
> **(1a) s_lo.** s_lo is the lower **98.33 %** limit of the sensitivity of **a named placement test** at the rule's placement and width, measured against a **reference set that the test did not produce**. Admissible references: (i) both-direction capture comparison at the placement, as reference for the **source** test; (ii) the specification reading, as reference for the **capture** test; (iii) about 30 hash-chosen designs whose echo the falsifier reads from the specification, independent of both tests. The label prints the test name, the reference's source and its size. Relations the extractor found, and recall, are not references. If the reference has fewer than 30 designs the limit is computed on what exists and printed; if it has none, s_lo is not evaluable.
> **(1b) Joint level.** q_dec,up, s_lo and μ_pl,up are each taken at **98.33 %** (α = 1.67 % each), so that q_flow,up holds jointly at 95 % by the union bound. The label prints each limit's level. **q_c,up** is a separate 95 % limit and is printed with its own level; it is not inside the joint statement (see §5).
> **(1c) Undecidable designs.** A design in the μ_pl,up sample or the s_lo reference is *undecidable* if it has no both-direction capture and its specification cannot be read to a yes or no at the rule's placement and width in the time the falsifier fixes in advance. The rule is fixed **before the draw**: an undecidable design is replaced by the **next design in hash rank**, and the **share replaced is printed**. **If more than 20 % of the sample is replaced the stratum is reported "not evaluable" and no label is issued.** (An undecidable design is never silently dropped and never counted clean.)
> **(4) Order of operations.** (i) The rule's placement and width are fixed and recorded; (ii) only then is the collapse and the hand-reviewed merge list applied, so the merge cannot be tuned to move c. **Lineage** for a merge is decided by the **specification family**, and the report says so. The three counts and the largest-q rule of rev 3 (4) stay.

## 3. Provisional margins at the new level [T, provisional]
Each entry is the **largest q_c,up a rule may have** (1.00 = a constant-free rule passes) with T-S/M = 10⁻³/3. Limits at 98.33 %: q_dec,up = 2.68·10⁻² (UDP, N_dec = 151, c = 0) and 1.98·10⁻² (TCP, 205); μ_pl,up = 6.7·10⁻² for 59 clean, 1.36·10⁻² for 300 clean; s_lo = 0.87 for 30 of 30 detected, 0.86 for 27 of 27. N_flow as rev 3: UDP 520, TCP 485.
| Stratum | s_lo, μ_pl,up | q_flow,up | m₀\* = 10⁻² | 3·10⁻² | 5·10⁻² |
|---|---|---|---|---|---|
| UDP | 0.45 (presence-level), 59 clean | 6.5·10⁻² | 0.51 | **0.17** | 0.10 |
| UDP | 0.87 (30 of 30), 59 clean | 5.6·10⁻² | 0.59 | **0.20** | 0.12 |
| UDP | 0.87, 300 clean | 1.9·10⁻² | 1.00 | 0.60 | 0.36 |
| UDP | 1.0, 0 (idealised) | 7.8·10⁻³ | 1.00 | 1.00 | 0.86 |
| TCP | 0.45, 59 clean | 5.7·10⁻² | 0.58 | **0.19** | 0.12 |
| TCP | 0.87, 59 clean | 4.8·10⁻² | 0.69 | **0.23** | 0.14 |
| TCP | 0.87, 300 clean | 1.7·10⁻² | 1.00 | 0.64 | 0.38 |
**Reading.** The margins shrink by about a quarter to a third against rev 3 (UDP 0.23 becomes 0.17 to 0.20 at 3·10⁻²), as the falsifier predicted. The consequences stand: the gate is dominated by the undecided designs; a constant-free rule fails at 3·10⁻² unless μ_pl,up is near 1 % (about 300 clean at the placement); a rule with constants needs q_c,up of roughly 0.17 to 0.23 (about 2.2 to 2.6 bits) at the recommended cap. The s_lo = 0.87 row is **hypothetical**: it assumes a clean 30 of 30 on an independent reference that does not yet exist. Everything stays provisional.

## 4. Unchanged and open
- **m₀\*:** the text still carries it as an assumption with the estimate and interval beside it; 3·10⁻² is a recommendation for Lee, not part of the text. M = 3 stays declared post hoc (rev 3 §5); the falsifier would not go lower.
- **N_dec inside N_flow:** I treat a design with a capture and no registered port as outside N_flow and drop it from N_dec (the falsifier's rule). The overlap check waits for the registry's design list per stratum.
- **q_c,up and E1 and E2 constant sets:** not yet measured on the lab pool.

## 5. Two points for the PI and the falsifier
1. **q_c,up is a fourth limit.** The PI's split covers three limits. If Lee wants the whole of ŝ_up at a joint 95 %, α goes four ways (1.25 % each); the cost is small (q_dec,up for UDP 2.68 % becomes 2.86 %, μ_pl,up at 59 clean 6.7 % becomes 7.2 %). I left it as printed separately; the label says so.
2. **The s_lo reference may be small.** The falsifier expects fewer than 27 qualifying designs. At 20 of 20 the 98.33 % limit is 0.81, at 10 of 10 about 0.66; any miss lowers it quickly (the table rows scale as q_dec,up / s_lo). That is stated, not hidden.

## 6. Ask
**To Lee (via the PI's card):** sign or change the text, and **choose m₀\***. I do not sign it.
