# Arms parity for `--replay-timeout-budget` (PR B, Option 2): plan, no code

This plan was written by the Loop lane on 11 Dec, before any build. Sources: main e391f2c4; SYSTEM run/edv0.py (`_scan`, lines 805 to 860); the arms code (research/baselines/agent_authored/e2e1_arms: arm_runner.py, evo_shim.py, dev_run.py, check_setup.py, accounting.py); ARMS_PARITY_PREP.md, including its CF notes. Dev only, R. Nothing here is a counted use, and no lever is chosen.

## 0. What kind of lever this is (CF point 3)
- It is **neither a reorder nor a membership change. It is a per-gap stopping rule.** The candidate lists and their order are unchanged.
- In SYSTEM it lives in `Run._scan`. After a candidate's dev check comes back with `trace.replay_timeout`, the gap's timeout tally goes up by one. At N, SYSTEM writes a `timeout_budget` record and the gap stops, even though cap remains.
- **The arms do not receive it today, and nothing reports that.**
  - arm_runner.py has its own per-item loop. It never calls `_scan`, so no `getattr` pass-through can bring the rule in.
  - In the arms, a timed-out dev check reaches `arm_runner` only as verdict UNKNOWN. That becomes the outcome `dev:unknown`, which is charged `candidate_verified` and fed to the table context. The loop then goes on until the cap.
  - `check_setup --plan-compare` compares only lists, so it would show the arms as equal to SYSTEM with the flag on.
  - This is the same hazard as PR C. That is why the PR needs its own stop test, not only a plan_compare.

## 1. Which arms need it
- All 8 searching arms run the one loop, `arm_runner._items`, so one change there covers them all: FRESH-M2, SPEC-FRESH, FRESH-STRONG, CONVENTIONAL, CONVENTIONAL-0u, CONVENTIONAL-FLAT, RECHECK-WITNESS and STATIC-SYSTEM-ORDER.
- NULL does no search, so nothing changes for it.
- **What counts toward N, as in SYSTEM:** only a candidate's own dev check whose replay timed out.
  - RECHECK-WITNESS's witness reruns do not count. Neither do the item-start rechecks. SYSTEM counts only its `dev_check` after a build.
  - A gate timeout already voids the run and is not part of this rule.
- **Arms-side edits** (a protected component: the Baselines owner and the falsifier OK it first; the CF note on ARMS_PARITY_PREP §2):
  1. evo_shim.py adds `dev_timed_out(cand)`. It reads `self._dev[edit]["trace"]["replay_timeout"]`, which the shared adapter already sets. This follows the pattern of `dev_submittable`.
  2. arm_runner.py: after the dev event, an item whose timeout tally reaches N gets a `timeout_budget` event (gap_checks n, timeouts, budget N) and an `abstain` with reason `timeout_budget`, then it stops. The outcome stays recorded in obs and the table, exactly as today.
  3. accounting.readout handles this abstain through its existing path: the outcome is `abstain_timeout_budget` and the item is not closed. Prefix replay is unchanged.
  4. dev_run.py and arm_operator.py add `--replay-timeout-budget N`, with no default. The value goes into out.json `run_meta` only when it is set.
  5. check_setup.py: runs that differ in the value are flagged. `--counted` requires the value to be explicit and equal across all arms, as `m2_max_candidates` is.
- **Arms freeze items that move** (v7 is already stale): `code_sha256` for those files and the tests, and `counted_setting` (one new driver value).
  - No list changes, so `conventional_table_T`, `static_history`, the dev_state ledgers, LOGO_TABLE_v2 and `strongest_baseline` carry over unchanged. The exception is section 3's run: if it shows any OFF arm hitting N timeouts on dev set 1, those items are re-derived by a procedure fixed before that run (CF point 4).
  - plan_compare is unchanged, since it compares lists only.

## 2. Flag-off byte-identical proof
1. **Unit tests** (arms tests/):
   - A fake adapter plants hung dev checks at chosen candidates.
   - With the flag off, the ledger JSON equals a golden ledger recorded from the CURRENT head on the same fake, byte for byte, for all 8 arms.
   - With N=k, the item's event list equals the off list cut right after the k-th timed-out dev event, followed by `timeout_budget` and `abstain`.
   - Untouched items are identical.
   - All existing arms tests and `--self-test` pass unchanged.
2. **Real flag-off identity:** one arms dev run per arm, at the pre-change head and at the new head.
   - Setting: dev set 1, the frozen counted setting, stub gate.
   - The two out.json ledgers must be byte-equal after a timing normalisation fixed in the runner before the run: it removes only cpu_s, elapsed_s and gate_cpu_s.
   - Dev set 1 shows 0 replay_timeout records in the SYSTEM ledgers checked (b6a, b6b, and the 11 Dec flag-on b6 run), so this proves only that the code path is inert. Step 1 proves the timeout path itself.
3. **plan_compare:** in both label modes, the output is byte-equal before and after (pc files sha-equal). This is cheap, and it confirms that no list moved.
4. **SYSTEM side** needs nothing new: b6 = b6d with the flag off is already shown on #425 (trees 545c46a5 and 6b6bf7eb).

## 3. One compared run (dev, DK5, under the harness mask)
- **Set and gaps:** DK5 is the only dev set with recorded replay timeouts (g05: 13 in SYSTEM OFF).
- **Arms and arms (settings):** CONVENTIONAL (the strongest baseline) and STATIC-SYSTEM-ORDER (the arm closest to SYSTEM's order), each at OFF and at N=3. That is 4 arm runs, on one tree, with the stub gate and the harness mask.
- **Wall cap:** fixed in advance at 8 h per arm run. A run that hits the cap is VOID and is never repaired.
- **What it tests, as predictions written before the run:**
  - **P1 (truncation identity, the main test).** For each arm, the N3 ledger equals the OFF ledger:
    - on every item with fewer than 3 timeouts in OFF, identical;
    - on every item with 3 or more, the OFF events up to and including the 3rd timed-out dev event, then `timeout_budget` and `abstain`.
    - This comparison is exact and deterministic. Its only caveat: a replay near the 300 s timeout could time out in one run and not the other. Any such case is reported per candidate, not hidden.
  - **P2.** Closures: N3 has no closure that OFF lacks. A closure that OFF reaches after its 3rd timeout and that N3 loses is reported as the lever's cost, with its count.
  - **P3.** Every arm/setting row on the 7 gaps other than g05 is identical, if those gaps have fewer than 3 timeouts in OFF.
  - **P4 (descriptive, not a pass condition).** The per-arm timeout count on g05 in OFF, next to SYSTEM's 13. The arms' timeouts may fall on different candidates than SYSTEM's, because their order differs.
- **Not tested:** wall time as a win (the load is unequal, as in the PR B A/B), any other N, any other set.
  - SELECTED-ON: N=3 and DK5 were chosen after run 6.

## 4. Order of work
1. The Baselines owner and the falsifier agree on which lane edits the arms files. Loop can send a patch.
2. The PR, with section 2 steps 1 and 3.
3. The CF reviews it.
4. The section 2 step 2 run and the section 3 run, each launched once from a CF-cleared runner.
5. A records PR.

Counted use still needs all of the following: a new SYSTEM freeze, an arms re-freeze, the CF's closure recompute, and Lee's prereg card.

## Addendum 1: the CF's 7 comments (14:07Z), written before any build. The text above stands except where this addendum changes it.
1. **Cross-item state (this changes P3 and the carry-over claim in §1).** Grep of main e391f2c4 shows which state flows between items within one arm run:
   - **(a) The online table `st.table`.** CONVENTIONAL and CONVENTIONAL-0u record each item's outcomes into it (arm_runner.py lines 246 and 251; CONVENTIONAL-FLAT does not). A stop removes item i's post-stop records, so the ORDER on later items can differ.
   - **(b) The clone.** `adapter.admit` changes it (evo_shim.py line 477). A stop cannot add an admit, but it can lose one (P2), and then later items run on another clone. Their M1 observation and their LISTS can then differ.
   - **(c) Not carried:** STATIC-SYSTEM-ORDER's history (frozen, "no carry", line 288), `st.witnesses` (a frozen input), and the per-item `gap_table`. `witnesses_seen` (evo_shim.py lines 274 and 422) is written and never read in the loop.
   - **New P3, declared before the run:** per arm, report on the items after the first stopped item (i) whether their candidate LISTS are identical, OFF against N3, as a count, and (ii) whether their pick ORDER is identical, as a count. A difference is a lever effect on the arm, not a bug. Only items BEFORE the first stopped item must be identical.
   - **"T carries over"** refers to the frozen inputs (table T as built, static_history and the dev_state). Those stay unchanged unless an OFF arm hits N timeouts on dev set 1. What changes under the lever is the run's online copy of T.
2. **Counting rule equality with SYSTEM:**
   - A timeout counts only when it comes from a CHARGED candidate dev check whose shared-adapter trace has `replay_timeout`. That is the same `dev_verify` path, with the same `replay_timeout_s` = 300 per call, in both SYSTEM and the arms.
   - Duplicates: SYSTEM skips a repeated diff uncharged. The shim drops byte-identical diff repeats before the arm sees the list (evo_shim.py line 22). So within an item each edit is built and checked at most once, no timeout is counted twice, and a timed-out replay is never cached.
   - The tally is per item, which is SYSTEM's per gap.
   - SYSTEM's post-REJECT continuation also stops on a spent budget. The arms have no continuation step, and a stopped item ends.
   - A unit test plants the same edit twice and checks that it is counted once.
3. **Conditional compared run (a rule fixed now):**
   - The 2 OFF runs (CONVENTIONAL and STATIC-SYSTEM-ORDER on DK5) go first, and timeouts are counted per gap.
   - An arm's N3 run starts only if that arm has a gap with 3 or more timeouts in OFF. Otherwise its row is reported as "not exercised", and only the unit tests stand for it.
   - No other arm is substituted after the OFF counts are seen.
4. **Golden ledgers:** recorded at the CURRENT arms code, before any edit, and committed as the PR's first commit. The equality test comes in a later commit.
5. **check_setup:**
   - If the flag is absent in every arm, it means off, and the existing counted settings stay valid.
   - The lever counts as ON only when the same N appears in every arm's run_meta AND in SYSTEM's run_start.
   - Any mix is an error.
   - Opt-in flags stay off in every compared or counted run other than this parity run.
6. **Protected edit:** the Baselines owner, the falsifier and the CF give their OK before the patch is applied. Loop's patch goes as a PR to the Baselines lane. Nothing here is a counted use, and v7 stays stale.
7. **P4** stays descriptive. The 8 h cap and VOID handling are unchanged. Wall time is not claimed.
