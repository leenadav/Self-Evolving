# Correction record: CONVENTIONAL positions from the draft arm_positions.py (Baselines, 11 Dec; CF flag 06:07Z)

**The defect.** The draft tool step10/arm_positions.py (sha 8a818220) did not update CONVENTIONAL's table T online after each
failed pick, as arm_runner._run does (`st.table.record(kind, obs, True)`). It also did not update the within-gap table
(`gap_table`). The runner-equivalence test in PR #424 caught this: one toy pick came out 14 where the runner gives 13.
The fixed tool is #424's arm_positions.py (head dcf63765). Its step-10 copy is step10/arm_positions_v2.py (sha 5292cf20, which
adds only an E2E1_ARMS_DIR override).

**Values affected.** Until each one is re-run, label it "draft tool, T not updated online":

| file | value | status |
|---|---|---|
| SET1_K3_ARMS.md | CONVENTIONAL pick 95 (checks 97) on set1:k3 | NOT RELIABLE; re-run pending (the list is in the M1 lane's container) |
| VALUE_ORDER_CENSUS.md Addendum 2 | CONVENTIONAL pick 1,242 (checks 1,244) on dk5:k5 | NOT RELIABLE; re-run pending (same) |
| ARMS_PARITY_PREP.md Addendum 1 | per-step T estimates 0.957 / 0.917 (set1:k3, old head) | APPROXIMATE: replayed on a static T. The recorded picks 22/24 and 28/30 come from the runner's own logs and stand |

**Values that stand.** STATIC-SYSTEM-ORDER, FRESH-M2 and SPEC-FRESH do not depend on the outcome sequence, so their values
stand: set1:k3 1 / 323 / 323, and the dk5:k5 rows of VALUE_ORDER_CENSUS Addendum 2.

**Re-run.** Use the same lists, the same assumption and the same command, with arm_positions_v2.py in place of the draft, and
record the CONVENTIONAL rows here. FRESH-STRONG is now also covered.

Dev, R, report-only.

## Re-run by the M1 lane (11 Dec 06:36:42Z, clock), arm_positions_v2.py 5292cf20, self-test ok
Same lists (set1:k3 rebuilt list 3a3b2ed0; dk5:k5 list 41740dfa), same assumption, cap 64, salt e2e1-dev-salt-0, arms code = freeze v7
via E2E1_ARMS_DIR, --table conventional_table_T_dev1.json, --history static_history_dev1.json.
| unit | arm | draft (8a818220) pick / checks | v2 pick / checks | within 63 |
|---|---|---|---|---|
| set1:k3 | CONVENTIONAL | 95 / 97 | 85 / 87 | no |
| dk5:k5 | CONVENTIONAL | 1,242 / 1,244 | 1,000 / 1,002 | no |
Unchanged, as stated above: set1:k3 STATIC 1, FRESH-M2 323, SPEC-FRESH 323; dk5:k5 STATIC 280, FRESH-M2 784, SPEC-FRESH 784.
New arm FRESH-STRONG (not in the draft): set1:k3 95 / 97; dk5:k5 1,242 / 1,244. set1:k3 remains in-sample for STATIC and table T
(dev-1 files on dev set 1). Dev, R, report-only, n = 1 each.
