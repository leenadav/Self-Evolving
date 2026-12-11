# VALUE-ORDER census (PI 17:23Z): report-only, recorded rows, no runs, no code changes. Dev, R. SELECTED-ON. Gap labels only, no constants.
Units: dk3:k2 (dk3 run 2, old head, g02), dk5:k2 (DK5 run 6, g03), set1:k3 (set1 dry run 4, old head), dk5:k5 (DK5 run 6, g02).
Orderings (fixed by the PI before the lane looked): R1 current operator order (knowledge first-seen, then library by file count, cap 8
each); R2 values observed in dev traffic at the input field the literal is compared against, by frequency; R3 same-type literals of
the same file first, then the library; R4 = R1 with no cap.
Lane readings where the definition left a choice (stated before computing): R3 = integer literals of the edited file ordered by
occurrence count in that file (ties by first appearance), cap 8, then the library list, cap 8; no knowledge values. Value rank =
1-based place of E's value in the literal's value list after the operator's skips (current value, unformattable).

## Method and calibration
Lane scratch vo.py mirrors run/operators.one_atom_replace with a pluggable value list, on each unit's D0 tree (DK5: run 6 clone;
dk3: e5c0f90 + both dk3 patches; set1: e5c0f90 + the three builtin knockouts), with the gap's recorded knowledge and localize sites.
Position = a MODEL of the final order restricted to one-literal candidates: family-site tier first, then the ordering's score
(R1/R4: library file count, as the code does; R3: the R3 rank), then generation order; equal template rates assumed, other
templates and vacuous edits left out. So model positions are estimates and can be LOW (other templates can sit ahead).
Calibration on recorded orders (model vs recorded position): DK5 g01 three candidates 5/5, 12/12, 50/50 (exact); dk3 g01 48 vs 50;
set1 admitted A 2 vs 3; dk5:k5 E 208 vs 296 (the model misses 88 there). R1's regenerated set contains every recorded one-literal id
of g01 (1,787/1,787) and 3,236 of g02's 3,238.

## Units
| unit | E's edit kind | R1: value rank / position | R2 | R3: value rank / position | R4: value rank / position |
|---|---|---|---|---|---|
| dk3:k2 | replace one constant | not in the list (beyond both caps) / not generated | not computed | not in the list / not generated | 48 / ~446 (model) |
| dk5:k2 | replace one constant | not in the list (library rank 10 > cap) / not generated | not computed | not in the list / not generated | 12 / ~9,446 (model) |
| set1:k3 | add a comparison clause (restores a removed disjunct) | OUT OF SCOPE (not a constant edit) | - | - | - |
| dk5:k5 | replace one constant | 10 / recorded 296 (model 208) | not computed | 3 / ~206 (model) | 10 / ~9,279 (model) |
Budget: 63 candidate checks per gap. Under R1, R3 and R4 no in-scope E comes within 63 (by the model; in all 6 calibration cases the model was at
or below the recorded position, never above, but that is not a proof for other orders). R3 raises E's value rank for dk5:k5 (10 -> 3) but barely moves its position, because
the family-site tier and the other literals' values still come first. R4 generates the missing E's but puts every E far later.
R2 not computed: no recorded row maps a compared quantity (here a line length, a PDU length and a decoded count field) to an input
field; the loop records only whole-payload length and per-offset byte values. Computing R2 needs a field extractor, which is new code.

## Harm side: recorded true or dev-passing candidates in OTHER gaps (R1 = recorded position)
| candidate | template | R1 | R3 (model) | R4 (model) |
|---|---|---|---|---|
| DK5 g01 tight dev-passer (stub-admitted, 0d) | one-literal | 5 | ~7 | 5 |
| dk5:k3 E (g01) | one-literal | 12 | ~14 | 12 |
| dk5:k4 E (g01) | one-literal | 50 | ~54 | 50 |
| dk3:k1 E (dev-passer, g01) | one-literal | 50 | ~42 (model R1 48) | 50 (model 48) |
| set1 admitted A | one-literal | 3 | ~22 (model R1 2) | 3 (model 2) |
| set1 admitted B | library_register | 1 | not modelled (other template) | not modelled |
Moved past 63: 0 under R3, 0 under R4 (by the model). Under R3 the DK5 g01 tight passer stays ahead of both E's in g01.
Note on dk5:k5 itself: R4 moves its E from 296 to ~9,279 (already beyond 63 under R1, so no closure is lost).

## Reading (counts only, n = 3 in scope, 1 out of scope; no lever chosen)
None of the four fixed orderings brings an E within the 63-check budget for these units. Ordering of constant values is not the
binding difference here; the family-site tier and the number of one-literal candidates ahead of E are.

## Addendum 1: fixed rules FIXED_RULES.md (af5e7a6b, 17:24:52Z) and FIXED_RULES_ADDENDUM1.md (5417fbca, 17:25:38Z)
Disclosure: the census above was computed from the PI's 17:23Z message. The two fixed-rule files were written before any result,
but the lane read them only after writing the census. R1, R3 and R4 above match their text. The R3 cap (8 + 8) and the value-rank
counting are the lane's readings, stated above. Every row: dev, R, SELECTED-ON. Counts with n.

### Harm rule, reported first (addendum 1)
In-cap fixes under R1 (E or recorded dev-passer within 63), n = 6 in 4 gaps: DK5 g01 tight dev-passer (5), dk5:k3 E (12),
dk5:k4 E (50), dk3:k1 E (50), set1 admitted A (3), set1 admitted B (1, library_register template, not a one-literal candidate).
(a) Pushed beyond 63 or out of the order: R2 not observable (below); R3 0 of 5 modelled; R4 0 of 5 modelled. B is not modelled
    (its template is not reordered by any of R1-R4).
(b) Candidates added ahead of each (model position under R minus under R1; negative = moved up):
| fix | R3 | R4 |
|---|---|---|
| DK5 g01 tight dev-passer | +2 | 0 |
| dk5:k3 E | +2 | 0 |
| dk5:k4 E | +4 | 0 |
| dk3:k1 E | -6 | 0 |
| set1 admitted A | +20 | 0 |
R4 total added one-literal candidates per unit (R4 minus R1, model, vacuous edits left out): dk3 g02 (dk3:k2) +96,858 (552 ->
97,410); DK5 g03 (dk5:k2) +147,726 (2,120 -> 149,846); DK5 g02 (dk5:k5) +146,971 (2,791 -> 149,762); harm gaps: DK5 g01 +116,958,
dk3 g01 +154,614, set1 (admitted A's gap) +41,873. Per literal: R1 tries at most 16 values (8 knowledge + 8 library); R4 tries every
knowledge value plus the whole library list for that literal (839 tokens for a decimal literal in each of these trees).
For comparison, R3 changes the one-literal count per unit to: dk3 g02 422, DK5 g03 2,353, DK5 g02 2,291 (g01 1,851, dk3 g01 2,145,
set1 555).

### R2 under the fixed mapping
R2 = the operand values that run/threshold.py's guard instrument records for E's guard term when the unit's dev traffic is replayed
on D0. No recorded instrument output exists for these units on these trees: the recorded instrument_sandbox results
(/mnt/project-files/edv0/instrument_sandbox/) cover other dev sets' gap inputs, not DK5, and not the full dev traffic of dk3's
g02 term. Producing them means a new instrument replay, and this census allows no run. So R2 = "not observable from recorded rows" for
dk3:k2, dk5:k2 and dk5:k5 (n = 3), and for the harm rows. No instrument mode or head applies, because none ran. The pre-#406 note does
not arise. Not filled by hand.

## Addendum 2: frozen arm orders on the recorded lists (PI 17:32Z; arm_positions.py sha 8a818220, self-test ok)
Arms code: /home/user/Self-Evolving/research/baselines/agent_authored/e2e1_arms, all 10 files equal to the freeze
FREEZE_e2e1_arms_3cf192db_v7.json (sha256 checked); passed via E2E1_ARMS_DIR. Dev, R (table T is dev-derived), SELECTED-ON, n = 1.
Assumption (the script's): every pick before the target fails its dev check.

(1) DK5 run 6 g02, dk5:k5. SYSTEM's pre-ordering list rebuilt offline from the run's own cached M2 spaces (148) plus
    run/edv0.py operator_candidates on the run's D0 clone with the gap's recorded knowledge and localize sites (3,744 operator
    candidates, 3,712 new after dedup); meta filled as the order code does. Check: the rebuilt list has exactly the 3,860 ids of the
    recorded order (0 missing, 0 extra). Inputs: target = E's id (in the list); cluster (ev_kind) reference_disagreement;
    spec_constants [] (the gap's knowledge has 0 supplied documentation records); family_sites = the 5 contract_family sites of
    the localize record; lib = the operator library. 3,096 arm candidates after the shim's dedupe.
| arm order | pick of E | checks to submit E | within 63 |
|---|---|---|---|
| STATIC-SYSTEM-ORDER | 280 | 282 | no |
| FRESH-M2 | 784 | 786 | no |
| SPEC-FRESH | 784 | 786 | no |
| CONVENTIONAL (table T) | 1,242 | 1,244 | no |
SYSTEM's own recorded position for the same E: 296. On this unit CONVENTIONAL is the slowest of the four arm orders.

(2) set1 dry-run 4 list, set1:k3: NOT computed. That run's work directory no longer holds its M2 spaces (the old scratch was
    trimmed), and rebuilding the list would need a new M2 run, which this census does not allow. So the old-head result (CONVENTIONAL
    pick 24 vs SYSTEM 205) is neither reproduced nor contradicted here.
Reading: on the one unit computed, no arm order reaches E within 63, and CONVENTIONAL's edit-kind order does not repeat its set1:k3
advantage (n = 1 each, two different units, two heads). Counts only.

## Correction (11 Dec): CONVENTIONAL from the draft arm_positions.py is superseded
The draft tool did not update table T online. Re-run with arm_positions_v2.py (5292cf20): CONVENTIONAL set1:k3 85 (was 95),
dk5:k5 1,000 (was 1,242); both still beyond 63. Other arms unchanged. Record: CORRECTION_ARM_POSITIONS_CONVENTIONAL.md.
