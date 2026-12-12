# #443 arms parity: DK5 compared run (dev, R, SELECTED-ON: N = 3 and DK5 were chosen after run 6; no counted use, no lever chosen)
- Runner: arms_dk5_runs.py ac018e1e (CF-cleared). Ledger: prB_arms/ledger.jsonl (file sha 1493a90d), one line per mode.
- Code: main 035f8f77 (#443, #444 and #445), worktree detached.
- State label: "dev-derived state, in-sample (set 1's state, DK5 dev), R".
- Outputs: prB_arms/out/. CONVENTIONAL OFF is f865dacaa745173a, STATIC-SYSTEM-ORDER OFF is b5a041a40510aaa2, and STATIC-SYSTEM-ORDER N3 is ae8c6b69484ffaa4.

## Custody
| mode | clock (wrapper) | void | survivors | rc | forbidden | tree check (expect_d0_tree equal) | free GB |
|---|---|---|---|---|---|---|---|
| off (2 arms concurrently, 4 cores) | 20:28:18Z–22:12:53Z | none | 0 | 0, 0 | 0, 0 | equal, equal (0b52fb427a60c8b8…) | 47.4 → 37.8 |
| n3 (1 arm, alone) | 22:17:07Z–23:10:10Z | none | 0 | 0 | 0 | equal | 47.3 → 43.5 |

- The first n3 launch at about 22:16Z was refused by disk_ok (under 40 GB free), before any run started. I deleted the OFF work dirs, keeping the out.json files, and relaunched.
- Run wall_s: CONVENTIONAL OFF 3,708; STATIC-SYSTEM-ORDER OFF 6,274 and N3 3,182. The load was unequal (OFF shared the box with CONVENTIONAL; N3 ran alone), so wall time is not claimed.

## OFF census (three counts, as fixed in the runner)
| arm | PRIMARY replay_timeouts_by_item (searched gaps) | UNKNOWN and not submittable | replay cost entries ≥ 290 s (run total) | admitted | N3 |
|---|---|---|---|---|---|
| CONVENTIONAL | 0 / 0 / 0 / 0 | 1 / 1 / 1 / 0 | 0 | none | **not exercised** |
| STATIC-SYSTEM-ORDER | G6e9b0d4c78768505 = 9, the other 3 = 0 | 18 on G6e9b0d4c78768505 | 9 (agrees with PRIMARY) | G4e01b53c6dd84d51 | **eligible** |

- P4 (descriptive, different runs; different order and state): STATIC-SYSTEM-ORDER has 9 timeouts on one gap, against SYSTEM's 13 on run 6's g05.
- UNKNOWN-and-not-submittable overcounts timeouts here (18 against 9), so it is not a usable proxy on DK5.

## N3 against OFF (STATIC-SYSTEM-ORDER)
- **Runner compare(), reported unchanged:**
  - item order equal;
  - P1: 2 items identical; 3 items DIFFER at index 2 on key `acquisition_cpu_s` only; the stopped item NOT DETERMINED (PRIMARY 9 ≠ 18);
  - P2: lost_to_stop none (OFF admitted G4e01b53c6dd84d51, N3 admitted the same);
  - P3: of 3 items after the stop, LIST equal 3/3 and ORDER equal 3/3.
- **Every differing key, over all events, under the runner's normalisation:**
  - outside the stopped item, only `acquisition_cpu_s`, which is the CPU seconds of candidate acquisition in the `generate` event (a timing field the normalisation did not list);
  - in the stopped item, the stop itself, plus `acquisition_cpu_s` (471.0 s OFF, 503.0 s N3).
- **P1' (declared after OFF, before n3: file mtime 22:15:21Z, n3 started 22:17:07Z by the clock; P1_PREFIX_RULE.md bbf0dcbf):**
  - n3 PRIMARY on the stopped item is 3, and the stop record says replay_timeouts 3, budget 3, gap_checks 32;
  - the n3 item has 67 events: a 65-event prefix plus timeout_budget and abstain;
  - **as declared** (seq, cpu_s, elapsed_s and gate_cpu_s dropped), the prefix is **not byte-equal** to OFF's first 65. The only key that differs is `acquisition_cpu_s`;
  - **with `acquisition_cpu_s` also dropped** (a reading chosen after seeing the result, so R), the prefix is equal, and all 8 other items are identical.
- **The three readings side by side (no plain "parity PASS"):** runner compare() P1 NOT DETERMINED (stopped item) and 3 items differ on `acquisition_cpu_s` only; P1' as declared NOT PASS (`acquisition_cpu_s`); P1' with `acquisition_cpu_s` dropped PASS, R, chosen after seeing the result.
- So the stop cut STATIC-SYSTEM-ORDER's run at the 3rd timeout: 32 checks instead of OFF's 63 (OFF ended that gap with a budget abstain at 63 checks). It lost no closure. Apart from the one CPU-timing field, nothing else in the run changed.

## Not checked
- The other 6 searching arms in a real run.
- Any other N or set.
- Wall time as a win.
- The other 7 arm/mode pairs of the plan (no census exercise) and the 6 other arms' flag-off identity (toy golden only).
- No claim about admission, other gaps or the detector: one gap, one arm, in-sample set-1 state, descriptive only.

## CF
Accepted 11 Dec 23:16Z after re-deriving the counts from the out files (ledger 1493a90d; out shas f865daca, b5a041a4, ae8c6b69).
