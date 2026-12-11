# WITHHELD SIGNAL census (Loop lane, PI 9 Dec 17:24Z)
## Rule (fixed before the tally; copy of the rule-only file)
Report-only, recorded rows only, no run, no code change. Dev, R, SELECTED-ON. Gap labels only (set:k<n>, g<nn>); no names, no constants.
Categories are the PI's (FIXED_RULES.md); this file only fixes how each is read from a record.

Units: the 14 withheld rows (set1:k1-k3, dk2:k1-k2, dk3:k1-k2, dk4:k1, dk5:k1-k6) = 13 MAIN by-gap components (TALLY_REV6;
dk5:k3 and dk5:k4 share MAIN gap g01). Per row, the inputs counted are the inputs of the withheld-arm gap(s) that hold the row's changed
inputs (the recorded S1-census / harness withheld detail rows), and, apart, the row's changed inputs in that gap.

(a) [D, acquired] crash, panic or timeout on D0: an input whose recorded D0 observation is a replay failure ("!error", no result,
    stage_failure, or a timeout of the D0 replay). Not: "!input" (bytes that form no session), and not candidate replays.
(b) [R, supplied reference] D0 verdict differs from the reference verdict on the same input. Read from the recorded "changed" sets
    (D0 vs D0 + the true inverse E of that knockout). Uses the knockout's identity and a reference detector: never a withheld-arm result.
(c) [D, acquired] internal inconsistency: the adapter's own fields for an input disagree with its verdict (e.g. outcome "identified"
    with no family, a non-identified outcome that names a family, traffic_ok false with an identified verdict).
(d) none of (a)-(c).
If a category is not present in any recorded row, it is reported as NOT RECORDED (not as 0), and no run is made to fill it.
Floor check: does any D-only category ((a) or (c)) reach 8 inputs in a gap. (b) is reported for scale only.
Harm first: inputs carrying a signal outside the row's changed inputs (other units / unchanged inputs) are reported before coverage.
No lever is chosen.

(Rule above = WITHHELD_SIGNAL_CENSUS_rule_only.md, sha256 38433698, written 17:27Z before the tally below.)
Disclosure on order: while locating the records (before 17:27Z) I printed each row's changed-input count and gap size and saw that
no recorded row has a per-input D0 field. The definitions above do not depend on those numbers.

## Sources (recorded rows only)
- set1, dk2, dk3, dk4: S1 census step 3, withheld arm, flag off (step3/cen_<set>_off_withheld.detail.json; head 59e856a3).
- dk4 (cross-check) and dk5: harness withheld classifier detail (step8/harness/out/ref_details/h_dk{4,5}_f10ae235_withheld.detail.json,
  tree f10ae235). TALLY_REV6 says dk5 k1-k5 rows at fd835a82 equal run 1; no fd835a82 withheld detail file exists, so dk5:k6's withheld
  row here is the f10ae235 one (it was scored there; the k6 ERR of run 1 was the SUPPLIED classifier).
- dk4: the step-3 and harness rows agree (53 changed, 24 in g01 of 197).

## Result 1: (a) and (c) are NOT RECORDED
No recorded withheld row keeps a per-input D0 observation. The detail files hold, per gap: size, changed-in-gap count, triage verdict,
evidence flags (conflicting, encryption_indicator, has_structure, high_entropy_share, spec_supports) and sites. A grep for error, timeout,
stage_failure, traffic_ok, "!error" and "!input" finds 0 hits in all 6 files. So per-input crash/timeout (a) and field/verdict
inconsistency (c) cannot be counted from records, and (d) cannot be either (it needs (a) and (c)). Not reported as 0.
Indirect only (not a count): all 16 step-3 classifier runs ended rc 0 with no ERR row, and dk5's withheld row has no ERR, so no D0
replay failed as a whole. Per-input failures would not show in those rows.

## Result 2: (b) [R], per row (harm first)
"Other" = inputs in the same withheld gap that carry (b) for a DIFFERENT row (they would be the noise for this row). (b) never fires on
an unchanged input, by definition.

| row | MAIN component | withheld gap (size n) | (b) other rows' inputs in the gap | (b) own changed inputs in the gap (of total changed) | own >= 8 |
|---|---|---|---|---|---|
| set1:k1 | own | g04 (58) | 0 | 58 (58) | yes |
| set1:k2 | own | g01 (198) | 8 (set1:k3) | 10 (19) | yes |
| set1:k3 | own | g01 (198) | 10 (set1:k2) | 8 (18) | yes |
| dk2:k1 | own | g03 (170) | 0 | 3 (3) | no |
| dk2:k2 | own | g01 (196) | 0 | 1 (3) | no |
| dk3:k1 | own | g01 (195) | 3 (dk3:k2) | 4 (16) | no |
| dk3:k2 | own | g01 (195) | 4 (dk3:k1) | 3 (10) | no |
| dk4:k1 | own | g01 (197) | 0 | 24 (53) | yes |
| dk5:k1 | g04 | g01 (230) | 35 | 5 (14) | no |
| dk5:k2 | g03 | g01 (230) | 33 | 7 (17) | no |
| dk5:k3 | g01 | g01 (230) | 28 | 12 (18) | yes |
| dk5:k4 | g01 | g01 (230) | 31 | 9 (19) | yes |
| dk5:k5 | g02 | g01 (230) | 33 | 7 (19) | no |
| dk5:k6 | g05 | g03 (180) | 0 | 13 (13) | yes |

set1 and dk3 "other" counts assume no input is changed by both rows (ids not recorded in step 3; the union may be smaller). dk5 uses
recorded ids: g01's five rows are disjoint, 40 in total (matches floor1 pass_gaps n_changed 40).
MAIN component: "own" = the row is its own component in TALLY_REV6 (set1-dk4 gap ids there are per-set hashes); dk5 shows its M1 gap,
so dk5:k3 and dk5:k4 share g01. Withheld-gap labels (g01...) are per set and per arm; they are not the MAIN ids.

## Tally (counts)
- (a) [D, acquired]: NOT RECORDED in 14 of 14 rows. (c) [D, acquired]: NOT RECORDED in 14 of 14. (d): not computable.
- (b) [R, supplied reference]: present in 14 of 14 rows / 13 of 13 MAIN components; own changed inputs >= 8 in 7 of 14 rows
  (6 of 13 components: dk5:k3 and dk5:k4 share g01). By withheld gap, the (b) union reaches 8 in 5 of 8 gaps (set1 g04, set1 g01,
  dk4 g01, dk5 g01, dk5 g03).
- Floor check for a D-only signal: NOT DECIDABLE from records. No D-only signal is shown to reach 8 in any gap.
- Category that covers the most gaps: (b), 13 of 13 components. It is the knockout's own definition (D0 vs D0 + E), uses the true
  inverse and a reference detector, so it is a supplied-reference signal and is NOT a withheld-arm result.
- Shared gaps: in 9 of 14 rows the withheld gap also holds other rows' (b) inputs (largest: dk5 g01, 5 rows in one 230-input gap).

## What would fill (a)/(c) (not done; no lever chosen)
One D0 replay per set over its dev traffic (5 replays, no candidate builds), keeping the adapter's per-input observation
(projection, stage_failure, traffic_ok). That is a new run, so it needs the PI's go-ahead and CF review of the reader first.

## Addendum 1: D0 observation replays (PI approval 17:28Z; CF clearance 17:34Z of wsc_reader.py 31de4a8a, run_one.sh bb4630e2)
Rules: FIXED_RULES.md af5e7a6b + FIXED_RULES_ADDENDUM1.md 5417fbca; (c) is now ADDENDUM1's c1/c2 only (it replaces the (c) wording of
the rule above). (a), (c1), (c2) are D (acquired); row attribution uses recorded changed ids and is R. Dev, SELECTED-ON. Counts with n;
a zero is a count, not proof of absence. CF NOTE kept: the base census rule was not fully pre-stated (counts printed before it).
Deviation: harness rule is 40 GB free; this container had 31 GB at every start and end (the CF's container showed 19 GB). Reader floor 10 GB.
Each run: one D0 build, one replay of the set's dev traffic, M1 withheld arm for gap input sets; under the pinned mask (7275647f).
Per-gap counts depend on M1 reproducing the recorded gaps.

UNMATCHED gaps: none (8 of 8 withheld gaps reproduced at the recorded size). VOID runs: none (5 of 5 rc 0, survivors 0).
D0 tree check: equal to the recorded d0_tree in 5 of 5 sets.

Ledger (out/ledger.jsonl, times from the ledger):
| set | head | start | end | rc |
|---|---|---|---|---|
| dk2 | 59e856a3 | 17:34:29Z | 17:35:42Z | 0 |
| dk3 | 59e856a3 | 17:35:43Z | 17:36:47Z | 0 |
| dk4 | 59e856a3 | 17:36:48Z | 17:37:51Z | 0 |
| set1 | 59e856a3 | 17:37:52Z | 17:38:54Z | 0 |
| dk5 | a070d02c | 17:38:55Z | 17:40:11Z | 0 |

### Set level (all dev inputs; n = replayed inputs, every input replayed)
| set | n | (a) | (c1) | (c2) | (d) |
|---|---|---|---|---|---|
| dk2 | 1,964 | 0 | 0 | 882 | 1,082 |
| dk3 | 1,956 | 0 | 0 | 850 | 1,106 |
| dk4 | 1,975 | 0 | 0 | 845 | 1,130 |
| set1 | 1,980 | 0 | 0 | 843 | 1,137 |
| dk5 | 2,304 | 0 | 0 | 1,099 | 1,205 |
(c2) fires only OUTSIDE the withheld gaps (see below): on inputs the detector identifies with a non-empty reasons list.

### Per withheld gap (harm first: signal on inputs that are not the row's own)
| gap | n | (a) | (c1) | (c2) | (d) | any D signal >= 8 |
|---|---|---|---|---|---|---|
| set1 g04 | 58 | 0 | 0 | 0 | 58 | no |
| set1 g01 | 198 | 0 | 0 | 0 | 198 | no |
| dk2 g03 | 170 | 0 | 0 | 0 | 170 | no |
| dk2 g01 | 196 | 0 | 0 | 0 | 196 | no |
| dk3 g01 | 195 | 0 | 0 | 0 | 195 | no |
| dk4 g01 | 197 | 0 | 0 | 0 | 197 | no |
| dk5 g01 | 230 | 0 | 0 | 0 | 230 | no |
| dk5 g03 | 180 | 0 | 0 | 0 | 180 | no |

### Per row
- Harm (D signal on other inputs of the row's gap): 0 in every gap, so 0 for all 14 rows.
- Own (R attribution): dk5 rows from recorded ids: k1 0/5, k2 0/7, k3 0/12, k4 0/9, k5 0/7, k6 0/13 on each of (a), (c1), (c2).
  dk4:k1 0/24 follows from its gap's totals (its ids are recorded in the harness detail; the series read the step-3 detail, which has
  none, so the reader printed "NOT RECORDED"; the zero is implied by the gap total, not computed per id). set1, dk2, dk3 rows: changed
  ids NOT RECORDED; every input of their gaps is (d), so no row can carry a D signal there.

### Answers
- Does any D-only signal reach 8 in any withheld gap: NO, in 8 of 8 gaps (every gap input is (d): 1,424 of 1,424).
- Category covering the most gaps: (d) none, 8 of 8 gaps. (b) [R] stays the only signal on the rows, and it is not a withheld-arm result.
- Reading (no lever): the withheld gaps are abstention clusters (M1 groups non-identified answers), so an "identified" pattern like (c2)
  cannot occur inside them, and D0 never crashed or timed out on any of 10,179 dev inputs.
