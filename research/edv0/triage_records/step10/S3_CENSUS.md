# S3 census (PI 01:37Z): report-only, recorded rows, no runs, no code changes. Dev, R. Gap labels only, no constants.
Units: MAIN S3 dk3:k2 (dk3 run 2, old head, gap g02) and dk5:k2 (DK5 run 6, gap g03); the S2 unit dk5:k6 (DK5 run 6, gap g05).
Method (lane scratch s3_census.py): E = the knockout's inverse on the loop's D0 file, as an adapter-format diff, id = "o" + sha256[:16];
looked up in the loop's recorded order for that gap. E's line checked against the loop's localize record (site list, in order).
Candidates at E's line: one-literal replacements on that line with the gap's recorded knowledge values (plus the literal's +-1),
matched by id against the recorded order, so this counts one_atom_replace candidates only. For dk3 the D0 file was rebuilt as
base e5c0f90 + the dk3 k2 patch (the other dk3 patch touches another file); the 13 id matches at E's line confirm it equals the loop's.

| unit | E's edit kind | E's line in the localised list | candidates in the gap's order (by template) | one_atom_replace candidates at E's line (order positions) | E in the order | E's value among the gap's recorded knowledge values |
|---|---|---|---|---|---|---|
| dk3:k2 (g02) | replace one constant in a comparison | yes, site rank 1 of 5 | 717 (one_atom_replace 568, disjunct 64, bound 44, set_add 16, clone_arm 16, value_set_extend 9) | 13 (positions 3 to 249) | no | no |
| dk5:k2 (g03) | replace one constant in a comparison | yes, site rank 3 of 8 (same file also at ranks 1, 2) | 2,232 (one_atom_replace 2,075, value_set_extend 116, disjunct 30, set_add 11) | 14 (positions 181 to 356, and 2,231) | no | yes |
| dk5:k6 (g05) | replace one constant in a comparison | NO: the file is site rank 1 of 6, but E's line is outside its range | 2,553 (one_atom_replace 2,081, value_set_extend 272, set_add 196, disjunct 2, bound 2) | 0 | no | yes |

Reading (counts only):
- All three need the generic edit kind the loop generates most (replace one compared constant), and for the two S3 units that
  operator does fire on E's own line (13 and 14 candidates there). The edit kind is not what is missing; the value is.
- dk3:k2: E's value is not among the gap's recorded knowledge values, so a knowledge-valued replace cannot produce it (a library
  value could only if it is among the operator's per-literal library values).
- dk5:k2: E's value IS among the recorded knowledge values, yet E is not generated. Likely mechanism, NOT verified:
  run/operators.py one_atom_replace tries at most max_values = 8 knowledge values (and 8 library values) per literal, so a value
  beyond the first 8 in the operator's value list is never emitted. I did not compute E's value's rank in that list.
- dk5:k6 is a localisation loss (S2): no candidate at E's line at all, because the line is outside the localised range in that file.
- n = 3 units from 2 sets, two heads. No lever named.

## Addendum 1 (PI 01:39Z): the max_values check on g03 (dk5:k2). Report-only; text above unchanged except as corrected here
Method: the loop's own functions (run/operators.py one_atom_replace, knowledge_values, library; run/edv0.py library_files) called
offline on DK5 run 6's D0 clone with g03's recorded knowledge records and localize sites; candidate ids matched to the recorded order.
Control: at cap 8 the regenerated one_atom_replace set contains all 2,075 one_atom_replace ids of the recorded order.
- CORRECTION to the table above: "E's value among the gap's recorded knowledge values" used every integer in g03's knowledge
  payloads (53). The operator's knowledge list is narrower: only payload "values" lists and candidate_value records, first-seen order
  -> 2 values for g03, and E's value is NOT one of them. For dk3:k2 the answer "no" is unchanged.
- Ordering rule for the operator's values per literal: knowledge values first (first-seen order over the gap's knowledge records),
  then library values: literal tokens of the editable tree ordered by the number of distinct library files containing them
  (Counter.most_common; ties by sorted insertion), restricted to tokens compatible with the literal; at most max_values = 8 from
  each source, skipping the current value and unformattable ones.
- E's value for E's literal: library source, rank 10 (after skips) of 839. So the cap of 8 is what excludes E. Without the cap
  (or with a cap of 10 or more) E is generated: verified by id in the regenerated set.
- Position against the budget (ESTIMATE, not exact): the final order sorts by family-site tier, then template rate x 1e6 +
  library frequency (descending; ties by generation order). Assuming equal template rates (the per-template history rate was not
  reproduced), E would sit at about position 390 with a cap of 10 (335 recorded candidates ahead + 54 new one-literal candidates
  ahead), and about 9,480 with no cap (9,144 new ahead). The budget allows 63 candidate checks per gap. Either way E stays far
  beyond the cap: lifting the cap alone would put E into the order but not within reach. Counts and ranks only.

## Addendum 2 (CF 01:39Z points 1-5; same method as addendum 1)
- Point 1 (dk5:k2): verified in addendum 1. E's value is library rank 10 for its literal, beyond the 8 cap. It is not in the
  operator's 2-value knowledge list. Uncapped generation contains E (by id). The cap is the cause of its absence from the order,
  but lifting it alone leaves E far beyond the budget (estimate ~390 / ~9,480 vs 63).
- Point 2 (dk3:k2, same check): the operator's knowledge list for g02 has 17 values, ALL acquired (D): 1 from traffic_field
  (the gap's own inputs) and 16 candidate_value records (source m2:traffic). The supplied (R) record in g02's knowledge is the label,
  which gives no values. E's value is not among the 17. In the library list (D0 tree: e5c0f90 + both dk3 patches) it is rank 31 for
  its literal, beyond the 8 cap. So dk3:k2 has the same mechanism as dk5:k2, deeper in the list.
- Point 3: any change to the operator (a larger per-literal cap or other value sources) would be a post-hoc search-space change
  motivated by dev misses. It needs a plan with predictions fixed first, SELECTED-ON labels and a fresh unit. A wider search meets
  tight bounds more often (the g01 finding: a tight one-constant replace at E's own token was admitted by the stub gate).
- Point 4: dk5:k6 (S2) is a localisation miss of the LOC census "same file, different range" mode: a second case of that mode
  (n = 2 with the earlier one, set1:k1 in LOC census step 6).
- Point 5: counts only; n = 3 units from 2 sets, two heads.
- Correction to point 4 (CF 01:43Z): set1:k1 and dk5:k6 are two cases of the census distance "same file" with DIFFERENT mechanisms,
  not one mode of n = 2. set1:k1: the changed line is a top-level declaration outside any function, so no function-shaped site can
  cover it. dk5:k6: the line is in a localised file but outside the site's line range (whether it is inside a function was not checked).
