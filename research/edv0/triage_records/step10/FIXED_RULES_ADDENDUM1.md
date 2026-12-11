# FIXED_RULES addendum 1 (PI, written 2026-12-09T17:25:38Z, before any result; base FIXED_RULES.md af5e7a6b unchanged)

## VALUE_ORDER_CENSUS harm rule (reported FIRST)
For each of R2, R3, R4 vs R1: over all recorded units whose fix (E or recorded dev-passer) was within 63 under R1,
count (a) those pushed beyond 63 or out of the order, (b) candidates added ahead of each. Report R4's total added
candidate count per literal and per unit, not only E's position.

## R2 literal -> field mapping (fixed, not per unit)
The literal's comparison term is the guard term containing it (as identified by run/threshold.py's guard instrument,
PR #399/#412). R2 values = the operand values recorded by that instrument for that term when the unit's dev traffic
is replayed on D0, ordered by frequency. If the instrument does not cover the term, R2 = "not observable" for that unit
(counted as such, never filled by hand).

## WITHHELD_SIGNAL_CENSUS category (c) fields (fixed)
Adapter projection fields only (adapter/protocol/observe.py): engine_status, client_protocol, server_protocol, reasons.
(c1) engine_status reports a match while client_protocol and server_protocol are both empty, or engine_status is
     none/no-match while either protocol field is set.
(c2) reasons non-empty while engine_status reports a clean match.
No other field and no other combination counts as (c).
