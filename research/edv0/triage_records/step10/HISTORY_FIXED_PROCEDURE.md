# History-fixed order: procedure (M1 lane, PI follow-up 3, written 2026-12-09T18:55:44Z, before any run). Report-only, dev, R, SELECTED-ON.
Question (CF, on SET1_K3_ARMS): is "SYSTEM's own admissions raise the one-constant rate and push E back" the cause?

## Units (fixed)
- set1:k3: dry run 4, 3rd attempt, gap G81d16e02822776c2, code a070d02 (edv0 tree f10ae235), recorded order 361 entries, E at 206.
- dk5:k5: DK5 run 6, gap g02 (Gdc1c8915ecc51a93, 2nd attempt), code 81e043b8 (edv0 tree fd835a82), recorded order 3,860 ids, E at 296.

## The single change
History frozen at its pre-run state: Run.__init__'s empty list. Implementation: inside the run process only, run.edv0's
OP.order_score is wrapped so that it is always called with history = [] (same ev_kind). Nothing else changes: same code, fresh D0
tree checked against the recorded tree, recorded admissions re-applied by ad.admit with tree_after checked (set1: 2; dk5:k5: 0,
because g01 was not admitted), earlier gaps marked tried, same knowledge (hash checked against the recorded one) and candidates.
The scan is replaced by a stop after the 'order' record: nothing is built, checked or submitted. One M2 run per unit.

## Checks (a failed check = that unit NOT RUN for this question, reported as such)
- tree(s) equal the recorded ones; knowledge hash equal to the recorded one;
- the frozen order record, as a SET of ids (and its length), equals the recorded order's.

## Output
- Harm first. The 5 in-cap fixes (DK5 g01 tight passer, dk5:k3 E, dk5:k4 E in DK5 g01; dk3:k1 E in dk3 g01; set1 admitted A in
  set1 G40745) were each their run's FIRST attempt, so their recorded history was already empty = the frozen history. Their
  positions are equal under both by construction (recorded 5, 12, 50, 50, 3); no run for them; 0 pushed past 63 by construction.
  This is stated as "by construction", not as a measured result.
- Per unit: E's position under live history (recorded) vs frozen history (this run), the order length, set-equality result, and
  the history the live order used (entries per evidence kind and template, counts only).

## Reading (fixed in advance)
The mechanism is SUPPORTED on a unit only if E's frozen-history position is <= 63 while the list is unchanged as a set.
Anything else is reported as a count (positions, delta). n = 2, no lever; a positive result would still need the full SYSTEM
change path (freeze, prereg, CF).

## Custody
Detached (setsid nohup, one plain command), under mask_exec (list 7275647f), >= 40 GB free at start or the deviation declared,
rc CAPTURED to a file by the launcher, start/end from the clock, ps survivors, one ledger line per run in
step10/HISTORY_FIXED_RUNS.jsonl, one run at a time, name-blind scan before posting, zero spend (M2 --llm off, stdlib only).

## Clarification 1 (CF 18:56Z points, written 2026-12-09T18:56:31Z, before any run)
1. What enters the history (code path): run/edv0.py Run.round(), after each attempt whose triage label is missing_capability
   (edv0.py 1078-1081 at 81e043b8; 1074 at a070d02), admitted OR NOT, appends {ev_kind, template = the chosen candidate's template
   or None, admitted}. order_score -> cond_rate counts only entries whose template equals the candidate's template.
   - set1:k3 live history (recorded): 2 entries, both admitted, templates one-constant and library_register.
   - dk5:k5 live history (recorded): 1 entry from g01 (missing_capability, admitted False, template None: no candidate chosen,
     outcome budget:exhausted). A None template matches no candidate, so every template's rate is already 0.5 = the empty-list
     rate. dk5:k5 is therefore a CONTROL: predicted frozen order identical to the recorded one, E at 296. It cannot support or
     refute the mechanism; it checks the harness (a different order there = a harness fault, reported).
2. "Frozen history" here = the EMPTY list (Run.__init__'s pre-run state). It is NOT the arms' frozen history
   (static_history_dev1.json, 8 one-constant attempts, rate 0.4). With an empty list every template's rate is 0.5, so the order
   falls to the tie-breakers (routing, vacuous last, family-site tier, library frequency, list position). A result here is not
   STATIC's position (pick 1, in-sample).
3. First-attempt check for the 5 harm fixes: checked by the lane from each recorded ledger's order of 'attempt' records (DK5 run 6:
   g01 first; dk3 run 2: g01 first; set1 dry run 4: G40745e2c3b64c823 first), and Run.__init__ starts history = []. Label:
   lane-stated, NOT CHECKED by CF.
