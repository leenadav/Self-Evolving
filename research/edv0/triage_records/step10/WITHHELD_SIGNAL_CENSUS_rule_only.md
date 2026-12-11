# WITHHELD SIGNAL census (Loop lane, PI 9 Dec 17:24Z): rule, fixed BEFORE any count below was computed
Report-only, recorded rows only, no run, no code change. Dev, R, SELECTED-ON. Gap labels only (set:k<n>, g<nn>); no names, no constants.
Categories are the PI's (FIXED_RULES.md); this file only fixes how each is read from a record.

Units: the 14 withheld rows (set1:k1-k3, dk2:k1-k2, dk3:k1-k2, dk4:k1, dk5:k1-k6) = 13 MAIN by-gap components (TALLY_REV6;
dk5:k3 and dk5:k4 share MAIN gap g01). Per row, the inputs counted are the inputs of the withheld-arm gap(s) that hold the row's changed
inputs (the recorded S1-census / harness withheld detail rows), and, apart, the row's changed inputs in that gap.

(a) [D, acquired] crash, panic or timeout on D0: an input whose recorded D0 observation is a replay failure ("!error", no result,
    stage_failure, or a timeout of the D0 replay). Not: "!input" (bytes that form no session), and not candidate replays.
(b) [R, supplied reference] D0 verdict differs from the reference verdict on the same input. Read from the recorded "changed" sets
    (D0 vs D0 + the true inverse E of that knockout). Uses the knockout's identity and a reference detector: never a withheld-arm result.
(c) [D, acquired] internal inconsistency: the adapter's own fields for an input disagree with its verdict (e.g. outcome "identified"
    with no family, a non-identified outcome that names a family, traffic_ok false with an identified verdict).
(d) none of (a)-(c).
If a category is not present in any recorded row, it is reported as NOT RECORDED (not as 0), and no run is made to fill it.
Floor check: does any D-only category ((a) or (c)) reach 8 inputs in a gap. (b) is reported for scale only.
Harm first: inputs carrying a signal outside the row's changed inputs (other units / unchanged inputs) are reported before coverage.
No lever is chosen.
