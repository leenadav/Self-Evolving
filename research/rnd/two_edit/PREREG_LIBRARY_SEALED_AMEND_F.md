# Amendment F to PREREG_LIBRARY_SEALED: carry-over across cycles and the use-time guard (math lane, H-M-22 use-time)

**F0, DRAFT for CF review. Not frozen; do not merge before CF clearance.** (30 Nov 2026.) It amends
`PREREG_LIBRARY_SEALED.md` rev 2.1 after Amendments A (A3), B (B1), C (C1), D (D1) and E (E1, fe1a300a…). It adds
**steps F1 and F2**. It changes nothing in rev 2.1 or in A to E.

**Name.** E.6 already uses "H-M-22" for the *promotion-time* near-miss guard. The Theorist's note
(`research/theory/predictions/HM22_USE_TIME_GUARD_PREDICTIONS.md`, #325, and its scoring in #326) uses "H-M-22" for the
*use-time* guard tested here. To keep the two apart, this amendment calls the use-time rule **H-M-22u**. The research
record should number it H-M-23. The CF may choose the name.

## F.1 Why (motivation only)
All runs were on the demo pool, each with its prereg pushed before launch:
- `RESULTS_CARRYOVER.md`: atoms promoted by the guarded host refit in one block of chains were reused in later blocks.
  In cycles 2 to 4 there were 2 correct uses and 1 **wrong** use. The wrong use was an atom correct at its source task
  and wrong on another task.
- `RESULTS_CARRYOVER_HM22.md`: with the use-time guard there were 2 correct uses and 0 wrong. **The wrong use was
  removed by the size condition (|C_t| = 0), not by the rate condition.** One kept use had |C_t| = 4, exactly at the
  threshold. The rate condition (1/16) never bound.

The use-time rule was written after seeing the one wrong use, so the demo is **motivation, not evidence**.

## F.2 Pools
F uses a pair **only if it is drawn after F's merge commit and after E's pair**. Pools 1 to 12, and the pairs of D and
E, are never used for F, not even descriptively. The custody record follows E.2: the freeze sha, the merge commit, the
drawing commitments and the order of the draw. The pair runs rev 2.1 steps 1 to 5 and A steps 6 and 7 first, under
their rules, then E step E1 (anatomy) only, to build F's inputs. E2 to E4 are not run on F's pair. The contamination
rule of rev 2.1 §6 applies.

## F.3 Frozen code (sha256; final shas are restated at freeze)
- `carryover_f.py` `aca07aecbc3bc800e0d80df0df30dd9d285c3d94f75411b5662c24cb401d076a`
- `carryover.py` `4fe411ae4d0704779b49a59c17f1489645d5a906b3bcfd7abac7f05ffef3c9a3` (blocks, USE step, placebo)
- `carryover_usetime.py` `32dc712099059d7a59115959979fe685b672412d17a4dd7d4058547b3168aafd` (use-time guard: CMIN 4, RATE 1/16)
- `host_refit_guard2.py` `ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d` as E.3, and its imports at E.3's shas; `open_anatomy.py` as E.3.

No library is read. Self-tests pass under `python3 -B` and `python3 -I -B`. On demo, `carryover_f.py` reproduces both
demo results exactly: carry 2 correct and 1 wrong; carry_g 2 correct and 0 wrong; paired: 1 wrong removed, 0 correct
lost.

## F.4 Steps (after A step 7 and E1; same jail and `env -i python3 -B <script>` as E.4)
- **F1.** `open_anatomy.py --pool P --open-from lib_replace_t_P.json --out anatomy_f_P.json` (E1's command, F's file).
- **F2.** `carryover_f.py --pool P --open-from lib_replace_t_P.json --anatomy anatomy_f_P.json --out carry_f_P.json`.

Each pool runs on its own. Blocks are the pool's chains sorted by id in 4 blocks of ceil(n/4). Promotion uses only
training probes, plus the source task's holdout pass, as in the design. Arms:
- **carry** (no use-time guard);
- **carry_g** (H-M-22u), sharing carry's promoted atoms;
- **placebo** and **placebo_g** (literals permuted, seed 20261130);
- **base**.
The script refuses to overwrite `--out`.

## F.5 Release (totals only, per pool and pooled, cycles 2 to 4)
For each arm:
- the number of open tasks;
- correct uses (training and holdout pass);
- wrong uses (training pass, holdout fail);
- candidates checked.

For carry_g and placebo_g:
- guard evaluations and admitted;
- **rejected by size (|C_t| < 4)** and **rejected by rate (|C_t| ≥ 4, more than 1/16 accepted)**;
- **the |C_t| of every admitted use, as a sorted list of integers.** This is not per-task text and names no task.

**Paired counts, carry_g against carry** (same promoted list, so carry_g only removes):
- wrong removed;
- correct lost;
- wrong added (must be 0, as a consistency check).

The release also gives the sha256 of each output. It gives no per-task row, atom or fix text.

## F.6 Predictions and readings (secondary; not part of the rev 2.1 or A to E verdicts)
The predictions are the Theorist's (#325 and #326), unchanged:
- P4: wrong uses with H-M-22u ≤ half of those without, given unguarded wrong ≥ 2 (0.50).
- P(unguarded wrong ≥ 2) = 0.35.
- P5: correct uses with H-M-22u ≥ 0.75 × those without (0.55).
- P(a wrong use with |C_t| ≥ 4) = 0.25.
- P(the rate rule binds at least once) = 0.20.
- P(at least 1/3 of guard evaluations reject on size) = 0.45.

Readings, pooled:
- **Supports:** carry wrong ≥ 2, carry_g wrong ≤ floor(carry wrong / 2), and carry_g correct ≥ 0.75 × carry correct.
- **Does not support:** carry wrong ≥ 2 and carry_g wrong ≥ carry wrong; or carry_g correct < 0.5 × carry correct with
  carry correct ≥ 4.
- **Inconclusive** otherwise, including carry wrong < 2. Inconclusive is final for F.

**What a "Supports" can claim (pre-stated, #326).** If rejected-by-rate is 0, only the size rule ("abstain when the
target has fewer than 4 near-misses") may be claimed. The rate condition is then untested, and no claim is made about
it. The rate rule may be claimed only if rejected-by-rate ≥ 1 and the paired wrong-removed count includes at least one
of those rate rejections. That requires the per-use pairing inside the custody record. The release then gives only the
count of rate rejections among wrong removed.

**Power limit, accepted knowingly.** The demo had 1 wrong use in 14 open tasks of cycles 2 to 4. A fresh pair will
likely give carry wrong < 2, and then the reading is Inconclusive (about 0.65, per the Theorist). If carry has fewer
than 3 uses in total, the release says so beside the reading.

**Placebo arms are descriptive.** On demo both had 0 uses. A placebo with correct uses would mean the carried atoms
work through something other than their parameters.

**Multiplicity.** All readings go in one table. None is selected afterwards. There is no rerun. A further pair needs a
new amendment.

## F.7 What it would and would not mean
Supports, size only: a carried atom should be reused only where the target gives it something to exclude. It does not
show that the rate test discriminates, and it does not tune CMIN or RATE. Carry-over itself (correct uses > 0 in carry)
is reported, but it is not a verdict: the carry arm has no prediction threshold here. It changes neither E-CUM nor any
frozen arm.
