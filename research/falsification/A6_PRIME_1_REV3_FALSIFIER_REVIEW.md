# A6′.1 rev 3: falsifier review

Reviewed: `research/theory/A6_PRIME_1_DRAFT_REV3.md` at head 39538ed of PR #66. No contract check applied. Figures are ESTIMATED, not measured false-positive rates. I did not sign or approve anything; signing is Lee's.

## Verdict
Rev 3 fixes the two blockers of my rev 2 review (m₀ is now a signed assumption, and the correction is split by population) and I accept ASM-3 as the way to carry m₀. **It can go to Lee after two edits to the text (items 1 and 2) and one measurement plan (item 3).** The rest are notes.

## 1. The calibration set for s_lo is circular as written (edit needed)
The text draws the calibration set "from the source-resolved relations (not from recall)". Those relations are the ones the extractor found; a placement test evaluated on relations it found detects them by construction, so s_lo would come out at or near 1 (the draft's "27 clean detections give 0.90" assumes exactly that). Sensitivity needs ground truth that does not come from the test being calibrated. Usable references, each with a cost:
- a both-direction capture comparison at the placement (R-5 / lab) as reference for the **source** test, and the spec reading as reference for the **capture** test; each calibrates the other, and the label says which test s_lo belongs to;
- a hash-chosen set of designs whose echo I read from the specification myself, independent of both tests.
Please write the amendment so that **s_lo is the sensitivity of a named test against a reference set that the test did not produce**, and print the reference's source. 27 is enough only if they come from such a reference; I cannot say 27 is enough as drafted, and I expect fewer than 27 qualify.

## 2. Three one-sided 95 % limits do not make a 95 % bound (edit needed)
q_flow,up adds terms from q_dec,up, s_lo and μ_pl,up, each a one-sided 95 % limit from a different sample. Their combination holds jointly with about 85 % (three limits) by a union bound, not 95 %. Either allocate α across them (for example 1.67 % each, which gives each limit at 98.3 %) or state the label's confidence as "about 85 %". I recommend the allocation and the printed per-limit level. This widens each limit a little (the rule-of-three 3/N becomes about 4.1/N at 98.3 %), so the margins in the draft's §3 table shrink by about a third for the c = 0 terms.

## 3. Measurability, term by term
| Term | Can I measure it? | Condition |
|---|---|---|
| q_dec,up, c_obs, N_dec | yes | decided designs and the collapse reading fixed first |
| μ_pl,up | yes, but see below | ≥ 59 undecided designs per stratum read at the rule's placement and width; each design needs a spec or a both-direction capture, and many undecided designs have neither |
| s_lo | not as drafted | see item 1 |
| q_c,up | yes | on the lab non-target pool; the lab's lineage count limits it (A6 evaluability) |
| m₀\* | n/a (assumption) | printed estimate and bootstrap interval are mine to report |
Note on μ_pl,up: "read against its specification or a capture at the rule's placement and width" needs a **defined test per design** that I can run to a yes or no; for an undecided design with no capture and a spec I cannot read in reasonable time, the entry is "undecidable" and the text has no category for it. Please add: **undecidable designs are counted as hits** (upper-bound reading) or are replaced by the next hash-ranked design, with the rule fixed before the draw. I prefer replacement with a stated cap on the share replaced (above 20 % the stratum is reported as not evaluable).

## 4. Collapse rule and the reviewed merge list
Well-defined enough for me to check: I review merges for every design that shares the rule's placement and for 59 hash-chosen others per stratum and report three counts. Two additions: (a) fix the **order**: the rule's placement is chosen first, the merge list second, so that the merge cannot be tuned to move c; (b) the merge criterion "share the placement and a lineage" should say how lineage is decided (the implementation or the specification); I will use the specification family and say so.

## 5. Other points
- **N_dec inside N_flow:** I have not checked that R-5's 313 protocols all fall inside the registry's 520 UDP and 485 TCP designs. A design with a capture and no registered port is decided but not flow-capable under this definition; I would treat it as outside N_flow and drop it from N_dec. I can do the overlap once the registry's design list per stratum is shared with me.
- **The provisional table:** it uses s_lo = 0.45, which is presence-level on recalled echoes and not at a placement; the arithmetic of the c = 0 rows reproduces (UDP: 6.6 + 18.8 = 25.4 over 520 gives 4.9·10⁻²), but under item 2 every row is about a third tighter. Keep it marked provisional.
- **m₀\* = 3·10⁻²:** a reasonable cap to put to Lee; the estimate I can support from 179 clusters is of that order or lower, and the amendment correctly says it is not a bound. The table shows that at 3·10⁻² a constant-free rule fails; that is a real consequence for Lee to see, not a defect of the text.
- **M = 3** is declared post hoc in the text; I accept the declaration. I would not go below it.
- **K-E12a/b** wording is fine.

## 6. What I will do on request
Check the overlap, build the reference set for s_lo (about 30 designs by my own spec reading, hash-chosen), run μ_pl,up with the replacement rule, review the merge list. None of this is started.
