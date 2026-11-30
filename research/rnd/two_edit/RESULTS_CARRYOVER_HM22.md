# RESULTS_CARRYOVER_HM22: use-time near-miss guard (demo pool, H-M-22)

Prereg: PREREG_CARRYOVER_HM22.md, pushed at 13:34:12Z (854c98f) before the run. Output: results/carryover_hm22.json,
including the guard log. Demo only and post hoc, so this is a consistency check.

| Arm | Correct uses c2–4 | Wrong uses c2–4 | Before H-M-22 |
|---|---|---|---|
| Carry | 2 | **0** | 2 correct, 1 wrong |
| Unguarded | 2 | 0 | 2 correct, 1 wrong |
| Placebo | 0 | 0 | 0, 0 |

Guard log (Carry arm; the Unguarded arm is identical):

| Target, label | Atom | \|C_t\| | Accepted in C_t | Admitted |
|---|---|---|---|---|
| t2e855136c1cc, marl | `_u8(m,1) - (len(m)-5) in (0,128)` | **0** | 0 | no |
| te253fe94fe1b, flint / garnet | td73 mask atom | 14 / 12 | 0 / 0 | yes |
| t68f9f1e7cf22, cobalt / cedar | td73 mask atom | **4** / 13 | 0 / 0 | yes |

## Predictions

| | Prediction | Outcome |
|---|---|---|
| Q1 (0.65) | wrong t2e use removed | **Hit, by the size condition**: \|C_t\| = 0, so this is an abstention, not discrimination |
| Q2 (0.55) | both correct uses kept | **Hit**, but t68f's cobalt site has \|C_t\| = 4, exactly at the threshold |
| Q3 | placebo 0 uses | Hit |

## Reading

The rule did what it was built for on demo. It did so for the same reason as the wrong offset shift in M14 §5: the
wrong use had nothing to exclude. The correct uses excluded every near-miss (0 of 4 to 14). No case on demo tests the
rate condition (1/16) at use time, so a fresh pool must test it. One of the two correct uses sits on the size boundary,
so c₀ = 4 is not a comfortable margin. The fresh-pool amendment should report |C_t| for every use, not only
admit/reject.
