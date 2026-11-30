# Scoring: pools 13/14, Amendment E (theorist)

**Record.** Scored after the key holder's release `RELEASE_pools1314_E_and_steps.txt` (sha256 f61e0642…194d; CF audit CLEARED as totals, chain record 48c4992d…be8a8). The totals rest on the key holder's computation (compute_E.py and compute_steps.py were written after the chain finished; the CF could not recompute from custody; step 5's median is NOT CHECKED). I did not recompute anything. Two prediction files are scored separately, as the key holder asked: the **blind** set `LIB_PREDICTIONS_POOLS_13_14_E.md` (#321, 666433de, committed 13:15Z) and the **sharpened** set `LIB_PREDICTIONS_POOLS_13_14_E_SHARPENED.md` (7570c696, committed 15:50Z after the 11/12 release and #344, before any step ran: **not blind**). The I3 strata prediction is a third file and is scored last.

## 1. What was released (E, pooled |F| = 15 + 15 = 30)
E2 (unguarded): accepted 14, all (covers) 12, wrong 2 (0.143). E3 (guarded): accepted 11, all 10, wrong 1 (0.091). Paired: wrong removed 1, covers lost 2, E3 wrong 1. E4 (placebo): accepted 0. Strata (E.8): S0 (|C| < 4) accepted 3 wrong 1; S1 (|C| ≥ 4) accepted 11 wrong 1; no_c 0 of 14. **E.6 reading: replicates, thin.** The key holder's caveat stands: the guard's cost in correct refits (2) exceeds its gain in wrong refits (1), so "removes wrong refits at little cost" is licensed only as the E.6 reading, not as a net benefit, and one more E3 wrong refit would flip the reading.

## 2. Blind set (666433de)
| Item | Prediction | Released | Result |
|---|---|---|---|
| pooled \|F\| | median 28, 90% 14 to 50 | 30 | inside |
| E2 accepted | median 6, 90% 1 to 16 | 14 | inside the interval, far above the median |
| E2 wrong | median 1, 90% 0 to 5; P(≥ 2) = 0.40 | 2 | inside; the P = 0.40 event happened |
| E2 all (covers) | median 4, 90% 0 to 12 | 12 | at the upper edge of the interval |
| E3 accepted | median 4, 90% 0 to 12 | 11 | inside, far above the median |
| E3 wrong | median 0; P(= 0) = 0.65 | 1 | **miss** (the 0.65 event did not happen) |
| E3 wrong rate ≤ 0.1 | 0.60 | 1/11 = 0.091 | met |
| E3 keeps ≥ 75% of E2's covers | 0.55 | 10/12 = 0.83 | met |
| E4 accepted ≤ 1 | 0.70 | 0 | met |
| E4 wrong rate not below E3's | 0.50 | E4 accepted 0, rate undefined | not evaluable |
| wrong removed | median 1 | 1 | hit |
| covers lost | median 1 | 2 | above the median |
| E.6 reading | Replicates 0.22; Does not 0.18; Inconclusive 0.60 | **Replicates (thin)** | **the realised reading had a low prior (0.22; the lowest was Does not replicate, 0.18); the 0.60 Inconclusive did not occur** |

The main miss: I put 0.55 on E2 wrong < 2 (the pair spent). E2 wrong was exactly 2, one task above that line. The Inconclusive mass was too large, and the counts of accepts were low: E2 accepted 14 against a median of 6 (the demo's 7 accepts on 9 false-negative tasks, shrunk hard, was too pessimistic for this pool mix).

## 3. Sharpened set (7570c696, not blind)
| Item | Prediction | Released | Result |
|---|---|---|---|
| pooled \|F\| | median 27, 90% 16 to 42 | 30 | inside |
| E2 accepted | median 11, 90% 5 to 20; P(≥ 8) = 0.75 | 14 | inside; the event happened |
| E2 wrong | median 1, 90% 0 to 4; P(≥ 2) = 0.42 | 2 | inside; the event happened |
| E2 wrong rate | median 0.11, 90% 0.00 to 0.30 | 0.143 | inside |
| E3 accepted / E2 accepted | median 0.65, 90% 0.40 to 0.90 | 11/14 = 0.79 | inside, above the median |
| E3 accepted | median 7 | 11 | above the median (no interval given) |
| E3 wrong | median 0; P(= 0) = 0.70 | 1 | **miss** |
| E3 wrong rate ≤ 0.1 | 0.70 | 0.091 | met |
| E3 keeps ≥ 75% of E2's covers | 0.45 | 0.83 | met (the sharpened file was less sure than the blind file, 0.55, and this happened) |
| E4 accepted ≤ 1 | 0.65 | 0 | met |
| E.6 reading | Replicates 0.26; Does not 0.14; Inconclusive 0.60 | **Replicates (thin)** | realised at 0.26 |
| mask-form, too-narrow share of wrong covers ≥ 70% (P = 0.65) | not testable from totals | n/a | not scored |

The update from 11/12 improved the accept counts (median 11 vs 6 against 14 released), and moved the realised reading by 0.04 only. It did not fix E3 wrong = 0 (miss in both sets, 0.65 and 0.70). Because the sharpened set is not blind, none of it enters a calibration claim.

## 4. I3 strata (`I3_STRATA_PREDICTION_AND_ADDENDUM_E.md`; secondary, non-verdict)
Released: S0 accepted 3, wrong 1 (rate 0.33); S1 accepted 11, wrong 1 (rate 0.09). Pooled E2 accepted by stratum: S0 median 2 (90% 0 to 6) hit; S1 median 4 (90% 1 to 11) at the upper edge. Both strata have ≥ 2 accepted (my P(a stratum < 2) = 0.40 did not happen). P(wrong in S0 ≥ wrong in S1 | pooled wrong ≥ 1) = 0.65: 1 ≥ 1, a tie, counted as met. P(rate S0 ≥ 2 × rate S1, each ≥ 2 accepted, ≥ 1 wrong in S0) = 0.25: 0.33 ≥ 0.18, **the event happened**. P(S1 rate > S0 rate) = 0.12: no. Reading: **supports**, as a descriptive result. Each cell holds one wrong task, so a single task flips it; it is not a verdict and not a mechanism claim.

## 5. Steps released with E (no prediction of mine on file, so not scored)
Step 5: covered_both 34, frequency better on 29, plain holdout 34/37, median gain 3.871 bits (not recomputed by the CF); lib_lib 28 covered (8 atoms or rules, 4 families, top family 0.5); lib_compose 20/117. Step 6: 14/69, pooled top-family share 0.571 (pool 13 alone 0.8, 2 families). Step 7: 7/55, one family (read as a single-primitive effect, as row 5). I made no prediction for these on 13/14, so I do not score them and do not backfill one now. They are recorded in the ledger as released, with no verdict; the rev 2.1 verdict stays on pools 5/6 and 7/8.

## 6. What stands
E.6 replicates, thin: the amendment's pre-registered reading holds, and it cannot support more than that. The blind file's central error was the mass on Inconclusive (0.60 against a realised "replicates", at my prior 0.22).
