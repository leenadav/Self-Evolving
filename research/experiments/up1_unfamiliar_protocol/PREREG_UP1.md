# PREREG_UP1: one counted run in which the engine adds an unfamiliar protocol family

DRAFT v4, 14 Dec 2026, written for the PI. **Not decisive and not frozen.** It needs the CF's review first.

v4 replaces the old Part A. The CF found that Part A contradicted the CF's Day 4 rule: it judged the contaminated set-1
families, and it used different bars. Part A is now only a reference to that rule and restates none of its bars.

Part B, the counted run, takes effect only with Lee's signature by card (target Fri 18 Dec), and only after the Day 4
rule returns GO. Counts only. This file names no family. Items owned by another lane are marked **[D: owner]**. Numbers
I propose and that still need a ruling are marked **[PROPOSED]**.

Context: roadmap https://claude.ai/artifact/7XwDYSG77h5VdM6e3cnQ9P (claim section, CF-reviewed); week goal (Lee, 14 Dec
16:37Z): reach the goal without shortcuts or cheating, keep verification unchanged, and report honestly if the goal is
not reached.

## 0. Lessons from E2E-1 and E2E-1b, and what this text does about them

| Earlier failure mode | Where it came from | What UP-1 does instead |
|---|---|---|
| Every drawn gap was unreachable (0 of 6, 0 of 3 tested, then 1 of 5) and two environments were spent finding out | Gaps were drawn before anyone measured whether the loop's operators could reach them on similar dev gaps | The CF's Day 4 rule (Part A) stands in for reachability, measured on burned families. A pool family is spent only after a Day 4 GO. |
| Validity floors failed after the draw (observability, M1 projection) | The floors were applied to drawn gaps, so a failed floor burned the environment | The structural feasibility test (§B2) runs on the whole unburned pool before the draw and reports counts only. The holdout minimum is a draw condition, so a family below it is never drawn. |
| The site enumerator covered only the stream path, so 10 of 15 families had no site | The tool had no test against the pool's transports | The scope test S_L has its own self-test and is run by the KH on dev families with known answers before it is applied to the pool (§B2). |
| A family was named to the PI twice (two D6 breaches) | Naming rules were stated, but no consequence was fixed in advance | Naming before the freeze is VOID. Naming after the freeze is a disclosure, because the frozen engine can no longer change (§B8). |
| The prereg grew to about 100 KB and was never signed | Rulings were appended to it inline | This file holds only rules. Rulings go in a separate amendment log, each amendment listed with the hash of the file it amends (§B10). |
| A rule-selected lever risked being picked from counts | The dev results were also the tuning data | The operator and the arms are frozen at the Day 4 decision. Dev results are SELECTED-ON and are never evidence (§B0). |
| The P4 "not worse" reading was not a test | The paired n was too small | One pre-named contrast with a margin; a tie counts as failure (§B6). |

## 1. Claim (the CF-reviewed roadmap wording, scoped)

Given labelled sample traffic for a protocol family F whose detection rules have been removed entirely from the detector,
and with no name, no documentation and no rule text for F, the frozen engine adds a detection profile for F by itself.
The real isolated gate admits it with the approved scope change (B2), it meets the precision and recall bars on the key
holder's holdout, and nothing else breaks.

Scope, stated beside every result:
- This is **profile induction from labelled samples** (a supervised-sample mode). It is not discovery autonomy.
- It is **one family, one run**. No rate and no generalisation are claimed.
- **F is unfamiliar to the engine, not to its authors.** The detector's source is public, and builder lanes have read it
  as a reference (Lee allowed this). "Unfamiliar" therefore means three things: F's rules are absent from the engine's
  inputs, F's distinctive constants are absent from the frozen engine and its stores (the constant-leak scan, §B4), and F
  was drawn after the freeze. It does not mean that no author has ever seen F's code.
- F is one of the **families whose current rules lie inside the declared profile language L** (scope test S_L, §B2). A
  family outside L is outside the claim, not a failure.
- The traffic is synthetic loopback, initial messages only, from the KH's generator plus F's frozen reference inputs
  (§B3). Nothing is claimed about production traffic.
- **The rows are the detector's own test cases** (RT-0 F7). The positives are, or derive from, the hand-written parity
  cases that exercised F's removed rules, and the negatives are other families' parity cases. So a success shows that
  the engine re-derives a profile from the family's own test suite. It does not show that it learns from natural
  traffic. The report says this beside the result.

## Part A: the Day 4 decision (by reference)

The Day 4 decision is made under the CF's rule `/mnt/project-files/edv0/day4/DAY4_RULE_REV2.md` (revision 2, sha256
414725f1696e348007b2f72e889077061cbdb2d3d49d76dce48ba77f093d5d69 as read on 14 Dec ~16:50Z). The pin becomes final once
the CF confirms and ledgers the final text. If the CF ledgers a different sha, this reference moves to that sha by
amendment, before any decision-set result exists.

This file restates none of that rule's data, bars, entrants, ordering or decision. Where the two texts differ on Day 4,
the Day 4 rule governs. Part B needs a GO under it (§B1, step 1).

## Part B: the counted run (signed by Lee, target Fri 18 Dec)

### B0. Rules carried over from the dev stage
- The dev and Day 4 results are SELECTED-ON. No lever, threshold, budget or bar for Part B may be chosen from them.
  Whatever Day 4 shows, the Part B bars stay as written.
- The engine records how many candidate profiles it generated and dev-checked before each admission, so that the
  selection pressure is visible (RT-0 F5).
- The engine and the arms that enter Part B are exactly the Day 4 entrants, frozen by sha. Any change after the
  Thursday freeze is a new decision under a new card.

### B0a. Keeping the counted pool clean (RT-0 F6)
- Acquisition and synthesis dev work uses only burned families.
- Any run that touches all families (for example dev_traffic_full or the full cases.json) is declared in its PR.
- Before the draw, the KH lists, counts only, every unburned family that a synthesis or acquisition dev run used as a
  target (as positives), or whose per-label results a builder inspected. Those families are infeasible (§B2 d).
- A family seen only as a negative, for example in the control sample of all families that make_traffic adds to every
  dev file, stays feasible. This is a structural exclusion, made before the draw.


### B1. Order of operations. Each step needs the one before it.
1. A Day 4 GO under the rule pinned in Part A, recomputed by the CF.
2. The B2 gate-scope change: the falsifier's review, Lee's card and the CF's clearance, plus the regression test showing
   that the new scope gives the same verdicts as the old scope on every existing family and case **[D: KH, Lee, CF]**.
3. The v8 freeze of the engine and the arms, arms parity, an isolated-gate trace and a determinism check
   **[D: Engineer, Baselines, CF]**.
4. The CF clears this text, and Lee signs it by card.
5. The KH runs S_L on the pool and draws F (§B2).
6. The KH exports D0 with F removed, and checks custody (§B4).
7. One counted run: the engine, the strongest baseline and the negative control, under the same budget.
8. The KH scores, and the CF recomputes.

If step 2 is not cleared by Thu 17 Dec 23:59 UTC, there is no counted run this week. The report says that the goal is
not reachable under the current gate. This is not a failure of the engine.

### B2. The draw
- **Pool:** the unburned families, which excludes every family named in any earlier record, dev set, E2E-1, E2E-1b, dk3,
  dk4 or DK5. The KH holds the list, and the public record gets counts only.
- **Structural feasibility**, applied to the whole pool before the draw, counts only, and never using any engine or arm
  output:
  - (a) F's current rules lie inside L, by the frozen scope test S_L. S_L first reproduces the known answers on the three
    dev families as its self-test.
  - (b) The holdout minimum (§B3) can be met.
  - (c) The whole-family removal builds offline and leaves every other family's frozen answers unchanged on D0.
  - (d) The family was never a synthesis or acquisition dev target, and no builder inspected its per-label results
    (§B0a).
- **Draw:** one family, chosen by a salted order over the feasible set. The salt is committed in the KH ledger before S_L
  runs.
- If no family is feasible, there is no draw. The report gives the counts.
- No redraw for any reason after the draw. A second family is spent only under a new Lee card.

### B3. Data
- **Dev split, which the engine and the arms see:** labelled F flows from the KH's generator, at least 16 positive payload
  groups **[PROPOSED]**, plus the shared negative sets that every arm already sees. The F label is an opaque token. The engine
  gets no family name, no PROTOCOLS.md text about F, and no description of F's rules or constants.
- **Grouping:** the splits use the Day 4 rule's NEAR and GROUPS definitions unchanged: Levenshtein distance at most 2,
  merged with the case-id stem, one side per group, and the split seed fixed in the KH ledger first. Recall is measured
  on UNSEEN holdout positives, as defined there.
- **Holdout, held in KH custody:** at least 30 unseen positive F payloads. It includes F's frozen reference inputs where they exist, as a source independent of the generator.
  It also has at least 300 unique negative inputs: other families' flows (including any that share F's transport or port)
  and the unknown and negative sets. The labels come from the KH's records only.
- Dev rows are stripped to {input id hash, transport, hex, label}: no source, no case id, no family_case (RT-0 F4).
- A family whose holdout cannot meet these minimums is infeasible (§B2 b). It is never drawn and then padded.

### B4. Custody of the starting detector and of the engine
- D0 is the frozen base with F's rules removed entirely: its validators, its registration, its family-only constants and
  its family-only tests.
- The KH checks the exported tree. The CF then scans run_start: no F identifier, no F constant, and no F text in docs or
  history that the engine can see.
- The F label must not reach the engine through the content pack or the catalog. A catalog entry that keeps F's name
  either moves to KH custody with an opaque token, or the run does not start **[D: CF ruling R1, WHOLE-FAMILY-1]**.
- **Constant-leak scan:** before the run, the KH scans the frozen engine, its library and its stores for F's distinctive
  constants (magic bytes, ports, fixed strings), which the KH lists from F's removed rules. The CF gets only the count
  and the result. Any hit outside D0's shared code is VOID.
- **Catalog and content pack** (RT-0 F3): F's catalog profile, ports, description and aliases are blanked, and only the
  bare opaque label stays. Removal comments are neutral. The removed tree carries no migration/fixtures rows for F.
  The custody check greps F's label, its aliases and its catalog constants in every file the engine can see, not only in
  Go identifiers.
- **Allowlist mount** (RT-0 F2): the engine sees only its tree export, F's dev split, the shared negatives and its output
  directory. No protocol-detector clone and no dev_traffic folder is mounted. The KH runs a hash scan showing that no F
  holdout payload occurs in any file the engine can read. A hit is VOID.
- No withheld-mode rules are mixed into the same run.

### B5. Arms and budget
The run has three arms:
- The engine: the Day 4 GO entrant, at its frozen sha.
- The strongest baseline: the best arm in the Day 4 evaluation, by that rule's ordering. It is fixed from Day 4 and
  never recomputed after the draw. The MEMORISE arm takes part as defined there.
- The negative control (§B7).

All three run under the same budget, the same cap, the same dev split and the same gate, sequentially, with one arm per
process. The arms are never tuned on F.

**Budget (equal for every arm):**
- **64 charged checks per gap**, which is the frozen cap rule, unchanged.
- **10,000 CPU seconds per gap.** The rule is twice the most expensive gap the Engineer measured in recorded EDv0 runs
  (4,842 CPU s; DK5 dev set, cap 64, the prB OFF arm; read with acq_metrics.py, PR #476), rounded up. It is fixed from
  those cost records only, before any synthesis output exists. CPU is the metered unit, because the ledger records no
  wall time. An arm that reaches either cap stops on that gap.
- The same replay call cap as the frozen v8 head.
- Meters are on (`--meters`) in every Part B run, so that replays are counted and not estimated.
- The same dev split.

An arm that hangs is charged the full cap. Budgets are fixed in this text before the draw, never after a result.

### B6. Success (every point is needed; failing any one is FAILED, not a partial success)
1. **Admission.** At least one change from the engine is admitted by the real isolated gate under the approved B2 scope,
   on the KH holdout.
2. **Recall.** On the KH holdout, the F-labelled share of the unique positive F payloads (all of them absent from the
   dev split, §B3) has a one-sided 95% Clopper–Pearson
   lower bound of at least **0.80**. At n = 30 this needs at least 28 of 30; at n = 40, at least 37 of 40.
3. **Precision.** TP / (TP + FP) on the holdout has a one-sided 95% Clopper–Pearson lower bound of at least **0.85**.
   The F-labelled share of the negatives has an upper bound of at most **0.02**. At n = 300 that allows at most 1 false
   positive. n is stated with every bound.
4. **Zero regressions** on every other family's frozen cases (the gate's retention check, replayed by the KH on the final
   admitted detector).
5. **Zero false admissions.** A false admission is an admitted change that, compared with its parent, does at least one
   of these things on the KH holdout: it gains no positive F input, it makes any negative F-labelled beyond the bound in
   point 3, or it regresses any frozen case. (Criterion v2, equivalence to a true fix, has no single true fix to compare
   against for a whole family, so it is not used here.) The negative control must also have no admission (§B7).
6. **Better than the strongest baseline**, which is pre-named. On the same holdout inputs, the engine's per-input
   correctness against the baseline's must give a one-sided exact sign test with p ≤ 0.05 on the discordant inputs, and
   a recall gain of at least **0.10**. If the baseline admitted nothing, its detector is D0. A tie, or any smaller lead,
   counts as failure.
7. **The CF recomputes** every number from the ledgers and gets the same values.

Bars 2, 3 and 6 are read on the final admitted detector (D0 plus all of the arm's admissions, in order). Bounds are exact
and one-sided, with no normal approximation. Per-input outcomes within one family are not independent, so the sign test
is a pre-named decision line, not a population inference. The report says so.

### B7. Negative control (inside the same counted run)
- It uses the same engine, budget and gate. The real F inputs are removed from the control's dev split. The same number
  of inputs as F's dev split then carry F's token, drawn at random from the shared negatives only, with a seed committed
  before the draw. This makes the control a pure null: no true F input carries the token.
- The gate must admit nothing. Any admission in the control fails point 5, and it blocks any further counted use of the
  gate until the cause is found and cleared by the CF.

### B8. Outcomes, decided symmetrically, whichever way the result points
A finding at any time, before or after scoring, has the same effect on a PASS as on a FAIL.

**VOID** means the run carries no result, F is burned, and there is no rerun without a new Lee card. A run is VOID if any
of these happened:
- A post-freeze change to the engine, an arm, the gate, L or S_L.
- Any engine-side access to the holdout, the KH custody, the sealed folders or F's documentation.
- A failed D0 custody check, run_start scan, or holdout hash scan of the engine-readable files.
- A constant-leak hit.
- F's name or token mapping reached a builder lane before the freeze.
- Withheld-mode rules were mixed in.
- A ledger integrity failure.

**Naming after the freeze:** if F is named to anyone after the freeze but before the CF's recompute, it is a ledgered
disclosure, not VOID, because nothing frozen can change. Any change made after such a naming is VOID.

**INCONCLUSIVE** means F is burned and there is no automatic rerun. A run is INCONCLUSIVE if any of these happened:
- Any gate ERROR verdict on a counted submission.
- A run-time determinism failure.
- An infrastructure stop not charged to an arm's budget.
- A field that §B6 needs is NOT RECORDED.
- The negative control was not run.
- The holdout fell below the minimum after the KH's deduplication.
- The CF's recompute differs. The differences are then listed.

**FAILED** means a valid run in which any point of §B6 is missed. The report gives the per-stage attribution: synthesis,
dev check, gate, retention, holdout bars, or the contrast.

**PASSED** means every point of §B6 is met.

### B9. Stop rules
In each case below, the report gives the furthest stage reached and does not narrow the claim:
- **Thu 17 Dec:** a Day 4 STOP or NOT DECIDABLE, or B2 not cleared. No family is spent.
- **Fri 18 Dec:** the v8 freeze, arms parity, gate trace or determinism check fails. No counted run.
- **No signature:** no draw.
- **No feasible family:** no draw, and counts only are reported.
- **The week ends (Mon 21 Dec) before the CF's recompute:** the run is reported as unfinished, and the result is not
  quoted until the recompute exists.

### B10. Reporting and amendments
- The report is counts only and names no family. It gives k of n and the exact bound for every bar, the per-arm table
  (closed, admitted, false admissions, regressions, checks, CPU), the control's result, the custody and leak-scan
  results, the scope statement of §1, and every NOT RECORDED field.
- Amendments go in AMENDMENTS_UP1.md, one entry each with its date, author, reason and the sha of the file it amends.
  Any amendment after Lee's signature needs a new card. Any amendment after the draw is VOID unless the CF rules it
  editorial.

## Open items (for the CF and the PI)
1. R1, on the catalog and content pack: how the F label becomes an opaque token without changing the gate's label
   contract. This blocks §B4.
2. B2 scope, which is in the gate's hands: today's retention check compares F's frozen cases by exact answer. A
   synthesized profile whose label is correct but whose other answer fields differ would count as a regression, which
   would make points 1 and 4 unreachable by construction. The B2 proposal must settle whether F's frozen cases are
   judged at label level while every other family stays exact. This text does not decide it.
3. Settled in v3: 64 checks and 10,000 CPU s per gap (§B5). A whole family may need more inputs than a single-site
   knockout. If it does, the budget is still not changed after any result.
4. The minimums of 16 dev inputs, 30 positive holdout inputs and 300 negative holdout inputs are proposed. The KH's
   whole-family feasibility census may show that the pool cannot meet them. If so, the minimums are lowered only before
   the draw, by an amendment, never to fit a family.
5. L and S_L are defined in SYNTH0_DESIGN.md §3 (sha256 c331a3600784ad73c13a6d23ad4d2f4f3a4b25fa43f92c769d53f3e93ade40bb; the CF's review is pending) **[D: M1 lane]**:
   - L is one matcher per label: a disjunction of at most 4 clauses, each a conjunction of at most 12 predicates.
   - Every constant comes from traffic of the label's positives.
   - S_L holds at most 6 candidates per gap. Each built candidate is charged as one check.

   L, its caps and S_L are frozen by sha at the Thu operator freeze at the latest. Earlier
   changes are logged with their reasons. The scope test of §B2 (a) asks whether F's current rules are expressible in
   L as frozen.
