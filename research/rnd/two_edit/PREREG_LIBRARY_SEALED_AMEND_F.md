# Amendment F to PREREG_LIBRARY_SEALED: carry-over across cycles and the use-time guard (math lane, H-M-23)

**F1, DRAFT with the CF's edits (a) to (f) of 30 Nov. Not frozen; do not merge before CF clearance.** (30 Nov 2026.) It amends
`PREREG_LIBRARY_SEALED.md` rev 2.1 after Amendments A (A3), B (B1), C (C1), D (D1) and E (E1, fe1a300a…). It adds
**steps F1 and F2**. It changes nothing in rev 2.1 or in A to E.

**Name.** E.6 uses "H-M-22" for the *promotion-time* near-miss guard. The *use-time* guard tested here is
**H-M-23** (the Theorist's erratum, #327, 926bf06c, §6 of `research/theory/predictions/HM22_USE_TIME_GUARD_PREDICTIONS.md`;
the file name keeps its old spelling). Predictions are those of that note and of #326, unchanged. **The frozen demo
files `PREREG_CARRYOVER_HM22.md` and `RESULTS_CARRYOVER_HM22.md` say "H-M-22"; there it means H-M-23, the use-time
rule, never E.6's promotion-time rule.**

## F.1 Why (motivation only)
All runs were on the demo pool, each with its prereg pushed before launch:
- `RESULTS_CARRYOVER.md`: atoms promoted by the guarded host refit in one block of chains were reused in later blocks.
  In cycles 2 to 4 there were 2 correct uses and 1 **wrong** use. The wrong use was an atom correct at its source task
  and wrong on another task.
- **Wrong use** (definition): a use whose training passes and whose holdout fails. The holdout is never used to choose
  or tune anything. CMIN 4 and RATE 1/16 are E's values (themselves read off the demo) and were not re-tuned after the
  carry-over demo's single wrong use; they are not tuned again for F.
- `RESULTS_CARRYOVER_HM22.md`: with the use-time guard there were 2 correct uses and 0 wrong. **The wrong use was
  removed by the size condition (|C_t| = 0), not by the rate condition.** One kept use had |C_t| = 4, exactly at the
  threshold. The rate condition (1/16) never bound.

The use-time rule was written after seeing the one wrong use, so the demo is **motivation, not evidence**.

## F.2 Pools
F uses a pair **only if it is drawn after F's merge commit and after E's pair**, and after E's results are released and
audited. If the key holder draws it before E's release, the custody record says so; either way the record logs the
order, and the CF's audit checks it against the E release. Pools 1 to 12, and the pairs of D and
E, are never used for F, not even descriptively. The custody record follows E.2: the freeze sha, the merge commit, the
drawing commitments and the order of the draw. The pair runs rev 2.1 steps 1 to 5 and A steps 6 and 7 first, under
their rules, then E step E1 (anatomy) only, to build F's inputs. E2 to E4 are not run on F's pair. The contamination
rule of rev 2.1 §6 applies.

## F.3 Frozen code (sha256; **placeholders until the freeze**)
- `carryover_f.py` `aca07aecbc3bc800e0d80df0df30dd9d285c3d94f75411b5662c24cb401d076a`
- `carryover.py` `4fe411ae4d0704779b49a59c17f1489645d5a906b3bcfd7abac7f05ffef3c9a3` (blocks, USE step, placebo)
- `carryover_usetime.py` `32dc712099059d7a59115959979fe685b672412d17a4dd7d4058547b3168aafd` (use-time guard: CMIN 4, RATE 1/16)
- `host_refit_guard2.py` `ab486305342473e3eac3d3decb926c6ddbac7c220b6988d96808ba0c374f8f3d` as E.3, and its imports at E.3's shas; `open_anatomy.py` as E.3.

At the freeze every sha is restated, and `carryover.py`, `carryover_usetime.py` and `carryover_f.py` must be the files
at F's merge commit. No library is read. Self-tests pass under `python3 -B` and `python3 -I -B`; that does not replace
the run mode, which is `env -i python3 -B <script>` from the script directory plus the A3 site check, as in E.4. On demo, `carryover_f.py` reproduces both
demo results exactly: carry 2 correct and 1 wrong; carry_g 2 correct and 0 wrong; paired: 1 wrong removed, 0 correct
lost.

## F.4 Steps (after A step 7 and E1; same jail and `env -i python3 -B <script>` as E.4)
- **F1.** `open_anatomy.py --pool P --open-from lib_replace_t_P.json --out anatomy_f_P.json` (E1's command, F's file).
- **F2.** `carryover_f.py --pool P --open-from lib_replace_t_P.json --anatomy anatomy_f_P.json --out carry_f_P.json`.

Each pool runs on its own. Blocks are the pool's chains sorted by id in 4 blocks of ceil(n/4). Promotion uses only
training probes, plus the source task's holdout pass, as in the design. Arms:
- **carry** (no use-time guard);
- **carry_g** (H-M-23), sharing carry's promoted atoms;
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

The |C_t| list is released sorted, per pool and pooled, never in task or block order. If a pool has fewer than 3
admitted uses, only their count and the min and max of |C_t| are released for that pool. **No list is released for
any arm other than carry_g and placebo_g.**

**Paired counts, carry_g against carry** (same promoted list, so carry_g only removes):
- wrong removed;
- correct lost;
- wrong added (must be 0, as a consistency check).

The release also gives the sha256 of each output. It gives no per-task row, atom or fix text.

## F.6 Predictions and readings (secondary; not part of the rev 2.1 or A to E verdicts)
**Timing.** The #325 and #326 numbers below were written on the demo, after its results: they are **priors, not blind
predictions**. The Theorist's predictions for F's fresh pair are committed by hash before the draw, labelled
"committed at the draw, before any step ran", and the hash goes in the custody record. Priors (#325 and #326), unchanged:
- P4: wrong uses with H-M-23 ≤ half of those without, given unguarded wrong ≥ 2 (0.50).
- P(unguarded wrong ≥ 2) = 0.35.
- P5: correct uses with H-M-23 ≥ 0.75 × those without (0.55).
- P(a wrong use with |C_t| ≥ 4) = 0.25.
- P(the rate rule binds at least once) = 0.20.
- P(at least 1/3 of guard evaluations reject on size) = 0.45.

Readings, pooled:
- **Supports:** carry wrong ≥ 2, **carry correct ≥ 2**, carry_g wrong ≤ floor(carry wrong / 2), and carry_g correct ≥
  0.75 × carry correct.
- **Does not support:** carry wrong ≥ 2 and carry_g wrong ≥ carry wrong; or carry_g correct < 0.5 × carry correct with
  carry correct ≥ 4.
- **Inconclusive** otherwise, with the reason stated: carry wrong < 2 is reported as "carry had too few wrong uses to
  test", and carry correct < 2 as "carry had too few correct uses to test the cost". Inconclusive is final for F and
  is **not read as any weak support**.

**What a "Supports" can claim (pre-stated, #326).** If rejected-by-rate is 0, only the size rule ("abstain when the
target has fewer than 4 near-misses") may be claimed. The rate condition is then untested, and no claim is made about
it. The rate rule may be claimed only if rejected-by-rate ≥ 1 and the paired wrong-removed count includes at least one
of those rate rejections. The key holder computes the paired count "wrong removed whose rejection was by rate" from the
per-use rows **before any total is released**, and records its sha256 in the custody record. The release gives only
that count. If the pairing is not recorded before release, the rate claim is not allowed, whatever the numbers are.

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
