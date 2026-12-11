# Arms parity prep for the two levers under study (Baselines, report-only, code reading only, no edits)

Scope: the levers are (L-V) value ordering for constant replaces and (L-R) localization range widening. The question is what
each lever would need on the E2E-1 arms side under the CF arms-parity rule.

Sources read: the arms code at main 6eb431a4, which is byte-equal to the frozen arms code acc65ae4 (no arms commits since #393),
and SYSTEM's run/edv0.py, run/operators.py and run/localize.py at main 6eb431a4. Dev, R. No runs.

## 0. How the arms get SYSTEM's move space today
- arm_runner.py does not generate candidates. It orders the list that evo_shim.EvoShim.candidates (evo_shim.py:312) returns.
- That list is the adapter's M2 list plus SYSTEM's own `Run.operator_candidates`, called unmodified through
  `load_system().extra_lib` (evo_shim.py:165).
- With `--arm-localize both` (the counted setting), the M1 gap is first passed through SYSTEM's own `Run.localize`
  (`load_system().localize`, evo_shim.py:169).
- Both are called on a Run instance that `bound()` (evo_shim.py:115) builds without `__init__`. It sets only
  `ad, seed, labels, cap, checks, _wkeys, cur, localize_mode="add", use_length_knowledge=True`.
- Consequence: a change INSIDE those two methods, or inside operators.py and localize.py, reaches every arm with no arms edit.
- **The parity hazard:** SYSTEM's opt-in levers are read as `getattr(self, "<flag>", default)`. The bound instance has no such
  attribute, so the arms silently get the flag-OFF behaviour. A lever placed in `Run.acquire` (as threshold_search and
  route_search are, edv0.py:702-705) never reaches the arms at all, because the shim does not call `acquire`.
- **The catch:** `check_setup --plan-compare` (only_system / only_arm per gap) catches either case, but only if it is re-run with
  the lever ON.

## 1. Which arms units each lever would touch
| lever | where it would live in SYSTEM | arm_runner.py | other arms units |
|---|---|---|---|
| L-V as a pure reorder (same values, same per-literal cap) | `one_atom_replace` / `value_set_extend` value order, or `order_score` | **none**: FRESH-M2, SPEC-FRESH, FRESH-STRONG, CONVENTIONAL(-0u/-FLAT) and RECHECK-WITNESS key on atoms, kind, spec constants (membership only) and the salted hash. No key reads value position or lib_freq (policies.py fresh_key, spec_key, cond_key, strong_key, witness_key) | STATIC-SYSTEM-ORDER only: `sys_order` (evo_shim.py:184) reads `meta.lib_freq`, `OP.order_score` and list position. It follows automatically if the reorder is inside those; a new score term needs `sys_order` to call it |
| L-V that changes WHICH values are emitted (R2 dev-traffic field values, R3 same-file literals, R4 uncapped / a larger cap, or a reorder under the cap of 8) | `Run.operator_candidates` → `OP.one_atom_replace(..., max_values=8)` (edv0.py:338, operators.py:101) | none | none, if the change is unconditional inside operator_candidates/operators.py. If it is a flag or parameter: `bound()` must carry it, `dev_run.py` must take it, and `check_setup --counted` must assert it equal across arms (like m2_max_candidates). A per-literal cap becomes a fourth driver value |
| L-R | `LZ.family_sites` ranges / `Run.localize` (edv0.py:612), or the site `span` in operator_candidates (edv0.py:336), or M1's own site ranges (adapter) | none | none if unconditional (the adapter, LZ and operator_candidates are all shared). If it is a new `localize_mode` or flag: `bound()` hard-codes `localize_mode="add"`, so it needs a pass-through. `sys_order`'s `LZ.site_rank` tiering follows automatically |

## 2. Can the arms take it without a protected-component change?
- **Code: yes.** The arms-side edits that may be needed are `evo_shim.load_system.bound()`, `dev_run.py` (one CLI value, recorded in
  out.json) and `check_setup.py` (an equality assert). All of them are under research/baselines/agent_authored/e2e1_arms/, which
  is not a CI-protected prefix (research/ci/affected.py:38).
- Neither lever touches the gate, witness rechecks or admission, which the CF classes as verification (BUDGET_CENSUS note).
- **Not code:** a counted use changes the shared-move-space text of the E2E-1 prereg (§4: "SYSTEM's operator candidates are the
  move space of EVERY arm"), and the prereg is protected by name. That needs the falsifier's OK and Lee's card, as usual.

## 3. Arms freeze items that would move
- **Already stale for counted use, independent of these levers.** Arms freeze v7 (87409e87, awaiting CF stamp) binds the arms to
  SYSTEM 3cf192db. SYSTEM main has since moved (#399, #418, #421 and others), so a re-freeze is needed in any case.
- **Always, for either lever:**
  - `system_closure`: the run/edv0.py, run/operators.py and run/localize.py shas.
  - `move_space_byte_identity`: run/operators.py and run/localize.py are 2 of its 22 rows, and the adapter files are rows too
    if L-R goes there.
  - `arms_equality_line`: plan_compare in both label modes, with the lever ON.
- **Only if the lever changes the lists of dev set 1** (gaps G40745e2c, Ga7d0f865, Gd46b2932). These were built from arm runs on
  dev-set-1 lists, so the items below must be re-run rather than carried:
  - conventional_table_T
  - static_history
  - dev_state ledgers
  - LOGO_TABLE_v2
  - strongest_baseline (CONVENTIONAL, choice v4)

  If the dev-set-1 lists are byte-identical under the lever, they carry over as in v7.
- **Only if a shim, dev_run or check_setup edit is needed:**
  - `code_sha256` for those files and the tests.
  - `counted_setting`: a new driver value, given explicitly with no default.
- **Unchanged under either lever:** spec_regex, gate_root_rule, rid_fix, the review fixes (F-A, F1, F2).

## 4. The four value-order units under the arms' current order
| unit | recorded arm rows | how the arms score it |
|---|---|---|
| dk3:k2 (g02) | none (no arm was ever run on dk3) | **0 for every arm, any order.** E is not in SYSTEM's list: its value is library rank 31 for its literal, beyond the per-literal cap of 8 (S3_CENSUS addendum 2). The arms' list is that same list (shared generator), so no arm ordering can reach E. List identity on dk3 is by construction, not verified by a plan_compare on dk3 |
| dk5:k2 (g03) | none | **0 for every arm**, same mechanism (library rank 10 > 8) |
| set1:k3 (inferred = the third builtin dev knockout, true fix o2e753be34661be67, adds one value to a comparison; inferred from the builtin knockout order and set1:k1 being the registration-line knockout) | **yes**: arms dev runs, dev set 1 gap Gd46b2932c485305d (dev_84cab5c_localized/LOGO_TABLE_v2.md 57b9ee9e). SYSTEM head 84cab5c, localized, labels supplied, cap 40, stub gate, list 249 | CONVENTIONAL admits the true fix at 28 checks in-sample and 22 leave-one-gap-out. STATIC-SYSTEM-ORDER: 3 in-sample, abstain (39) leave-one-gap-out. FRESH-M2, SPEC-FRESH, FRESH-STRONG, CONVENTIONAL-0u and -FLAT abstain at 39. RECHECK-WITNESS abstains at 40. NOT comparable to SYSTEM's census row (E at 205 of 362, cap 64, head 81e043b8): different head, list (249 vs 362) and cap |
| dk5:k5 (g02) | none | not computed. SYSTEM has E at 296 of 3,860. The FRESH-M2 and SPEC-FRESH positions could be computed offline from the recorded list (they depend only on the list, atoms, the salt and spec constants). CONVENTIONAL's position depends on the outcome sequence, so it needs a replay. I did not do either |

Reading, counts only:
- For the two S3 units a value-order lever helps only if it changes membership (the cap or the value source). Membership changes
  reach every arm through the shared generator.
- A pure reorder changes SYSTEM and STATIC-SYSTEM-ORDER only. Under the parity rule that is SYSTEM's ordering policy (stated
  treatment (i)), not a move-space difference.
- n = 4 units from 3 sets; set1:k3 is the only one with arm rows, and those are at an old head.

## Addendum 1 (PI 17:28Z). The text above is unchanged except one redaction: the set1:k3 row now names no knockout family.

### A. dk5:k5 per arm: NOT computed (blocked on data access)
- DK5 run 6's list for gap g02 (head 81e043b8, tree fd835a82) is not in /mnt/project-files, and neither is its D0 clone. Both are
  in the M1-clustering lane's own container. Only rows and census summaries are shared.
- The S3 census addendum regenerated such lists offline on that clone. This container cannot do that.
- **Tool, written and self-tested:** step10/arm_positions.py.
  - It runs the frozen arms code itself: EvoShim.candidates for the mapping and arm_runner._next for the order. Table T and the
    STATIC history come from the frozen files.
  - It covers FRESH-M2, SPEC-FRESH, CONVENTIONAL and STATIC-SYSTEM-ORDER, the last through SYSTEM's own sys_order from load_system.
  - Its output is positions and counts only.
  - Its self-test checks FRESH-M2 against the policy key directly. The STATIC path was exercised on a synthetic list against the
    main edv0 tree.
- **What it needs:**
  - SYSTEM's pre-truncation list for g02 as the shim sees it: flags off, the M2 list, then the operator list, deduped by diff;
    each entry with candidate_id, diff, template and meta.
  - The target id o6113d419e2fef556, the gap's ev_kind and the gap's spec constants.
  - For STATIC: Run.localize's family_sites and unsupported_family.
  - The lane that holds DK5 run 6 can run it there:
    `E2E1_ARMS_DIR=<arms dir> arm_positions.py --list g02.json --edv0 <edv0 tree of the run> --cap 64`
- **Assumption in every number it prints:** each pick before E fails its dev check. All 62 of SYSTEM's checks on g02 were INVALID,
  so this is consistent with the record but not a fact for candidates SYSTEM never built. CONVENTIONAL's position depends on it,
  because its table conditions on outcomes.

### B. set1:k3: what CONVENTIONAL's order did differently (code and recorded rows only)
- **The key** (policies.cond_key):
  - It is the estimated failure probability of the candidate's edit KIND, given the outcomes so far in this gap, from the frozen
    table T. Table T is built from the development runs of three value-blind arms on dev set 1, with a Laplace prior and back-off.
  - Ties go to fewer atoms, then the salted hash.
  - It ranks edit kinds only. It never looks at the value, the site or the library frequency, and inside a kind the order is
    hash-random.
- **The recorded leave-one-gap-out sequence** (the table without this gap's 3 logs; 24 picks, 22 checks: 1 M1 observation,
  20 dev checks and 1 submission; 4 build failures are not charged):
  - Picks 1-5: one registration-kind candidate, 2 bounds, 2 disjuncts. These are small kinds that T rates less likely to fail.
  - Picks 6-24: 17 value-set extensions and 2 one-constant replaces. The true fix, a value-set extension, is pick 24.
  - In-sample: picks 1-7 are bound, replace, bound, bound and 3 disjuncts; then mostly value-set extensions; the fix is pick 30,
    at 28 checks.
- **Why the value-set tier comes before the replace tier.** Replaying T along the recorded outcomes:
  - With an empty history, a one-constant replace is rated less likely to fail than a value-set extension (0.875 vs 0.970).
  - After two "dev:invalid" outcomes the context flips: one-constant replace 0.957, value-set extension 0.917.
  - From then on CONVENTIONAL walks the value-set tier before returning to replaces. It goes back to a replace only after a build
    failure changes the context.
  - The one-constant replace kind is by far the largest kind in these lists (568 to 2,075 per gap on the dk3 and dk5 gaps, from the
    S3 census; not recorded for this gap). So putting it after the value-set tier skips most of the list.
- **SYSTEM's order** (run/edv0.py Run.acquire, unchanged in form since 84cab5c):
  - Family-site tier first; then the template's conditional admit rate on SYSTEM's own history × 1e6, plus library frequency.
  - It has no outcome-conditioned context within a gap.
  - The like-for-like recorded row is STATIC-SYSTEM-ORDER (SYSTEM's order on the frozen dev history) at the same head 84cab5c, the
    same cap 40 and the same list: leave-one-gap-out, it did NOT reach the fix in 39 checks, where CONVENTIONAL needed 22.
  - In-sample it needed 3, but its history then contains this gap's own accept.
- **How much the different head and cap could explain:**
  - Cap: none of the order difference. A cap changes only whether a position is reached, and SYSTEM's position 205 is beyond both
    40 and 64.
  - Head: the list grew from 249 to 362 (+45%). If CONVENTIONAL's value-set tier grew in proportion, pick 24 would become about 35,
    still inside 64. This is an estimate, not a measurement: arm_positions.py on set1 dry-run 4's list would measure it, and that
    list is in the same lane's container.
  - The same-head comparison above shows the order difference without any change of head or cap.
  - SYSTEM's 205 at the new head uses SYSTEM's live run history, not the frozen one, so it is not the STATIC row either.
- **Caveats:**
  - n = 1 gap.
  - T is dev-derived from this same 3-gap set. Leave-one-gap-out removes only this gap's logs; the other two gaps' logs stay (R).
  - Stub gate; dev only; counts only.

## Note after the CF review (CF read the 17f1ef44 version; the text above is unchanged)
- **Correction to section 2.** "Not a CI-protected prefix" is not the test. The frozen arms are a protected component under the
  project rules, so any change to bound(), dev_run.py or check_setup.py is an arms change. It needs the baselines owner's and the
  falsifier's OK first, even though CI does not guard the path.
- **Rule for any lever PR (CF point 1).** The PR ships a test that runs plan_compare in both label modes with the lever ON and shows
  only_system and only_arm empty, or states the difference. The PR body says where the lever lives and whether the arms receive it.
- **Any plan states which of the two cases the lever is (CF point 3).** A pure reorder changes SYSTEM and STATIC-SYSTEM-ORDER only.
  A membership change reaches every arm.
- **Re-runs (CF point 4).** If the dev-set-1 lists change, the arm-derived items are re-run from a procedure fixed BEFORE the re-run.
  Re-running strong baselines on changed lists after seeing results would be a tuning step. Re-run cost: about 20 dev runs, each
  about 3,000 CPU s (LOGO table column A).
- **Wording (CF points 5 and 6).**
  - set1:k3's identity is inferred, so every statement about it is inferred.
  - The "0 for every arm" result on dk3:k2 and dk5:k2 holds by construction (the shared generator). It was not verified by a
    plan_compare on dk3 or DK5.
- **Freeze (CF point 7).** The stale v7 freeze already blocks any counted use, and nothing is stamped.

## Correction (11 Dec, CF flag 06:07Z)
The per-step T estimates in Addendum 1 (0.957 / 0.917) were replayed on a static T, without the online update arm_runner makes.
They are approximate. The recorded pick counts stand. See CORRECTION_ARM_POSITIONS_CONVENTIONAL.md.
