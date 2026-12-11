# Fixed rules for the step 10 report-only censuses (PI, written 2026-12-09T17:24:52Z, before any result)
All dev, R, SELECTED-ON; counts with n, no rates; harm on other units reported FIRST; name-blind scan; no code change, no run.

## VALUE_ORDER_CENSUS (M1 lane) units dk3:k2, dk5:k2, set1:k3, dk5:k5
R1 current operator order (knowledge first-seen, then library by file count, cap 8 each)
R2 values observed in dev traffic at the input field the literal is compared against, by frequency (acquired, D)
R3 same-type literals in the same file first, then library
R4 R1 with no cap
Report per unit: E edit kind (non-constant = out of scope), E value rank and est. candidate position vs 63 under R1-R4.

## LOC_RANGE_CENSUS (Engineer) units dk5:k6, set1:k1 + all recorded past-S1 units for harm
W1 whole enclosing function; W2 +-N lines, N in {10,30,60}; W3 all top-level declarations of the file.
Report: E distance from localised range, covered y/n, added candidates, E est. position vs 63.

## WITHHELD_SIGNAL_CENSUS (Loop lane) the 14 withheld rows / 13 gaps
(a) crash/panic/timeout on D0 [D]; (b) D0 verdict differs from parent-ref on same input [R, supplied reference];
(c) adapter fields inconsistent with verdict [D]; (d) none.
Per gap: counts per category, which rows covered, whether any D-only signal reaches floor 8.
A signal using supplied labels/reference is NOT a withheld-arm result.
