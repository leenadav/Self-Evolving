# LOC_SELECTION_RULE c2586edf: application result (12 Dec 2026)

CF wording (12:39Z), verbatim:

> No LOC widening rule passes LOC_SELECTION_RULE c2586edf on the dev table (n 11) plus the key holder's counts-only table on 16 burned gaps (n 27 combined; 7 of 27 not determined, 6 of them hidden with no list built). Net is 0 / −1 / −1 / 0 / −2 for W1 / W2-10 / W2-30 / W2-60 / W3 (−3 for W3 if dk3:k1 is read by the loop's actual walk instead of M1's distinct position). So there is no LOC lever per the rule. Dev, R, SELECTED-ON, counts with n; the hidden counts are attested by the key holder, not verified.

## Files (copies of the PI's application outputs; tool `research/edv0/tools/loc_rule_apply.py`, #437)
- `out1_dev.txt`: dev table only (n 11).
- `out2_walk.txt`: dev table, walk reading (dk3:k1 W3 read by the loop's walk; `walk_copy.py`).
- `out3_kh.txt`: key holder's counts-only table only (n 16), after `adapt_kh.py`.
- `out4_combined.txt`: dev plus key holder (n 27).
- `out5_combined_walk.txt`: combined, walk reading.
- `adapt_kh.py`: the CF-allowed mechanical adapter (source labels only).
- `walk_copy.py`: the CF-ruled walk-reading copy (one cell changed).

The input tables (the dev table and the key holder's table) and their site keys stay out of the repository: counts only. The dev table was checked by the CF before the application (rev 3); the application was checked by the CF by hand.
