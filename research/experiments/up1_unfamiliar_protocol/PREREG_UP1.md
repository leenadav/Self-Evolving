# PREREG_UP1: one counted run in which the engine adds an unfamiliar protocol family

DRAFT v5.29, 16 Dec 2026, written for the PI. **Not decisive and not frozen.**

v5 answers the CF's review of v2 to v4 (points a to j, the cap, and four later points), as the PI relayed it at 16:50Z.
v5.1 pins Day 4 revision 3, and adds the strictness disclosure and the limit of the control that Astra suggested.
v5.2 makes the CF's five last points (16:57Z): the fallback label, generated rows, the shuffle wording, the sign-test
counts, and the blocking open items. The CF calls it acceptable as a draft for Lee's card.
v5.3 adds the label-source rule from red-team RT-1 (stricter only; no bar changes).
v5.4 re-pins Part A to Day 4 revision 5, which changes the reserve pool, the generator recipe and the dates.
v5.5 adds the PI's ruling on positive origin: the counted positives are almost all generated.
v5.6 re-pins SYNTH0_DESIGN to rev 0.5 (naming and freeze wording only; L unchanged).
v5.7 states that SCOPE_L sees F only inside KH custody.
v5.8 re-pins SYNTH0_DESIGN to rev 0.6 (its Day 4 reference now cites revision 5).
v5.9 defines "family" by compare.family_of, as the gate-scope check does.
Part A is only a reference to the CF's signed Day 4 rule. Part B, the counted run, takes effect only with Lee's
signature by card (target Fri 18 Dec, after the Day 4 decision at 12:00 UTC), and only after a Day 4 GO. Counts only. This file names no family. Items owned
by another lane are marked **[D: owner]**.

Context: roadmap https://claude.ai/artifact/7XwDYSG77h5VdM6e3cnQ9P (claim section, CF-reviewed); week goal (Lee, 14 Dec
16:37Z): reach the goal without shortcuts or cheating, keep verification unchanged, and report honestly if the goal is
not reached.

## 0. Lessons from E2E-1 and E2E-1b, and what this text does about them

| Earlier failure mode | Where it came from | What UP-1 does instead |
|---|---|---|
| Every drawn gap was unreachable (0 of 6, 0 of 3 tested, then 1 of 5) and two environments were spent finding out | Gaps were drawn before anyone measured whether the loop's operators could reach them on similar dev gaps | The CF's Day 4 rule (Part A) stands in for reachability, measured on burned families. A pool family is spent only after a Day 4 GO. |
| Validity floors failed after the draw (observability, M1 projection) | The floors were applied to drawn gaps, so a failed floor burned the environment | The structural feasibility test (§B2) runs on the whole unburned pool before the draw and reports counts only. The holdout minimum is a draw condition, so a family below it is never drawn. |
| The site enumerator covered only the stream path, so 10 of 15 families had no site | The tool had no test against the pool's transports | The scope test SCOPE_L has its own self-test and is run by the KH on dev families with known answers before it is applied to the pool (§B2). |
| A family was named to the PI twice (two D6 breaches) | Naming rules were stated, but no consequence was fixed in advance | Naming before the freeze is VOID. Naming after the freeze is a disclosure, because the frozen engine can no longer change (§B8). |
| The prereg grew to about 100 KB and was never signed | Rulings were appended to it inline | This file holds only rules. Rulings go in a separate amendment log, each amendment listed with the hash of the file it amends (§B10). |
| A rule-selected lever risked being picked from counts | The dev results were also the tuning data | The operator and the arms are frozen at the Day 4 decision. Dev results are SELECTED-ON and are never evidence (§B0). |
| The P4 "not worse" reading was not a test | The paired n was too small | One pre-named contrast with a margin; a tie counts as failure (§B6). |


## 1. Claim (the CF-reviewed roadmap wording, scoped)

Given labelled sample traffic for a protocol family F whose detection rules have been removed entirely from the detector,
and with no name, no documentation and no rule text for F, the frozen engine adds a detection profile for F by itself.
The real isolated gate admits it with the approved scope change (B2), it meets the precision and recall bars on a
scoring split that the gate never saw, and nothing else breaks.

Scope, stated beside every result:
- This is **profile induction from labelled samples** (a supervised-sample mode). It is not discovery autonomy.
- It is **one family, one run**. No rate and no generalisation are claimed.
- **What an admission means** (NOPACK route, §B4): the engine's rule code detects F under a token the gate cannot read,
  with no catalog entry. It does **not** mean that F is shipped in the detector. The catalog step remains Lee's, and his
  card says so in one line.
- **F is unfamiliar to the engine, not to its authors.** The detector's source is public, and builder lanes have read it
  as a reference (Lee allowed this). "Unfamiliar" therefore means three things:
  - F's rules are absent from the engine's inputs.
  - F's distinctive constants are absent from the frozen engine and from every store (the constant-leak scan, §B4).
  - F was drawn after the freeze.

  It does not mean that no author has ever seen F's code.
- F is one of the families whose removed rules lie inside the declared profile language L (scope test SCOPE_L, §B2).
  A family outside L is outside the claim, not a failure. The report gives the pool counts inside and outside L.
- The traffic is synthetic loopback, initial messages only. Nothing is claimed about production traffic.
- **The rows are the detector's own test cases** (RT-0 F7). The positives are, or derive from, the hand-written parity
  cases that exercised F's removed rules, and the negatives are other families' parity cases. A success therefore shows
  that the engine re-derives a profile from the family's own test suite, not that it learns from natural traffic. The
  report says this beside the result.
- **The positives are almost all generated rows** (PI ruling, 14 Dec):
  - After Day 4 consumes its 3 decision families (revision 5 §1d), every family left in the counted pool has only 10 to
    20 frozen cases. So almost every UP-1 positive comes from the KH's one recipe, which never filters through a
    detector, and the count of frozen-origin positives is tiny.
  - Those rows are written by the KH from knowledge of F, so recall measures re-derivation of the generator's
    conventions as well as of the protocol.
  - **No claim of generalising from frozen (real test-suite) traffic rests on UP-1.**
  - Every reported number carries the origin axis (frozen vs generated) with its counts, and the result statement and
    Lee's card carry this statement word for word.
- **No non-selected evidence exists before the counted run** (PI, 15 Dec): "Before the counted run, no non-selected
  evidence exists for any entrant. The only already-burned family outside the dev traffic with enough rows (KH ledger
  seq 127) collapses to 5 NEAR+stem groups (97 of 105 rows in one group), so it fails the grouped minimums. All entrant
  numbers before the draw are SELECTED-ON dev set 1."
- **js atom limit** (PI, 15 Dec): "js atom has no bound that separates long single-number JSON '!malformed' rows from
  positives (seen on a dev family); stated, not fixed."
- **Dev census and stack limit** (PI, 15 Dec; COVERAGE-1 /mnt/project-files/edv0/coverage1/, stack C, SHA256SUMS
  544a11e7…; FRAMING-1 /mnt/project-files/edv0/synth_b/framing1/RESULT.md 1ac13102…). The bars stay unchanged.
  - "Dev census, SELECTED-ON: on the frozen stack, 0 of 22 dev families reach >=28/30 grouped-CV recall with 0 FP; the
    binding failure is the family's own '!' rows."
  - "The stack cannot refuse a family's own semantically malformed or unknown-vocabulary variants; mandatory framing
    atoms remove ~10% of those FPs (16/163)."

## Part A: the Day 4 decision (by reference)

The Day 4 decision is made under the CF's rule `/mnt/project-files/edv0/day4/DAY4_RULE_REV5.md` (revision 5, signed, sha256
2220192879b0296bd76c6204c5f02aca24101a4b47b0d8fb41d6f21da74bb246). A later signed revision moves this pin by
amendment, before any decision-set result. That rule governs its own data, bars, entrants
(MEMORISE included, as defined there: exact or Levenshtein distance at most 2 against the dev positives), ordering and
decision. This file restates none of it, and where the two texts differ on Day 4, the Day 4 rule governs.

Freeze timing, kept here: the Day 4 rule's sha is ledgered before any decision-set result exists. The entrants, L, its
caps and CAND_L freeze by sha at the Thursday freeze (Thu 17 Dec 06:00 UTC) at the latest. The decision is due Fri
18 Dec 12:00 UTC. Part B needs a GO under that rule (§B1, step 1).

## Part B: the counted run (signed by Lee, target Fri 18 Dec)

### B0. Rules carried over from the dev stage
- The dev and Day 4 results are SELECTED-ON. No lever, threshold, budget, minimum or bar for Part B may be chosen from
  them. Whatever Day 4 shows, the Part B text stays as written.
- The engine and the arms that enter Part B are exactly the Day 4 entrants, frozen by sha. Any change after the
  Thursday freeze is a new decision under a new card.
- Each entrant's and each arm's own stop rule is written into its freeze record. The "final admitted state" of §B6 is
  defined only by that record.
- The engine records how many candidate profiles it generated and dev-checked before each admission, so that the
  selection pressure is visible (RT-0 F5).
- **Terms:** SCOPE_L is the test of whether F's removed rules are expressible in L. CAND_L is the engine's candidate
  space per gap. L and CAND_L are defined in SYNTH0_DESIGN.md (rev 0.6, sha256
  c0073d879ff2d7305b852fcd58ef2a3b184a36d41eb2fca38617db450d1a6a56; rev 0.5 accepted by the CF, rev 0.6 changes only the
  §8 Day 4 sentence) **[D: M1 lane]**. L and the caps
  (4 clauses, 12 predicates, 6 candidates) are unchanged since c331a360. SCOPE_L is defined on F's removed rules, is
  self-tested on the three dev families, and freezes with L. It uses F's identity and rules only inside the KH-held scope
  check, and its input and per-family result are never visible to the engine entrant or to any arm (counts only). L, the caps and CAND_L freeze at the Thursday freeze at the
  latest, and in any case before the first dev-B number is read. Changes before then are logged.

### B0a. Keeping the counted pool clean (RT-0 F6)
- The exposure rule is Day 4 revision 5 §1b, which governs.
  - A family is **exposed**, and therefore infeasible for the counted pool (§B2 d), if its rows were in any traffic file
    that a builder lane read, as target or as negative, in any dev run, probe or design check.
  - Exposure is judged from run manifests, and doubt counts as exposed.
  - The KH holds the list and ledgers its sha with the salt commitment, before feasibility is computed.
- Builder lanes use only the declared burned_targets list as targets. Any run that touches all families (for example
  dev_traffic_full or the full cases.json) is declared in its PR, and it makes every family it read exposed.
- The constant-leak scan covers every store (§B4).

### B1. Order of operations. Each step needs the one before it.
1. A Day 4 GO under the rule pinned in Part A, recomputed by the CF.
2. The B2 gate-scope change is cleared (open item 2) **[D: KH, Lee, CF]**.
3. The v8 freeze of the engine and the arms, arms parity, an isolated-gate trace and a determinism check
   **[D: Engineer, Baselines, CF]**.
4. The CF clears this text, and Lee signs it by card.
5. The KH commits the draw salt in the ledger, then runs SCOPE_L and the feasibility test on the pool, then draws F
   (§B2).
6. The KH builds the splits (§B3), exports D0 with F removed, and checks custody (§B4).
7. One counted run: the engine, the strongest baseline and the negative control, under the same budget.
8. The KH scores on the scoring split, and the CF recomputes.

If step 2 is not cleared by Fri 18 Dec 12:00 UTC (the Day 4 decision time), there is no counted run this week. The report says that the goal is
not reachable under the current gate. This is not a failure of the engine.

### B2. The draw
- **Family:** a family is defined by protocol-detector's `compare.family_of` (migration/parity/compare.py at e5c0f90,
  which takes the label before the first "/"). It is the same function that the gate-scope v2 exclusion check (#490) uses.
  F's frozen cases, removed rules and label token all cover exactly the labels whose family_of is F.
  Several sub-labels under one prefix make one family: for the exposure list, for the groups and splits, and for every
  KH family count (the pool, feasibility, and Day 4's clusters and selection).
- **Pool:** the unexposed reserve (Day 4 revision 5 §1b), minus the 3 Day 4 decision families and their shared-code
  clusters, which Day 4 consumes whatever its result (§1d; about 9 families at the KH's count of 14 Dec). It also excludes
  every family named in any earlier record, dev set, E2E-1, E2E-1b, dk3, dk4 or DK5. If Day 4 is NOT DECIDABLE, there is
  no counted run anyway (§B9).
- **Pool composition, known now:** after §1d, the counted pool holds only families with 10 to 20 frozen cases. Their
  positives in every split will therefore be almost all generated (§1, scope). The KH holds the list, and the public record gets counts only.
- **Structural feasibility**, applied to the whole pool before the draw, counts only, and never using any engine or arm
  output:
  - (a) The family's removed rules are inside L, by the frozen SCOPE_L.
  - (b) The split minimums of §B3 are met.
  - (c) The whole-family removal builds offline and leaves every other family's frozen answers unchanged on D0.
  - (d) The family is not exposed (§B0a, Day 4 revision 5 §1b).
- **Draw:** one family, chosen by the order sha256(salt || family id) over the feasible set. The salt is committed in the
  KH ledger before SCOPE_L runs. It is revealed to the CF after the draw, and the CF re-derives the draw.
- If no family is feasible, there is no draw. The report gives the counts.
- No redraw for any reason after the draw. A second family is spent only under a new Lee card.

### B3. Data and splits
**Grouping.** The Day 4 rule's NEAR, GROUPS and UNSEEN definitions are used unchanged:
- NEAR means Levenshtein distance at most 2.
- Groups are merged with the case-id stem, and each group goes to one side only.
- The split seed is fixed in the KH ledger first.
- Negatives are grouped and counted by group, within each negative family.

**Three disjoint splits, all grouped:**
- **Dev split, which the engine and the arms see:** at least 16 positive groups, plus the shared negative sets that
  every arm already sees.
  - Rows are stripped to {input id hash, transport, hex, label}: no source, no case id and no family_case (RT-0 F4).
  - The F label is an opaque token.
  - The engine gets no family name, no PROTOCOLS.md text about F, and no description of F's rules or constants.
- **Gate holdout split, read only by the gate:** at least 10 positive groups and at least 20 negative groups.
- **Scoring split, never shown to the gate or to any arm:**
  - At least 30 unseen positive payloads, in at least 10 positive groups.
  - At least 300 unseen negative payloads, in at least 30 negative groups, including any family that shares F's
    transport or port.
  - Labels come from the KH's records only.
  - Every number in §B6 points 2, 3, 5 and 6 is read here.

**Status rows** (rows whose reference label starts with "!", such as !unknown, !malformed or !incomplete):
- Any row whose reference label is not F is a negative for the false-positive count, "!" rows included. This is the same
  for every arm.
- Only identified other-family rows count toward the negative minimums (300 payloads, 30 groups, and the gate holdout's
  20 groups). A "!" row can never make a family eligible.
- Each "!status" is one pseudo-family for the grouping and split rules.
- "!" rows go through the same splits and the same negative control as every other row.

**Sources.** F's frozen cases come first. The KH may add generator traffic under these rules:
- It is the **same recipe** as Day 4 revision 5 §1c. That recipe was ledgered with its sha and the generator's sha by
  Mon 15 Dec 06:00 UTC, before SCOPE_L runs. It contains no detector call, and it is applied identically to every pool
  family.
- Builders never touch the recipe.
- A generated row must be a **new base payload**. A generated row within NEAR of a frozen row or a dev row joins that
  row's group and adds no group.
- The report gives the number of groups that come from frozen rows and from generated rows, per split.
- **Label source** (RT-1): no row in the gate holdout or the scoring split may take its label from running a detector
  that contains F's rules, because that label comes from the very rule being re-derived. Generated rows are labelled by
  their recipe. Detector-labelled rows may appear only in the dev split, and they are counted there separately.
- Known when this was written (RT-1, PR #485): on dev set 1, a profile learned on one row source recalled 56 of 82 rows
  from the other source, against 79 of 82 leave-one-stem-out. The report therefore gives recall per row source
  (frozen cases, generated) as well as pooled.
- Traffic is never added for one family after a count.

**Minimums are final.** They are fixed in this text before any pool census count, and they are never lowered after one.
- Known when they were fixed: the holdout thread split the frozen cases of the three dev set-1 families with the NEAR
  rule, over 3 seeds (PR #480, head b34be9a). It got 4 to 19 groups per family, and 48, 20 and 5 to 11 unique holdout
  byte strings. Frozen cases alone may therefore not meet these minimums.
- If no family meets them, there is no draw (§B9).

**Single-split fallback, decided now.** If no family meets the three-split minimums, but at least one family meets the
dev minimum plus scoring-split minimums used as one holdout, the run may proceed on that one holdout. The selection and
draw rules are unchanged. Under it:
- A pass is reported as **"PASSED on a holdout the gate saw (optimistic)"**, in the headline and in the table, and never
  as plain PASSED.
- The report gives the gate submissions and verdict bits per arm, with the cap (64 checks per gap) as their upper
  bound.
- Lee's card shows this fallback explicitly. It needs no further decision, and it is never chosen after a result.

### B4. Custody of the starting detector and of the engine
- **D0:** the frozen base with F's rules removed entirely: its validators, its registration, its family-only constants
  and its family-only tests. The removed tree carries no migration/fixtures rows for F.
- **Label token** (open item 1): the engine sees F only as an opaque token. The KH holds the mapping, and it is used only
  inside the gate. If that cannot be done, there is no run.
- **Catalog and content pack** (RT-0 F3): F's catalog profile, ports, description and aliases are blanked. Removal
  comments are neutral.
- **Custody check:** the KH checks the exported tree, and the CF then scans run_start. Both look for F's label, aliases,
  identifiers and catalog constants in every file the engine can see, in docs and git history too, not only in Go
  identifiers.
- **Constant-leak scan:** the KH lists F's distinctive constants (magic bytes, ports, fixed strings) from F's removed
  rules. The KH then scans the frozen engine, its library and **every store** of every arm for them. The CF gets the
  count and the result only. Any hit outside D0's shared code is VOID.
- **Allowlist mount** (RT-0 F2): the engine sees only its tree export, F's dev split, the shared negatives and its output
  directory. No protocol-detector clone and no dev_traffic folder is mounted. The KH runs a hash scan showing that no
  payload from F's gate holdout or scoring split occurs in any file the engine can read. A hit is VOID.
- **NOPACK route** (CF, 14 Dec 22:10Z): counted candidates change rule code only. Any candidate that touches pack.json,
  catalog.json or the content lock is refused. A pack or catalog entry for an admitted family is a later lock update,
  carded by Lee, outside the counted claim.
- No withheld-mode rules are mixed into the same run.

### B5. Arms and budget
The run has three arms:
- **The engine:** the Day 4 GO entrant, at its frozen sha.
- **The strongest baseline:** the best arm of the Day 4 evaluation, by that rule's ordering. It is fixed at Day 4 and
  never recomputed after the draw.
- **The negative control** (§B7).

All three run sequentially, one arm per process, under the same budget, the same dev split and the same gate. The arms
are never tuned on F.

**Supplied knowledge and engine settings.** The engine sees the dev split (§B3), the D0 tree export and the shared
negatives. Nothing else about F reaches it. The synthesis setting is `--synth auto`, under M1's Run.AUTO_RULE
(#503, 5cd3e4c), quoted verbatim (CF condition 5):
> "first iff one STRUCT-0 target with >=1 synthesis candidate and 0 staged dev rows answered with it by the anchor build"
- gap_kind is never read.
- Synthesis candidates are charged against the same cap as every other candidate.
- This order is SELECTED-ON from the wf-a diagnostic run, and the report says so.
- **Counted use of `--synth auto` depends on that change and is not yet available** (CF, 15 Dec). Today #503 refuses
  `synth` with the isolated gate, dev_run refuses it with `--gate isolated`, and the counted refusal list will name
  `synth` (follow-up to #499). Counted use needs a separate tier-2 change (full KH+CF review) that (a) allows only `auto` under the isolated
  gate, never `after` or `first`; (b) makes check_setup accept `synth == "auto"` only and require the per-gap
  `order_reason` record; and (c) feeds STRUCT-0 only F's dev split. Until that change is merged and cleared, Part B
  cannot run with synthesis on.
- **Transform menu rev 3** (#505, cda98c2d; SYNTH-B text via the PI, 15 Dec; #511 withdrawn): "js atom (menu rev 3), including
  mode lenient: JSON-specific designer knowledge, SELECTED-ON one dev family; keys_hex = key vocabulary learned from the
  dev split; lenient reuses the json atom's grammar (NaN/Infinity). Fitting: compile.fit_js on the positives decoded
  under the chosen (T,K,S) and mode. Offer rule for every entrant and arm: strict first; lenient only when no menu
  setting gives strict tv json on every positive, then the first (T,K,S) in menu order on which all positives pass the
  json grammar. No-menu arms get none."
- **STRUCT-0 js setting, declared before any counted use** (PI, 16 Dec; CF condition). The engine entrant and the
  STRUCT0-ALONE baseline both run with STRUCT-0 js ON (`struct0 --js`, compile.py cda98c2d, menu rev 3), as the js bullet
  above already implies. js-OFF records are disclosure only, never a selectable arm. Source: Baselines' dev freeze record
  /mnt/project-files/edv0/newproto_arms/dev_freeze_90ab4aeb/FREEZE_NEWPROTO_ARMS_DEV_90ab4aeb.md (adf742c3… at 16 Dec
  17:24Z; earlier versions 13b4149a… and 81baa9b6…; its output SHA256SUMS af7479d2… is unchanged; the counted freeze pins
  the final sha).

**Budget, the same for every arm:**
- **Primary cap, in counted meter units:** 64 charged checks per gap, under the frozen cap rule, unchanged. Each check is
  one candidate build plus its replays.
- **Meters:** builds and replays are metered (`--meters`) and reported, never estimated. Replays also stay under the frozen
  v8 head's replay call cap.
- **CPU backstop:** 10,000 CPU seconds per gap, which is twice the costliest gap the Engineer measured (4,842 CPU s),
  rounded up.
  - That figure comes from **single-site knockouts** (DK5 dev set, the prB OFF arm, acq_metrics.py, PR #476). A whole
    family may cost more.
  - An arm that stops on the CPU backstop is flagged **"cpu-capped"** in every table.
- **Whole-family dev evidence for the cap, cited without changing it** (Engineer CAP-1,
  /mnt/project-files/edv0/cap1/CAP1_RESULT.md, sha 98d717a1…; via the PI, 15 Dec). On a counted-shaped dev run (rev-2
  stack, go_only tree):
  - The gap's ledger CPU was 1,020 s and 1,045 s on wf-b, and 3,888 s on wf-a. That is 39% of the 10,000 s backstop, and
    acquisition took 3,647 s of it.
  - Every run used 63 of the 64 checks. The cap is reached, not exceeded.
  - The first synthesis candidate came at 302 s (wf-b) and 1,188 s (wf-a).
  - **Limits:** the drawn family may cost more than these two dev families. The checks cap is near-binding, so a
    candidate that would come after check 64 is never tried; the report states this beside any FAILED outcome.
  - The backstop is never raised after a result.
- **Charging:** an arm that hangs is charged the full cap. An arm found over the cap and not charged makes the run VOID
  (§B8).

### B6. Success (every point is needed; missing any one is FAILED, not a partial success)
1. **Admission.** The real isolated gate admits at least one change from the engine, under the approved B2 scope.
   - **Gate admission is not a quality bar** (CF ruling, 14 Dec 22:01Z). Gate v2 is a no-harm gate: it admits at a gain
     of at least 1, with 0 regressions and 0 false positives on its holdout. The quality bars (points 2 and 3) belong to
     UP-1 and are applied outside the gate. "Gate admitted" is never quoted as meeting the recall bar, in the report or
     on Lee's card. The quality bars are point 2 (recall) and point 3 (precision and the negative-share bound).
     Evidence (a diagnostic, not counted): the gate accepted a whole-family stage-4 diagnostic run (wf-a) at tp 4 of 25
     (fn 21) on the F holdout. The stripped-pack variant has not been run yet.
2. **Recall**, on the scoring split's unseen positive payloads: the F-labelled share must have a one-sided 95% exact
   Clopper–Pearson lower bound of at least **0.80**.
   - n = 30: 28 of 30 passes (LCB 0.805); 27 of 30 fails (LCB 0.761).
   - n = 40: at least 37 of 40 is needed.
   - Recall on F's frozen reference inputs is reported separately, as a disclosure.
3. **Precision**, on the scoring split:
   - TP / (TP + FP) must have a one-sided 95% exact lower bound of at least **0.85**. 28 TP with 1 FP fails (LCB 0.847);
     29 TP with 1 FP passes (LCB 0.851).
   - The F-labelled share of the negative payloads must have a one-sided 95% exact upper bound of at most **0.02**. At
     n = 300, 1 FP passes (UCB 0.0157) and 2 FP fail (UCB 0.0208).
   - n is stated with every bound.
4. **Zero regressions** on every other family's frozen cases. This is the gate's retention check, replayed by the KH on
   the final admitted detector. A wrong label on F's own frozen cases is also a regression (open item 2).
5. **Zero UP-1 false admissions**, measured on the scoring split.
   - A **UP-1 false admission** is an admitted change that, compared with its parent, does at least one of these things:
     it gains no positive F payload, it F-labels any negative beyond the bound in point 3, or it regresses any frozen
     case.
   - This count is never pooled with E2E-1 criterion v2 counts.
   - The negative control must also have no admission (§B7).
6. **Better than the strongest baseline**, which is pre-named.
   - The test is a one-sided exact sign test with p ≤ 0.05 on **payload groups** of the scoring split, with one outcome
     per group. A group is correct when every payload in it is labelled correctly. Both positive and negative groups
     count. The input-level count is reported beside it.
   - The counts that pass, at p ≤ 0.05: at least 5 discordant groups for the engine with 0 against (p = 0.031); 7 with 1
     against (0.035); 9 with 2 against (0.033); 10 with 3 against (0.046). If the baseline admits nothing, every
     positive group the engine gets right is discordant. With 10 or more positive groups the test is then easy to pass,
     and it should not be read as stronger than these counts.
   - The engine's recall must also be higher than the baseline's by at least **0.10**.
   - If the baseline admitted nothing, its detector is D0.
   - A tie, or any smaller lead, counts as failure.
7. **The CF recomputes** every number from the ledgers and gets the same values.

**How strict the bars are** (disclosure, computed exactly):
- If the true recall is 0.80, the recall bar passes with probability 0.044 at n = 30 (needs 28 or more) and 0.028 at
  n = 40 (needs 37 or more).
- If the true recall is 0.90, it passes with probability 0.411 and 0.423.
- If the true recall is 0.95, it passes with probability 0.812 and 0.862.
- The FP bound at n = 300 (at most 1 FP) passes with probability 0.963 at a true false-positive rate of 0.001, 0.773 at
  0.003, and 0.557 at 0.005.

So a profile has to be close to perfect on unseen payloads to pass.

**Scored field** (PI, 14 Dec 23:49Z): every F recall and precision number is scored on `final.application_protocol`,
the same field as gate v2's `label_of`. It falls back to `observation` when `final` is absent, and an input whose status
is not "identified" scores as "!" + status. An input with neither record scores as "!missing": it counts as a negative
and never as a positive. Serve's `client_protocol` is not scored, because it needs a catalog entry.
The product-facing name is the later catalog step, which Lee cards after an admission.

**One scoring read** (CF lines, adopted by the PI):
- Scoring is read exactly once, on each arm's **final admitted state**. That state is defined before the run as the state
  at stop: the budget exhausted, a cap reached, or the arm's own stop rule.
- No change is made after the scoring read. A second read is a new run, with a new Lee card.
- If an arm admitted several changes, only the cumulative final state is scored, never the best of them.
- The number of gate submissions, admissions and repairs per arm is reported next to every bar.
- **Repairs between gate submissions** (supporting rationale: Astra's #392 follow-up, comment 7707712311, shows that
  restarting a fresh confirmation after each repair can push the error above its nominal level). A resubmission after a
  repair is a new gate submission: it is charged against the same cap, counted and reported. No count, confirmation or
  bar is reset or restarted by a repair, and no confirmation read is taken between submissions. The only scoring read is
  the one above.
- Under the single-split fallback, the gate may have been probed up to 64 times per gap. So no confidence statement is
  made beyond "optimistic", and the headline carries the number of submissions.

Bars 2, 3, 5 and 6 are read on the final admitted detector: D0 plus all of the arm's admissions, in order. Bounds are
exact and one-sided, with no normal approximation. Outcomes within one family are not independent, so the sign test is a
pre-named decision line, not a population inference. The report says so. It also reports the number of gate
submissions, and verdict bits, that each arm drew from the gate holdout.

### B7. Negative control (inside the same counted run, in addition to the Day 4 permuted control)
- **It is a smoke test, not a falsifier** (Astra Q3, via the PI). An admission in the control fails the run (point 5).
  No admission does not show that the result is free of confounds, in particular source identity (see the limit below).
  The report never cites the control as evidence that the result is real.
- It uses the same engine, budget and gate. The real F inputs are removed from the control's dev split. The same number
  of inputs as F's dev split then carry F's token, drawn at random from the shared negatives only, so the control is a
  pure null.
- The seed is committed before the draw and is known to no entrant.
- **Limit:** it is one null run, not a shuffle distribution. A label shuffle cannot catch source confounding, for example a
  generator artefact shared by F's dev and scoring rows, so this control does not rule that out. Astra's proposal of at
  least 19 refitted shuffles, with p = (1 + #shuffled >= observed) / (B + 1), is not adopted for the counted run because of
  its budget cost. Whether the counted run adds it is decided at the next Day 4 revision. If Lee picks the generator option
there, with its 19 pre-gate shuffles, this control aligns with it by amendment, before the draw. The report states the
limit either way.
- The gate must admit nothing. Any admission in the control fails point 5. It also blocks any further counted use of the
  gate until the CF finds and clears the cause.

### B8. Outcomes, decided symmetrically, whichever way the result points
A finding at any time, before or after scoring, has the same effect on a PASS as on a FAIL.

**VOID**: the run carries no result, F is burned, and there is no rerun without a new Lee card. Any of these makes the
run VOID:
- A post-freeze change to the engine, an arm, the gate, L, CAND_L or SCOPE_L.
- Engine-side access to either holdout split, the KH custody, the sealed folders or F's documentation.
- A failed D0 custody check, run_start scan, holdout hash scan, or constant-leak scan.
- F's name or token mapping reached a builder lane before the freeze.
- The salt was committed after SCOPE_L ran, or the CF cannot re-derive the draw.
- An arm went over the cap and was not charged for it.
- The control's permutation seed was known to any entrant.
- Withheld-mode rules were mixed in.
- A ledger integrity failure.

**Naming after the freeze:** if F is named to anyone after the freeze but before the CF's recompute, it is a ledgered
disclosure, not VOID, because nothing frozen can change. Any change made after such a naming is VOID.

**INCONCLUSIVE**: F is burned, and there is no automatic rerun. Any of these makes the run INCONCLUSIVE:
- A gate ERROR verdict on any counted submission of any arm. This includes the control, because the control's result is
  part of point 5. The report names the arm.
- A determinism failure. This includes a replay whose cap state (checks, builds, replays, cpu-capped) differs from the
  first run's.
- An infrastructure stop not charged to an arm's budget.
- A field that §B6 needs is NOT RECORDED.
- The negative control was not run.
- A split fell below its minimum after the KH's deduplication.
- The CF's recompute differs. The differences are then listed.

**FAILED**: a valid run that misses any point of §B6. The report attributes the failure to a stage: synthesis, dev
check, gate, retention, scoring bars or the contrast.

**PASSED**: every point of §B6 is met.

### B9. Stop rules
In each case below, the report gives the furthest stage reached and does not narrow the claim:
- **Fri 18 Dec 12:00 UTC:** a Day 4 STOP or NOT DECIDABLE, or B2 not cleared. No pool family is spent.
- **Fri 18 Dec, before the card:** the v8 freeze, arms parity, gate trace or determinism check fails. No counted run.
- **No signature:** no draw.
- **No feasible family**, under either the three-split or the single-split minimums: no draw, and counts only are
  reported.
- **The week ends (Mon 21 Dec) before the CF's recompute:** the run is reported as unfinished, and no result is quoted
  until the recompute exists.

### B10. Reporting and amendments
- **The report** is counts only and names no family. It gives:
  - k of n with the exact bound for every bar, by payload and by group, each split by origin (frozen vs generated) with
    counts;
  - the per-arm table: admitted, UP-1 false admissions, regressions, checks, builds, replays, CPU, cpu-capped, and gate
    submissions and bits drawn;
  - the control's result;
  - the custody, leak-scan and hash-scan results;
  - the pool counts inside and outside L;
  - recall on F's frozen reference inputs, separately;
  - F's exact-answer match count on its frozen cases (open item 2);
  - the scope statement of §1;
  - every NOT RECORDED field.
- **Amendments** go in AMENDMENTS_UP1.md, one entry each with its date, author, reason and the sha of the file it amends.
  - Any amendment after Lee's signature needs a new card.
  - Any amendment after the draw is VOID unless the CF rules it editorial.
  - Minimums are never amended after a census count.

## Open items (for the CF and the PI). Items 1 and 2 block the run.
1. **Label token:** an opaque token whose mapping the KH holds inside the gate, or no run (§B4). **[D: CF ruling R1,
   WHOLE-FAMILY-1, gate lane]**
   - The report-side mapping from token to family is fixed before the draw.
   - R-C1 (whether the code route can be admitted at all) is closed for the NOPACK route on diagnostic evidence: the gate
     accepted the wf-a NOPACK candidate in a diagnostic run, not a counted one. The counted run still needs the
     isolated-gate trace on the v2 criteria under the new freeze (§B1 step 3).
2. **B2 gate scope:** today's retention check compares F's frozen cases by exact answer. A profile with the right label
   but other answer fields that differ would count as a regression, so admission would be unreachable by construction.
   - The proposed scope is label-level retention on F's frozen cases only. This is a **declared weakening**.
   - A wrong label there is still a regression, and every other family stays exact.
   - It needs a regression test comparing old-scope and new-scope verdicts on every existing case, the falsifier's
     review, a Lee card and the CF's clearance.
   - The report discloses F's exact-answer match count.
   - The KH's falsifier verdict on the gate-scope lane's minimal fix (KH-private exclusion list, opaque holdout ids,
     label-level retention for F) is pending. Until then this item stays open. **[D: KH, Lee, CF]**
3. **SCOPE_L:** defined on removed rules, and self-tested on the three dev families before the Thursday freeze.
   **[D: M1 lane, KH]**
