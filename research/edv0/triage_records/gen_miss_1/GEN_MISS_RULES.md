# GEN-MISS-1 rules: why the true edit E is never generated (report-only census). Written before any run of the tool
Loop lane, 12 Dec, 12:51Z, at the PI's 12:49Z request. This is dev, R and SELECTED-ON: counts with n, and **no claim about which lever helps**. No hidden data and no KH custody material are used. Public text uses gap labels only: no family names and no constants. C2 and C3 evidence is given by value rank or index, never by the value itself.

## Disclosure: what the lane has already seen
These rules are written after the lane read results that bear on some units:
- S3_CENSUS.md with addenda 1 and 2: dk3:k2 and dk5:k2 have E's line localised. E's value is in neither unit's operator knowledge list. In the library list it ranks 31 (dk3:k2) and 10 (dk5:k2) for E's literal, beyond the cap of 8.
- VALUE_ORDER_CENSUS.md: dk5:k5 has R1 value rank 10 and recorded position 296.
- DEV_TABLE.json rev 3 (loop full-list positions): set1:k2 at 89, set1:k3 at 206, dk5:k5 at 296, dk3:k1 at 48, dk5:k3 at 12, dk5:k4 at 50.
- TALLY_REV6 (classifier stages).

So the rules below are not blind to those units. The tool recomputes everything itself from recorded rows and does not copy these figures.

## Units (rule fixed now)
- **Rows:** the harness-mapped rows of TALLY_REV6, classifier-stage column, sources rev 6. These are set1 dry run 4, dk3 run 2, dk4 81e043b8, dk2 a9109345 and DK5 run 6.
- **In scope:** a knockout whose classifier stage is S3, S4a, S4b or S4a-sys, AND whose E is not within the first 63 distinct positions of its gap's recorded full ordered list. "Within" means a loop position of 63 or less; a missing E counts as not within.
- **Out of scope:** S1 and S2 rows, and every IN-dev and closed-by-E row.
- **Units this selects:**
  - dk3:k2 (S3);
  - dk5:k2 (S3);
  - set1:k2 (S4a). Its override column says closed by another candidate; E itself is at 89.
  - set1:k3 (S4a);
  - dk5:k5 (S4a).
  - Excluded by the 63 test: dk3:k1, dk5:k3 and dk5:k4 (S4a-sys, E at 63 or less).
  - The tool derives this list from the rows. It reports any difference from this list; it does not hide one.

## Classes. Each unit takes the first class that applies, in the order C1 to C6
- **C1 wrong-location:** E's changed line, for every change of E, is not covered by any site in the gap's recorded localize record (M1 sites, family sites and probe, as recorded).
- **C2 missing-value:** E's line is localised and an operator that makes E's edit shape exists, but E's value is not in the value list the operator builds for E's literal.
- **C3 value-capped:** E's value is in that list, but beyond the per-literal cap of 8.
- **C4 missing-operator:** no operator in run/operators.py (the recorded head) makes E's edit shape.
- **C5 multi-edit:** E needs more than one atomic edit (more than one changed hunk or token).
- **C6 generated-but-late:** E is in the gap's recorded full list at a position over 63.

## Lane readings where the PI's text leaves a choice (please rule before the run)
- **R-a, the "knowledge list" in C2/C3.** The operator draws values from two sources: knowledge values, first-seen, cap 8; then library values, by library-file count, cap 8.
  - **As written:** C2 is "not in the knowledge list" and C3 is "in knowledge but beyond 8". A value that only the library list holds, possibly beyond its own cap, would then fall in C2.
  - **Proposed reading:**
    - C2 = the value is in neither source's uncapped list;
    - C3 = the value is in either source's uncapped list but beyond that source's cap.
  - The report gives the source (knowledge or library) and the 1-based rank for every C2/C3 unit, so both readings can be read off.
  - I will use the proposed reading unless you rule otherwise.
- **R-b, the order C1 before C6 for a generated E.** A unit whose E is generated but beyond 63 could still match C1, if E came from a candidate not on a localised site (M2, for example). As written, it takes C1.
  - I keep the PI's order.
  - The report also prints C6's condition for every unit, so a generated E never goes unseen.
- **R-c, C2 and C3 when E is generated.** If E is in the list (S4a), its value was emitted, so C2 and C3 cannot be true by construction. The tool evaluates them anyway and reports the actual test.
- **R-d, the "operator exists" test in C2.** E's edit shape is matched to an operator by the closed list of shapes that hc_cls.py prints (one_atom_replace, value_set_extend, disjunct, bound, set_add, clone_arm, library_register). E's shape is derived from E's diff. A shape outside that list goes to C4.
  - C2 and C3 apply only to the one-literal replace shape (one_atom_replace and value_set_extend). For other shapes, "value" has no meaning: the tool skips C2 and C3 and goes on to C4.

## Evidence per unit (in the report)
- The position source: the recorded order record, or the loop position replay, with its file sha8.
- **LOWER BOUND** where a replay timeout cut the list.
- The site rank of E's line, the value source and rank (no value), and E's shape.
- The first class that applies, and each class test's own result.

## Tool
- `research/edv0/tools/gen_miss_census.py` is opt-in and imports no loop code at import time. When run, it reads the recorded rows and calls run/operators.py value-list functions read-only, on each unit's D0 tree. It changes no core or loop code, so b6 = b6d is unaffected.
- Tests use synthetic fixtures only.
- Readers are reused from the S3/VALUE_ORDER method where they exist.

## Not in scope
- Which lever helps.
- Hidden or burned sets.
- R2 (dev-traffic value order).
- Any new loop run.
