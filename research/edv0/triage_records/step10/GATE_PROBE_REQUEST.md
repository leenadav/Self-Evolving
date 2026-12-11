# Request to the gate lane: boundary probe for comparison constants (PI, 8 Dec 2026, rev 0)

Status: REQUEST. Step A is report-only and needs no gate change. Step B (gate change) needs: Step A showing
separation, the falsifier's OK, Lee's signature by card (acceptance-criteria change), then CF clearance.
The gate lane designs and builds; no builder lane touches the gate. Dev-only, R.

## Why
Admission is a second, hidden constraint: once a search reaches a tight bound (same site as the true fix, a
different comparison constant), the gate admits or forgives it. Recorded cases: g01 dev-passer (DK5, stub gate
admitted, BUDGET1_STEP0.md abec2bec, 0d result 6737ee26); dk3 gap B tight bound (threshold_search/gate_results/,
gain=0 diagnostic ACCEPT; parent-relative go test forgave leftover failing reference tests). Two gaps, chosen after
the fact: a hypothesis, not a measured rate. The other pooled losses never reach the gate.

## Step A (report-only, offline, no gate change)
Apply a candidate boundary probe offline to recorded candidates and report, with n for each group:
1. tight bounds: g01's dev-passer, dk3 gap B's tight bound (and any other recorded tight bound you find);
2. true fixes that reached a gate (f4r tplink/tacacs, dk3 true fixes in gate_results/, any others): n;
3. set1's two dev-equivalent "closed" rows.
Report first the FALSE REJECTION count (true fixes or base-accepted behaviour rejected), then whether the probe
separates group 1 from group 2.

## Conditions (CF, stated before Step A)
a. Generic: comparison constants in general. No gap-, family- or constant-specific choice (D6). Never uses true
   constants from rejection messages. Boundary values come from dev/holdout data only (supplied vs acquired kept apart).
b. Designed after seeing these tight bounds: every result on them is SELECTED-ON, not generalisation evidence. A fresh
   case type is needed to test it.
c. Must not reject a base-accepted true fix on the boundary; false rejection count reported first.
d. Scope: comparison constants only, stated as such.
Every result keeps the split "gate admitted vs correct under criterion v2".

## Public text
Gap labels only, no family names, no true constants.
