# RULE.md - pre-registration of the single outer evaluation (fable_dev)

Written and committed BEFORE the outer leave-one-family-out pass. Everything below was fixed using inner folds only
(a family scored inside a universe from which another target family has been removed). No outer evaluation has been run.
These are DEVELOPMENT numbers, NOT COUNTED: the 22 families were already studied by earlier project runs and by this one.
Families appear only as opaque tokens (first 8 hex digits of sha256(label)); no label name and no payload byte is written here.

## 1. Data, code, command, seeds

- **Data.** `traffic_dev.jsonl`, 799 rows, sha256 prefix `a2e4836492fd` (checked by `fdata.py` at every run; the registered
  command does not pass `--no-sha-check`). Four fields of a row are read: `hex` (payload bytes of a first message),
  `transport` (a flag with 2 values), `label`, and `source` (used only to form groups, never given to a learner).
  No other traffic, case or label file is read.
  The file has 72 labels: the 22 target families (266 rows, the positives; tokens in `fdata.TARGET_TOKENS`), 5 labels that
  start with "!" (451 rows: negatives for every family, among them near-misses of the targets) and 45 other labels (82 rows,
  1 to 3 rows each: negatives for every family).
- **Code.** The tree of commit `010742bfe20de08946c1cc1ab5cae045f168a7d8`; the commit that adds this file changes nothing else. Python 3, standard
  library only (checked with Python 3.13); the parallel runner needs the `fork` start method (Linux).
- **Command** (one, run in the `fable_dev` folder):

      python3 run.py --traffic <path to traffic_dev.jsonl> --out result.json

  For both menus of section 3 it does the inner scoring and the picks (section 4), the outer pass, the data-efficiency curve
  and the controls (section 5), and prints the report. `--out` only adds the JSON from which `report_md.py` makes the tables.
  Without `--inner-only`, `run.py` refuses to start while `RULE.md` is missing, and `nested.run` refuses an outer pass on
  the registered file unless it is called with `outer_ok=True`, which only `run.py` does. The inner part alone takes about
  1.5 minutes with 4 processes on a 4-core machine (measured: 85 to 95 s); the full command repeats it for the
  shuffled-label control and adds the outer pass.
- **Seeds.** The learner has no random seed. Folds, simulated splits and curve subsets are functions of sha256 hashes
  (sections 2, 3.2, 5.2). The only random number generator is the label permutation of the control,
  `random.Random(20261218)` (`nested.PERMUTE_SEED`). The result depends neither on the number of processes nor on Python's
  hash seed. Checked at the registered commit: the `--inner-only` JSON behind section 6 is byte-identical under
  `PYTHONHASHSEED` 3 and 77 with 4 processes and 424242 with 3 processes (and, in the independent review, under 11 with
  1 process, 4242 with 3 processes and with the rows of the file shuffled); the full pipeline (picks, outer pass,
  fold-clean series, curve, control, report), run on the invented data of `tests/test_protocol.py`, gives identical JSON
  and an identical printed report under hash seed 1 with 1 process and hash seed 987 with 3 processes.

## 2. Groups, folds, and what a learner sees

**Groups** ("units" in the code; the project's NEAR+stem groups, re-implemented in `fdata.py`).
1. NEAR: two payloads are linked when their byte edit distance (insertions, deletions, substitutions) is at most 2
   (`fdata.NEAR`). Links are followed transitively over all 711 distinct payloads of the file, whatever their label or
   transport.
2. Stem: the `source` string without its last "/"-separated segment when it contains "id=" (748 rows), otherwise the whole
   string (51 rows). Rows with the same stem are linked, and every row is linked to the NEAR component of its payload.
3. A group is a connected component. The file has 509 groups. The 266 positives lie in 198 of them; 50 of these also
   hold at least one "!" row (a near-miss sibling of a positive).

**Folds.** Grouped 5-fold cross-validation per family T (`fdata.FOLDS`): fold(row) = sha256(seed_T + group key) mod 5,
with seed_T = sha256 of the sorted list of "transport:payload-hex" of T's positives. All rows of a group are in one fold,
so a group never spans train and test (tested); every row of the universe is a test row exactly once per family; the folds
of different families differ. This is the project's COVERAGE-1 fold rule.

**Related rows.** rel(F) = the rows labelled F plus every row that shares a group with one of them. "Removing F" always
means removing rel(F).

**Task** = (family T, fold k, universe). A learner receives
- the training positives (rows of T outside fold k) and the training negatives (every other row of the universe outside
  fold k: "!" rows and rows of other labels);
- for each row the payload bytes, the transport flag and an opaque group id;
- a reliability prior fitted on other labels (section 3.2).

A task holds no label string, no source string and no row of fold k: the label class and the group id are handed out
for training rows only, and reading any other row raises an error (read guards in `harness.py`, tested). A miner sees even
less: payload, transport and group id of the positives it mines. The learner returns either no rule (abstention) or one
rule: a conjunction of atoms, where an atom is a generic predicate over (payload bytes, transport flag). A row is accepted
when every atom holds (a rule without atoms accepts every row).

**One input depends on rows of fold k, by design.** The cross-family prior of section 3.2 is fitted on the rows of the
OTHER labels wherever they lie, so about one fifth of the rows behind it are test negatives of fold k (never a positive of
T, never a "!" row, never a row related to T). Through q the rule can therefore depend on held-out rows of other labels.
Section 5.1 registers a fold-clean variant of the outer pass that removes this dependence; section 8 says what the inner
folds show about its size.

**Counting.** The rule of fold k is applied to the test rows of fold k. TP = accepted positives of T; "!" FP = accepted
rows whose label starts with "!" (any such row, near T or not); other FP = accepted rows of any other label (the other 21
targets and the 45 non-target labels). Counts are summed over the 5 folds and pooled over families by summing. In the full
universe the pooled denominators are 266 positives in 198 groups, 9,922 "!" row evaluations (22 x 451) and 7,390 other-label
row evaluations (22 x 348 - 266).

## 3. The learner

One learner for all families. A rule is the conjunction of (i) every mined invariant whose estimated violation rate q is
at most tau and (ii) a cover (section 3.3); a gate may suppress the rule (section 3.4). Nothing in it names a family: every
offset, value, width and set is fitted from the training rows, and every numeric constant below is the same for all
families. Appendix A lists the constants as they stand in the code.

### 3.1 Invariant miners and the two menus

An invariant is an atom of a generic menu that holds on ALL training positives. Miners see the training positives only.
Each invariant carries statistics counted in groups: u (training groups that support it), n1 (how many of its values were
seen in exactly one group; 0 for an atom without a value set), its kind and a sub-class.

| miner | atoms (every range is enumerated; nothing is family-specific) |
|---|---|
| `mine.py` (base) | value set of the byte at offset k from the start (k < 64) or from the end (k < 8); bits shared by all values of a start byte; minimum, maximum and set of the length, length modulo 2 / 4 / 8; an integer field coupled to the length: offset < 24, binary width 1 to 4 bytes in both byte orders or 1, 2, 3, 4, 5, 6 or 8 ASCII decimal / hexadecimal digits, "field = length - c" or "field <= length - c" with c fitted in -8..64; the transport flag |
| `m_rel.py` (keyed and relational) | keyed invariants "if the key has a value seen in training, then the consequent holds", key = a byte at offset < 48 (extended menu also: the transport flag), consequent = exact length, a constant byte (offset < 48, at most 4 per key value), an all-zero region, a length field (offset < 24, width 1 / 2 / 4, c in -8..64) or a byte-sum relation; relations over all positives: field1 - field2 = c (offsets < 24), sum of 2 to 4 consecutive bytes = length - c (offsets < 32), count field x record size = length - c (record size 2..64). The tier without an evidence floor is used (`mine_rel_all`); single-bit keys are off |
| `m_tlv.py` (nested records) | induced tag-length-value records: start offset < 24 (at most 3 alternative starts), tag width 0 to 2 bytes, length field of 1, 2 or 4 bytes in both byte orders (extended menu also a variable-length code), length counting the value or the whole record, padding to 1 / 2 / 4 bytes, nesting to depth 8, containers learned from which values tile again. Used only when all positives tile and show at least 2 distinct record structures. Atoms: the payload tiles; the containers tile; a record exists at an address; record counts; tag sets; value lengths; the first two value bytes |
| `m_text.py` (text structure) | only when every training positive is at least 75% printable (otherwise only atoms on a printable head of at least 4 bytes): printable share, character classes, byte alphabet, terminator and its count, delimiter counts, first token and its shape, character class per position, bracket pairs / quote / escape discovered from the data (balance, one top-level group, group count, bytes outside the groups, depth), quoted keys, punctuation set, token shapes and words, a 2-local symbol grammar. Both tiers are used (`mine_text_all`) |

Two MENUS are registered; the one command evaluates both.

- **PRIMARY: the conservative menu** (`plain.py`, `nested.MINERS_PLAIN`). The four miners WITHOUT three items:
  (a) nested records: no variable-length length code, only the fixed-width length fields of 1, 2 and 4 bytes
  (`plain.FIXED_LES`);
  (b) text: no transformed view, text atoms are computed on the payload itself only;
  (c) the transport flag is not used as a key: no record start keyed by the transport, no keyed invariant whose key is the
  transport (the plain atom "transport = t" of the base miner stays). Caveat found by the audit: the keyed miner still
  reads the transport flag while it prunes redundant keys, and the transport-keyed atoms are dropped afterwards; a byte key
  that selects the same rows as the transport flag therefore loses its dependents. Against a transport-blind run 4 to 9
  byte-keyed invariants are missing in 9 of the 110 inner training folds (2 families); nothing is added. The code is left
  as it is; section 8 gives the predicted numbers of the transport-blind variant.
- **SECONDARY: the extended menu** (`nested.MINERS_ALL`). The same four miners WITH the three items:
  (a) the length code "a byte below 128 is the length, otherwise its low 7 bits give the number (1 to 4) of following
  big-endian length bytes";
  (b) fitted reversible byte views for the text atoms: XOR with a constant, XOR with the previous payload byte, difference
  from the previous payload byte (a view is accepted only with at least 3 groups, every positive entirely printable under
  it and a gain of at least 0.125 in mean printable share);
  (c) record starts and keyed invariants conditioned on the transport flag.

  The knowledge-leak audit singled out (a) to (c) as the choices most open to the objection "suggested by a known format
  or motivated by one development family". They are therefore kept out of the primary result and reported separately.

### 3.2 Reliability priors

q = estimated probability that an invariant mined from the training groups is violated by a new group of the same family.
Three estimators are registered; all are fitted from reliability tables.

**Reliability table of a label L** (on a given set of rows). If L has at least 2 groups: for each size
s in 1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30 below L's number of groups and each of 4 repetitions r, L's groups are
ordered by sha256(group key, s, r) and the first s are taken as a simulated training set (a repeated set is skipped); its
invariants are mined with the menu's miners, and for each invariant the share f of L's remaining groups that violate it is
recorded. One (split, invariant) pair is one observation of weight 1.

**Which labels.** For a task of family T inside the universe without the outer family F: every label none of whose rows
is a "!" row, target or not, except T and F, on the rows outside rel(T) and rel(F). (The "!" flag of a row is set once by
the data layer, `fdata.py`, from the label; no module of the learner looks inside a label string - tested.) (21 of the 45 non-target labels have 2 or 3
groups and contribute a small table.) In the outer pass: every such label except F, on the rows outside rel(F).

- **`gt` - Good-Turing style.** q = (n1 + a) / (u + b), clipped to [0.001, 0.999], with u capped at 40 and n1 at 8.
  (a, b) is fitted per atom class by minimum log-loss over the grid a in {0.02, 0.05, 0.1, 0.2, 0.35, 0.6, 1.0, 1.7, 3.0},
  b in {0, 0.5, 1, 2, 4, 8} on the pooled observations of the class; the weight of one label within a class is capped at 40.
  A class with a pooled weight below 12 uses the fit of its atom kind, and a kind below 12 the fit of all atoms.
  Atom class = (kind, sub-class); for a byte atom = (from the start or from the end, constant or set, offset bucket
  0-3 / 4-7 / 8-15 / 16-31 / 32+, and three flags: present in every group, inside a detected length field, constant zero).
- **`bucket` - count tables.** Observations are pooled in cells along kind -> sub-class -> support bucket of u
  (1, 2, 3, 4, 5-6, 7-9, 10-15, 16+) -> position or other descriptor; the weight of one label in a cell is capped at 8.
  q starts at the overall rate and is updated at each level that has a cell: q <- (violations + 4 q) / (weight + 4).
- **`own` - own table** (`xc_prior.py`). The `gt` estimator with one more table in the pool: the table of the task's OWN
  training positives, built exactly as for another label (same sizes, repetitions, hash order, miners, cap), that is from
  splits inside the training groups, counting the violations caused by the task's remaining training groups. Its
  observations enter the fit with weight 16 (the tables of the other labels have weight 1). It is used when the task has at
  least 2 training groups; with one group the estimate is the `gt` one. No row of the held-out fold is used.

An ENGINE is an estimator on a menu: `gt-plain`, `bucket-plain`, `own-plain` (conservative) and `gt-all`, `bucket-all`,
`own-all` (extended).

### 3.3 Rule construction (`learn.build`)

1. Threshold: the rule holds every mined invariant with q <= tau.
2. Cover, on the training negatives that the rule still accepts:
   - cover 0: nothing more;
   - cover 1: repeatedly add the remaining invariant (any q) with the highest score
     (still-accepted negatives it rejects) / (q + 0.02);
   - cover 2: repeatedly add, among the remaining invariants that reject at least one still-accepted negative, the one
     with the lowest q.

   Covers 1 and 2 stop when no training negative is accepted or no remaining invariant rejects one (the rule may then
   still accept training negatives; it is emitted all the same). Ties go to the invariant mined first.

### 3.4 Abstention gate

gate = u: when the task has fewer than u training groups, no rule is emitted, so the family has neither true nor false
positives in that fold. gate 0 means no gate. The gate is the only abstention device of the registered pipeline (besides
a fold without any training positive); its value is picked on the inner families (section 4), never per family from the
family's own rows.

## 4. Configuration grid and the exact pick procedure

A configuration is (engine, cover, tau, gate) with
- tau in {0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0} (17 values),
- cover in {0, 1, 2},
- gate in {0, 2, 3, 4, 5, 6, 8, 10, 12, 16} (10 values).

Per menu, the STAGE-1 GRID has 3 engines x 3 covers x 17 taus = 153 configurations, all with gate 0, in the order engine
(`gt`, `bucket`, `own`), then cover (0, 1, 2), then tau (ascending). The ABLATION GRID is its first 102 configurations (the
`gt` and `bucket` engines, no own table).

Operating points are inner budgets (b, o) = (maximum inner "!" FP, maximum inner other FP), both pooled over the 21 inner
families: **tight (2, 1), strict (4, 1), mid (9, 1), wide (15, 1), balanced (21, 1), loose (40, 1)**.

For each menu and each outer family F (22 splits):
1. Remove rel(F).
2. INNER SCORES. For each of the other 21 families G and each configuration: grouped 5-fold CV of G in the reduced
   universe, with a prior fitted without F and without G (section 3.2). The inner score of a configuration is the sum over
   the 21 families of (TP, "!" FP, other FP).
3. pick(list, b, o): among the configurations of the list with inner "!" FP <= b and inner other FP <= o, the one with
   the most inner TP; ties: the fewer inner false positives ("!" plus other); remaining ties: the earlier one in the list.
   If none qualifies: the one with the fewest inner false positives; ties: the more TP; remaining ties: the earlier one.
4. STAGE 1, point balanced: base(F) = pick(stage-1 grid, 21, 1).
5. STAGE 2, points tight, strict, mid, wide: pick([base(F) with gate u, for u = 0, 2, 3, 4, 5, 6, 8, 10, 12, 16], b, 1).
   Engine, cover and tau stay those of base(F); only the gate is picked.
6. Point loose (its budget is above the base point's): pick(stage-1 grid, 40, 1), one stage, gate 0.
7. Reference points tight\*, strict\*, mid\*, wide\*, balanced\*, loose\*: pick(ablation grid, b, 1) at the same six
   budgets: one stage, no own table, no gate.

Nothing of F enters a prior or a pick. Tested on invented data: replacing every payload of a family and of its siblings
leaves its picks unchanged. Checked on the real file by the independent review, inner universes only: with every row
related to F overwritten (payload and transport), all 3,780 inner scores of F's split and its base pick are unchanged
(8 splits of the conservative menu, 4 of the extended menu); with the rows rewritten in a copy of the file and the whole
`--inner-only` run repeated, F's picks and pooled inner scores are identical at all 12 points (3 families).

**Registered points.** The PRIMARY SERIES is the six unstarred points (two-stage pick). The ABLATION SERIES is the six
starred points. With two menus this gives 24 registered points.

## 5. The single outer pass: what it computes and what is reported

### 5.1 Outer evaluation (run once)

For each menu, each registered point and each family F: grouped 5-fold CV of F in the FULL universe, with the
configuration picked for F in section 4 and a prior fitted on every label without "!" rows except F, on the rows outside
rel(F). With an `own` engine the own table is rebuilt from the training groups of each fold.

**Fold-clean series (sensitivity, same run).** For each menu, each registered point and each family F the same picked
configuration is evaluated once more with the cross-family prior fitted, for every fold k, on the TRAINING rows of that
fold only (every label without "!" rows except F, on the rows outside rel(F) and outside fold k). No row of fold k then
reaches the rule in any way (tested: overwriting every row of the held-out fold leaves the rule unchanged). Picks, gates,
folds and everything else are those of the registered series; nothing is picked on this series. It is reported next to
the registered series at every point and enters the decision rule of section 7. It is not computed for the curve or for
the shuffled-label control.

### 5.2 Data-efficiency curve

The same configurations, folds and priors, with the family's training groups of every fold cut down to at most
g = 1, 2, 3, 5: the groups are ordered by sha256("curve", fold seed, group number) and the first g are kept. A dropped
group leaves the training side entirely (its "!" siblings too); the other negatives and the test side do not change.
(Fold seed = first 32 bits of sha256("token:fold"); group number = rank of the group by first appearance in the file.)

The gate is compared with the number of training groups that were kept. **A point whose gate for a family is u therefore
emits nothing for that family at every g below u: 0 TP and 0 FP by construction, not a measurement.** With the gates of
section 6.3: the tight, strict and mid points are zero at g = 1, 2, 3 and 5 for every family on both menus; the wide point
is zero at g = 1 and 2, and at g = 3 only the families whose gate is 3 can get a rule. The curve is a measurement at all
four sizes only at the balanced and loose points and at the starred points.

### 5.3 Controls, baseline, earlier results

- **Memorise-exact baseline**: the rule "the payload equals one of the training positives". It gives 0 TP and 0 FP by
  construction (identical payloads are in one group, hence in one fold). Anything else means the grouping is broken.
- **Shuffled-label control**: the whole procedure (inner scores, both pick stages, outer pass; no curve) on the same rows
  and groups with the labels permuted among the rows (rows sorted by transport, payload, label; labels shuffled with seed
  20261218; a row is a "!" row when its new label starts with "!"). The 22 target labels keep their numbers of rows.
  It must collapse: registered as pooled TP <= 13 of 266 (5%) at every registered point. The inner-only version of this
  control with this seed predicts 0.00 TP of 266 at all 24 points (with 1.90 "!" FP and 3.71 other FP).
- **Earlier results on the same 22 families, as published**, shown side by side: COVERAGE-1 stack C: TP 171 of 266,
  "!" FP 163, other FP 46; ASTRA-Q1: TP 60 of 266, "!" FP 23, other FP 1.

### 5.4 What is reported

Per menu and registered point: for each family (token) n, groups, TP, recall, "!" FP (and how many of them in the family's
own groups), other FP, and the number of folds without a rule; pooled TP / n (groups), "!" FP / row evaluations, other FP /
row evaluations, the number of families with recall >= 0.90 and no false positive; the predicted numbers of section 6 next
to the outer ones; criteria A and B of section 7. Then the earlier results, the baseline and the control side by side; the
data-efficiency curve (pooled TP / n (groups), "!" FP, other FP at g = 1, 2, 3, 5 and with all groups); and one plain
statement whether the breakthrough threshold of section 7 was met. Every rate is given with its n and its number of
groups. Families appear as tokens only.

Two of these items are not printed by `run.py`: the number of folds without a rule (it is in the JSON, field `abst`) and
the single statement (only the A / B line of every point is printed). The statement is written in RESULT.md from the
A / B lines and the fold-clean series by the rule of section 7, and the fold counts are taken from the JSON.

## 6. Predicted numbers (inner folds only; no outer pass was run)

**Definition.** The prediction for family F at a point is the inner score of F, under the configuration picked for F
(in the split where F is the outer family, hence without any row of F), averaged over the other 21 splits, in which F is
an inner family. F's own split never scores F. Pooled = sum over the 22 families; n = 266 positives in 198 groups.
Per-family values are means of 21 counts, hence the decimals.

Sections 6.1 to 6.4 are produced by `python3 run.py --traffic <path> --inner-only --out inner.json`. The tables were
first made at commit `21de07a`; the run was repeated at the registered commit and its JSON is byte-identical
(sha256 `713f50939844...`). No prediction is registered for the fold-clean series (it is not computed on inner folds by
the registered code); section 8 gives what a review experiment on inner folds showed.

### 6.1 Pooled, per menu and operating point

"A count" = families with predicted recall >= 0.90 and predicted false positives 0.00; "B" = criterion B applied to the
predicted pooled numbers (section 7). The mean inner score is the pooled inner score of the picked configuration averaged
over the 22 splits; each split pools 21 families (253.9 positives on average), so it is not on the scale of 266.

**Conservative menu (PRIMARY)**

| point | series | inner budget '!' FP / other FP | predicted TP of 266 (198 groups) | predicted '!' FP | predicted other FP | mean inner TP / '!' FP / other FP of the pick | families with a predicted TP > 0 | predicted A count | predicted B |
|---|---|---|---|---|---|---|---|---|---|
| tight | primary, stage 2 (gate) | 2 / 1 | 41.48 | 2.05 | 0.00 | 37.0 / 1.9 / 0.0 | 5 of 22 | 0 | not met |
| strict | primary, stage 2 (gate) | 4 / 1 | 56.48 | 3.14 | 0.00 | 48.7 / 3.1 / 0.0 | 6 of 22 | 0 | not met |
| mid | primary, stage 2 (gate) | 9 / 1 | 71.48 | 7.14 | 0.00 | 64.5 / 5.4 / 0.0 | 7 of 22 | 0 | not met |
| wide | primary, stage 2 (gate) | 15 / 1 | 99.48 | 16.14 | 0.00 | 95.7 / 12.9 / 0.0 | 11 of 22 | 0 | not met |
| balanced | primary, stage 1 (base) | 21 / 1 | 120.14 | 19.52 | 0.90 | 115.0 / 18.8 / 0.9 | 20 of 22 | 0 | not met |
| loose | primary, one stage | 40 / 1 | 135.52 | 40.00 | 2.81 | 128.6 / 36.0 / 0.9 | 20 of 22 | 0 | not met |
| tight* | ablation | 2 / 1 | 24.05 | 4.86 | 0.00 | 22.9 / 2.0 / 0.0 | 4 of 22 | 0 | not met |
| strict* | ablation | 4 / 1 | 51.71 | 10.14 | 0.00 | 43.0 / 4.0 / 0.0 | 9 of 22 | 0 | not met |
| mid* | ablation | 9 / 1 | 70.62 | 11.33 | 0.76 | 63.2 / 8.0 / 0.0 | 13 of 22 | 0 | not met |
| wide* | ablation | 15 / 1 | 78.29 | 17.48 | 0.86 | 79.3 / 14.1 / 0.7 | 16 of 22 | 0 | not met |
| balanced* | ablation | 21 / 1 | 109.38 | 25.57 | 0.33 | 97.3 / 19.8 / 0.6 | 19 of 22 | 0 | not met |
| loose* | ablation | 40 / 1 | 123.38 | 41.48 | 1.05 | 116.1 / 33.1 / 0.6 | 19 of 22 | 0 | not met |

**Extended menu (SECONDARY)**

| point | series | inner budget '!' FP / other FP | predicted TP of 266 (198 groups) | predicted '!' FP | predicted other FP | mean inner TP / '!' FP / other FP of the pick | families with a predicted TP > 0 | predicted A count | predicted B |
|---|---|---|---|---|---|---|---|---|---|
| tight | primary, stage 2 (gate) | 2 / 1 | 45.48 | 4.00 | 0.00 | 42.2 / 2.0 / 0.0 | 3 of 22 | 0 | not met |
| strict | primary, stage 2 (gate) | 4 / 1 | 54.38 | 5.00 | 0.00 | 48.1 / 3.9 / 0.0 | 5 of 22 | 0 | not met |
| mid | primary, stage 2 (gate) | 9 / 1 | 71.38 | 7.00 | 0.00 | 67.4 / 6.4 / 0.0 | 6 of 22 | 0 | not met |
| wide | primary, stage 2 (gate) | 15 / 1 | 109.57 | 14.14 | 0.00 | 99.2 / 13.9 / 0.0 | 16 of 22 | 0 | not met |
| balanced | primary, stage 1 (base) | 21 / 1 | 122.67 | 21.38 | 0.90 | 118.0 / 19.5 / 0.9 | 20 of 22 | 0 | not met |
| loose | primary, one stage | 40 / 1 | 151.05 | 39.29 | 1.05 | 142.4 / 37.0 / 0.9 | 20 of 22 | 1 | not met |
| tight* | ablation | 2 / 1 | 24.00 | 3.95 | 0.00 | 23.7 / 2.0 / 0.0 | 4 of 22 | 0 | not met |
| strict* | ablation | 4 / 1 | 53.95 | 8.48 | 0.57 | 49.7 / 3.9 / 0.0 | 11 of 22 | 0 | not met |
| mid* | ablation | 9 / 1 | 71.38 | 10.57 | 0.00 | 71.1 / 8.2 / 0.0 | 13 of 22 | 0 | not met |
| wide* | ablation | 15 / 1 | 81.52 | 13.62 | 0.76 | 84.9 / 13.8 / 0.7 | 13 of 22 | 0 | not met |
| balanced* | ablation | 21 / 1 | 105.14 | 22.86 | 0.81 | 101.5 / 20.0 / 0.7 | 19 of 22 | 0 | not met |
| loose* | ablation | 40 / 1 | 132.24 | 40.57 | 2.67 | 123.5 / 34.8 / 0.8 | 19 of 22 | 0 | not met |

For reference, as published: ASTRA-Q1 60 / 23 / 1 and COVERAGE-1 stack C 171 / 163 / 46 (TP of 266 / "!" FP / other FP).

### 6.2 Picked configurations

Each entry reads "engine, cover, tau, gate: number of the 22 outer splits that picked it".

**Conservative menu**

| point | picked configuration (engine, cover, tau, gate): number of the 22 outer splits that picked it |
|---|---|
| tight | own-plain, 2, 0.05, 12: 19; own-plain, 2, 0.03, 12: 1; own-plain, 2, 0.05, 10: 1; own-plain, 2, 0.05, 16: 1 |
| strict | own-plain, 2, 0.05, 10: 20; own-plain, 2, 0.03, 10: 1; own-plain, 2, 0.05, 8: 1 |
| mid | own-plain, 2, 0.05, 8: 19; own-plain, 2, 0.05, 6: 2; own-plain, 2, 0.03, 8: 1 |
| wide | own-plain, 2, 0.05, 5: 14; own-plain, 2, 0.05, 3: 7; own-plain, 2, 0.03, 5: 1 |
| balanced | own-plain, 2, 0.05, 0: 21; own-plain, 2, 0.03, 0: 1 |
| loose | own-plain, 2, 0.01, 0: 16; own-plain, 2, 0.005, 0: 3; gt-plain, 2, 0.02, 0: 1; own-plain, 2, 0.02, 0: 1; own-plain, 2, 0.03, 0: 1 |
| tight* | gt-plain, 0, 0.7, 0: 19; bucket-plain, 1, 0.3, 0: 1; bucket-plain, 1, 0.5, 0: 1; gt-plain, 2, 0.4, 0: 1 |
| strict* | gt-plain, 2, 0.3, 0: 15; gt-plain, 1, 0.3, 0: 3; bucket-plain, 1, 0.25, 0: 2; bucket-plain, 1, 0.3, 0: 1; gt-plain, 2, 0.25, 0: 1 |
| mid* | bucket-plain, 1, 0.2, 0: 13; bucket-plain, 1, 0.175, 0: 3; bucket-plain, 1, 0.25, 0: 3; gt-plain, 2, 0.2, 0: 3 |
| wide* | gt-plain, 2, 0.15, 0: 7; gt-plain, 2, 0.175, 0: 6; gt-plain, 1, 0.2, 0: 3; gt-plain, 2, 0.125, 0: 3; bucket-plain, 1, 0.175, 0: 1; gt-plain, 2, 0.075, 0: 1; gt-plain, 2, 0.1, 0: 1 |
| balanced* | gt-plain, 2, 0.1, 0: 10; gt-plain, 2, 0.075, 0: 6; gt-plain, 1, 0.1, 0: 4; gt-plain, 1, 0.15, 0: 1; gt-plain, 2, 0.05, 0: 1 |
| loose* | gt-plain, 2, 0.02, 0: 14; gt-plain, 1, 0.05, 0: 3; gt-plain, 2, 0.05, 0: 2; gt-plain, 1, 0.075, 0: 1; gt-plain, 1, 0.1, 0: 1; gt-plain, 2, 0.01, 0: 1 |

**Extended menu**

| point | picked configuration (engine, cover, tau, gate): number of the 22 outer splits that picked it |
|---|---|
| tight | own-all, 2, 0.05, 16: 13; own-all, 2, 0.075, 16: 7; own-all, 2, 0.05, 12: 2 |
| strict | own-all, 2, 0.05, 12: 12; own-all, 2, 0.075, 12: 7; own-all, 2, 0.05, 10: 3 |
| mid | own-all, 2, 0.05, 8: 15; own-all, 2, 0.075, 8: 7 |
| wide | own-all, 2, 0.05, 5: 14; own-all, 2, 0.075, 3: 6; own-all, 2, 0.05, 3: 1; own-all, 2, 0.075, 4: 1 |
| balanced | own-all, 2, 0.05, 0: 15; own-all, 2, 0.075, 0: 7 |
| loose | own-all, 2, 0.01, 0: 18; own-all, 2, 0.005, 0: 2; gt-all, 2, 0.02, 0: 1; own-all, 2, 0.02, 0: 1 |
| tight* | gt-all, 0, 0.7, 0: 18; bucket-all, 0, 0.5, 0: 2; gt-all, 0, 0.4, 0: 1; gt-all, 1, 0.3, 0: 1 |
| strict* | gt-all, 1, 0.3, 0: 19; bucket-all, 0, 0.4, 0: 1; bucket-all, 2, 0.25, 0: 1; gt-all, 0, 0.3, 0: 1 |
| mid* | bucket-all, 2, 0.2, 0: 11; bucket-all, 2, 0.175, 0: 4; bucket-all, 1, 0.2, 0: 3; bucket-all, 2, 0.25, 0: 3; bucket-all, 1, 0.175, 0: 1 |
| wide* | gt-all, 2, 0.2, 0: 11; gt-all, 2, 0.175, 0: 5; gt-all, 2, 0.15, 0: 3; gt-all, 2, 0.125, 0: 2; bucket-all, 2, 0.15, 0: 1 |
| balanced* | gt-all, 2, 0.1, 0: 12; gt-all, 2, 0.125, 0: 5; gt-all, 2, 0.075, 0: 4; gt-all, 1, 0.125, 0: 1 |
| loose* | gt-all, 2, 0.02, 0: 15; gt-all, 2, 0.01, 0: 3; gt-all, 1, 0.05, 0: 1; gt-all, 2, 0.05, 0: 1; gt-all, 2, 0.075, 0: 1; gt-all, 2, 0.1, 0: 1 |

### 6.3 Configuration of the primary series per family, and what the gates fix by construction

The configuration applied to a family is the one picked in the split where that family is the outer one. "Training
groups per fold" is the number of groups of the family on the training side of each of its 5 folds in the full universe.

**Conservative menu**

| token | n | groups | training groups per fold | base configuration (balanced) | gate at tight / strict / mid / wide | loose |
|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 19, 26, 31, 33, 31 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.005 |
| 0fb4af4a | 27 | 25 | 19, 21, 22, 19, 19 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 14df4932 | 27 | 11 | 8, 8, 10, 11, 7 | own-plain, cover 2, tau 0.03 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 1f744acf | 4 | 4 | 4, 3, 4, 3, 2 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 27db8e2f | 18 | 13 | 9, 10, 12, 8, 13 | own-plain, cover 2, tau 0.05 | 10 / 8 / 6 / 3 | own-plain, cover 2, tau 0.005 |
| 30bc3e44 | 6 | 5 | 2, 4, 4, 5, 5 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 3 | own-plain, cover 2, tau 0.01 |
| 31e14d41 | 12 | 8 | 8, 6, 8, 4, 6 | own-plain, cover 2, tau 0.05 | 12 / 10 / 6 / 3 | own-plain, cover 2, tau 0.01 |
| 5804d612 | 21 | 17 | 13, 13, 15, 14, 13 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 5a7b3d41 | 5 | 5 | 5, 2, 4, 4, 5 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 6609654b | 8 | 6 | 4, 6, 5, 6, 3 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 3 | own-plain, cover 2, tau 0.005 |
| 878b041a | 4 | 3 | 3, 2, 3, 2, 2 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| 9a881b9b | 10 | 8 | 8, 6, 5, 7, 6 | own-plain, cover 2, tau 0.05 | 16 / 10 / 8 / 3 | own-plain, cover 2, tau 0.01 |
| a0680e7d | 8 | 5 | 4, 5, 2, 5, 4 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| a478b456 | 9 | 5 | 3, 5, 5, 4, 3 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 3 | own-plain, cover 2, tau 0.01 |
| ba7bfb15 | 8 | 5 | 3, 3, 4, 5, 5 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| cbe2275d | 5 | 5 | 4, 2, 4, 5, 5 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.02 |
| d3793acf | 6 | 5 | 4, 4, 4, 4, 4 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| d6f84577 | 21 | 13 | 11, 12, 10, 9, 10 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.03 |
| dcc94faf | 4 | 4 | 3, 4, 2, 4, 3 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |
| f07ca109 | 6 | 3 | 3, 2, 2, 3, 2 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | gt-plain, cover 2, tau 0.02 |
| f718933d | 13 | 8 | 7, 7, 5, 6, 7 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 3 | own-plain, cover 2, tau 0.01 |
| fa10610a | 7 | 5 | 3, 5, 4, 4, 4 | own-plain, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-plain, cover 2, tau 0.01 |

**Extended menu**

| token | n | groups | training groups per fold | base configuration (balanced) | gate at tight / strict / mid / wide | loose |
|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 19, 26, 31, 33, 31 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 0fb4af4a | 27 | 25 | 19, 21, 22, 19, 19 | own-all, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 14df4932 | 27 | 11 | 8, 8, 10, 11, 7 | own-all, cover 2, tau 0.05 | 16 / 10 / 8 / 3 | own-all, cover 2, tau 0.01 |
| 1f744acf | 4 | 4 | 4, 3, 4, 3, 2 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |
| 27db8e2f | 18 | 13 | 9, 10, 12, 8, 13 | own-all, cover 2, tau 0.05 | 12 / 10 / 8 / 5 | own-all, cover 2, tau 0.005 |
| 30bc3e44 | 6 | 5 | 2, 4, 4, 5, 5 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 31e14d41 | 12 | 8 | 8, 6, 8, 4, 6 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 5804d612 | 21 | 17 | 13, 13, 15, 14, 13 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 5a7b3d41 | 5 | 5 | 5, 2, 4, 4, 5 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 6609654b | 8 | 6 | 4, 6, 5, 6, 3 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| 878b041a | 4 | 3 | 3, 2, 3, 2, 2 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |
| 9a881b9b | 10 | 8 | 8, 6, 5, 7, 6 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| a0680e7d | 8 | 5 | 4, 5, 2, 5, 4 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| a478b456 | 9 | 5 | 3, 5, 5, 4, 3 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| ba7bfb15 | 8 | 5 | 3, 3, 4, 5, 5 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |
| cbe2275d | 5 | 5 | 4, 2, 4, 5, 5 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 4 | own-all, cover 2, tau 0.02 |
| d3793acf | 6 | 5 | 4, 4, 4, 4, 4 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |
| d6f84577 | 21 | 13 | 11, 12, 10, 9, 10 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.005 |
| dcc94faf | 4 | 4 | 3, 4, 2, 4, 3 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |
| f07ca109 | 6 | 3 | 3, 2, 2, 3, 2 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | gt-all, cover 2, tau 0.02 |
| f718933d | 13 | 8 | 7, 7, 5, 6, 7 | own-all, cover 2, tau 0.05 | 16 / 12 / 8 / 5 | own-all, cover 2, tau 0.01 |
| fa10610a | 7 | 5 | 3, 5, 4, 4, 4 | own-all, cover 2, tau 0.075 | 16 / 12 / 8 / 3 | own-all, cover 2, tau 0.01 |

From these gates and the fold sizes alone (no rule is involved), for the outer pass:

**Conservative menu**

| point | gates picked (gate: number of families) | families with a rule in >= 1 fold | families with a rule in every fold that tests one of their positives | positives that can be detected at all (upper bound of TP) | families that can still reach recall >= 0.90 | curve sizes at which a rule can be emitted for >= 1 family |
|---|---|---|---|---|---|---|
| tight | 10: 1, 12: 20, 16: 1 | 5 | 3 | 93 of 266 | 3 | none |
| strict | 8: 1, 10: 21 | 6 | 4 | 117 of 266 | 4 | none |
| mid | 6: 2, 8: 20 | 7 | 5 | 144 of 266 | 5 | none |
| wide | 3: 7, 5: 15 | 12 | 11 | 205 of 266 | 11 | 3, 5 |

**Extended menu**

| point | gates picked (gate: number of families) | families with a rule in >= 1 fold | families with a rule in every fold that tests one of their positives | positives that can be detected at all (upper bound of TP) | families that can still reach recall >= 0.90 | curve sizes at which a rule can be emitted for >= 1 family |
|---|---|---|---|---|---|---|
| tight | 12: 2, 16: 20 | 3 | 2 | 65 of 266 | 2 | none |
| strict | 10: 3, 12: 19 | 6 | 3 | 94 of 266 | 3 | none |
| mid | 8: 22 | 6 | 5 | 138 of 266 | 5 | none |
| wide | 3: 7, 4: 1, 5: 14 | 16 | 11 | 209 of 266 | 11 | 3, 5 |

(The balanced, loose and starred points have no gate: 22 families, 266 positives, curve sizes 1, 2, 3, 5.)

### 6.4 Per family: predicted TP / "!" FP / other FP at every point

**Conservative menu (PRIMARY)**

| token | n | groups | tight | strict | mid | wide | balanced | loose | tight* | strict* | mid* | wide* | balanced* | loose* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 37.0/0.9/1.7 | 3.0/0.0/0.0 | 17.9/0.0/0.0 | 23.9/0.0/0.0 | 23.9/0.0/0.0 | 27.0/0.0/0.0 | 33.8/1.1/0.1 |
| 0fb4af4a | 27 | 25 | 1.0/0.1/0.0 | 1.0/0.1/0.0 | 1.0/0.1/0.0 | 1.0/0.1/0.0 | 1.0/0.1/0.0 | 1.0/0.1/0.0 | 0.0/0.0/0.0 | 5.0/1.1/0.0 | 5.3/0.7/0.0 | 0.9/0.0/0.0 | 5.0/3.0/0.0 | 5.0/4.1/0.0 |
| 14df4932 | 27 | 11 | 0.0/0.0/0.0 | 1.0/1.1/0.0 | 4.0/2.1/0.0 | 17.0/3.1/0.0 | 17.0/3.1/0.0 | 21.5/6.0/0.0 | 15.1/2.9/0.0 | 15.9/3.0/0.0 | 15.9/2.0/0.0 | 17.0/4.6/0.0 | 20.8/6.0/0.0 | 22.0/6.0/0.0 |
| 1f744acf | 4 | 4 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.1/0.1/0.9 | 0.1/0.1/0.9 | 0.0/0.0/0.0 | 0.0/0.1/0.0 | 0.0/0.0/0.0 | 0.0/0.9/0.1 | 0.0/0.1/0.1 | 0.0/0.1/0.1 |
| 27db8e2f | 18 | 13 | 4.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/3.0/0.0 | 0.0/0.0/0.0 | 1.8/2.0/0.0 | 4.0/2.0/0.0 | 4.0/2.0/0.0 | 7.0/2.0/0.0 | 7.2/2.0/0.1 |
| 30bc3e44 | 6 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 2.0/0.9/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 |
| 31e14d41 | 12 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 6.0/2.0/0.0 | 9.0/2.0/0.0 | 9.0/2.0/0.0 | 9.0/8.7/0.0 | 5.0/0.0/0.0 | 6.0/0.0/0.0 | 7.0/0.1/0.0 | 6.0/0.0/0.0 | 9.0/2.0/0.0 | 9.0/9.0/0.0 |
| 5804d612 | 21 | 17 | 3.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/1.8/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 2.0/0.0/0.0 | 3.0/1.5/0.0 |
| 5a7b3d41 | 5 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 2.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 1.1/0.1/0.0 |
| 6609654b | 8 | 6 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 4.0/3.0/0.0 | 4.0/3.0/0.0 | 4.0/3.0/0.0 | 1.0/0.9/0.0 | 1.1/2.0/0.0 | 3.0/2.0/0.0 | 2.6/2.7/0.0 | 2.8/2.7/0.0 | 2.8/2.8/0.0 |
| 878b041a | 4 | 3 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.9/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 2.4/1.1/0.0 |
| 9a881b9b | 10 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 4.0/2.0/0.0 | 4.0/2.0/0.0 | 7.0/4.1/0.1 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.9/0.1/0.0 | 0.8/0.0/0.0 | 1.0/0.0/0.0 | 3.9/3.5/0.0 |
| a0680e7d | 8 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.9/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 |
| a478b456 | 9 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/2.0/0.0 | 0.0/2.0/0.0 | 0.0/2.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/1.9/0.8 | 0.0/1.9/0.8 | 0.0/2.1/0.2 | 0.0/1.9/0.8 |
| ba7bfb15 | 8 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 4.0/0.0/0.0 | 4.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 3.9/0.1/0.0 | 4.0/0.1/0.0 |
| cbe2275d | 5 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 3.0/0.1/0.0 | 3.0/0.1/0.0 | 0.0/0.0/0.0 | 0.1/0.0/0.0 | 1.9/0.0/0.0 | 3.0/0.1/0.0 | 3.0/0.3/0.1 | 3.0/0.5/0.1 |
| d3793acf | 6 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.1/0.0/0.0 | 2.5/0.1/0.1 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 |
| d6f84577 | 21 | 13 | 0.9/0.0/0.0 | 8.9/0.0/0.0 | 14.9/0.0/0.0 | 14.9/0.0/0.0 | 14.9/0.0/0.0 | 14.9/1.0/0.0 | 0.0/0.0/0.0 | 3.0/0.0/0.0 | 0.0/0.0/0.0 | 7.0/0.0/0.0 | 11.8/0.0/0.0 | 12.9/0.2/0.0 |
| dcc94faf | 4 | 4 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.9/0.1/0.0 | 2.0/0.1/0.0 |
| f07ca109 | 6 | 3 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/2.2/0.0 | 2.0/2.2/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.8/0.7/0.0 | 2.0/2.2/0.0 | 2.0/2.2/0.0 | 2.0/2.2/0.0 |
| f718933d | 13 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 3.0/1.0/0.0 | 3.0/1.0/0.0 | 3.0/2.0/0.1 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 1.0/1.1/0.0 | 1.0/1.1/0.0 |
| fa10610a | 7 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 4.4/0.0/0.0 | 6.4/2.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 1.0/0.0/0.0 | 1.9/0.0/0.0 | 4.1/2.0/0.0 | 4.1/2.0/0.0 |
| pooled | 266 | 198 | 41.48/2.05/0.00 | 56.48/3.14/0.00 | 71.48/7.14/0.00 | 99.48/16.14/0.00 | 120.14/19.52/0.90 | 135.52/40.00/2.81 | 24.05/4.86/0.00 | 51.71/10.14/0.00 | 70.62/11.33/0.76 | 78.29/17.48/0.86 | 109.38/25.57/0.33 | 123.38/41.48/1.05 |

**Extended menu (SECONDARY)**

| token | n | groups | tight | strict | mid | wide | balanced | loose | tight* | strict* | mid* | wide* | balanced* | loose* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 32.5/0.0/0.0 | 36.0/0.0/0.0 | 3.0/0.0/0.0 | 14.9/0.0/0.0 | 23.9/0.0/0.0 | 27.0/0.0/0.0 | 27.0/0.0/0.0 | 32.2/2.1/0.2 |
| 0fb4af4a | 27 | 25 | 11.9/2.0/0.0 | 11.9/2.0/0.0 | 11.9/2.0/0.0 | 11.9/2.0/0.0 | 11.9/2.0/0.0 | 14.9/2.0/0.0 | 0.0/0.0/0.0 | 6.0/0.0/0.0 | 6.7/1.1/0.0 | 8.0/2.0/0.0 | 9.1/2.0/0.0 | 14.9/3.9/0.0 |
| 14df4932 | 27 | 11 | 0.0/0.0/0.0 | 1.0/1.0/0.0 | 4.0/2.0/0.0 | 17.0/3.0/0.0 | 17.0/3.0/0.0 | 21.5/6.0/0.0 | 15.0/2.0/0.0 | 15.9/3.0/0.0 | 15.9/3.0/0.0 | 16.0/3.0/0.0 | 17.0/4.6/0.0 | 22.0/6.0/0.0 |
| 1f744acf | 4 | 4 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.1/0.1/0.0 | 0.1/0.1/0.9 | 0.1/0.1/0.9 | 0.0/0.0/0.0 | 1.0/2.5/0.6 | 0.0/0.0/0.0 | 0.0/0.1/0.0 | 0.0/0.1/0.1 | 0.0/0.1/0.1 |
| 27db8e2f | 18 | 13 | 1.0/2.0/0.0 | 4.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/2.0/0.0 | 10.0/3.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.3/0.0 | 4.2/2.0/0.0 | 7.3/2.0/0.1 |
| 30bc3e44 | 6 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 2.0/0.9/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 | 1.0/1.0/0.0 |
| 31e14d41 | 12 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 6.0/2.0/0.0 | 9.0/2.0/0.0 | 9.0/8.7/0.0 | 5.0/0.0/0.0 | 6.0/0.0/0.0 | 7.0/0.1/0.0 | 6.0/0.0/0.0 | 9.0/2.0/0.0 | 9.0/9.0/0.0 |
| 5804d612 | 21 | 17 | 0.0/0.0/0.0 | 4.9/0.0/0.0 | 4.9/0.0/0.0 | 4.9/0.0/0.0 | 4.9/0.0/0.0 | 4.9/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 0.0/0.0/0.0 | 4.0/0.0/0.0 | 5.0/0.0/0.0 | 6.9/0.9/0.0 |
| 5a7b3d41 | 5 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 2.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 1.1/0.1/0.0 |
| 6609654b | 8 | 6 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/1.0/0.0 | 4.0/3.0/0.0 | 4.0/3.0/0.0 | 1.0/0.9/0.0 | 1.0/1.0/0.0 | 3.0/2.0/0.0 | 2.6/1.1/0.0 | 2.8/2.7/0.0 | 2.8/2.8/0.0 |
| 878b041a | 4 | 3 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.9/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 |
| 9a881b9b | 10 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 4.0/2.0/0.0 | 4.0/2.0/0.0 | 7.0/4.1/0.1 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.9/0.1/0.0 | 0.0/0.0/0.0 | 1.1/0.1/0.0 | 3.8/3.5/0.0 |
| a0680e7d | 8 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.9/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 |
| a478b456 | 9 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 0.0/2.0/0.0 | 0.0/2.0/0.0 | 0.0/1.0/0.0 | 0.0/1.0/0.0 | 0.0/1.7/0.0 | 0.0/1.9/0.8 | 0.0/1.9/0.8 | 0.0/1.9/0.8 |
| ba7bfb15 | 8 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 4.0/0.0/0.0 | 4.0/0.0/0.0 | 4.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 3.9/0.1/0.0 | 4.0/0.1/0.0 |
| cbe2275d | 5 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.1/0.0 | 3.0/0.1/0.0 | 3.0/0.1/0.0 | 0.0/0.0/0.0 | 0.1/0.0/0.0 | 1.9/0.0/0.0 | 2.0/0.1/0.0 | 3.0/0.1/0.0 | 3.0/0.5/0.1 |
| d3793acf | 6 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 2.5/0.1/0.1 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 3.0/0.0/0.0 | 3.0/0.0/0.0 |
| d6f84577 | 21 | 13 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 8.0/0.0/0.0 | 8.0/0.0/0.0 | 8.0/0.0/0.0 | 15.0/1.0/0.0 | 0.0/0.0/0.0 | 6.0/0.0/0.0 | 3.2/0.0/0.0 | 7.0/0.0/0.0 | 8.0/0.0/0.0 | 9.3/0.2/1.4 |
| dcc94faf | 4 | 4 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 2.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.9/0.0/0.0 | 2.0/0.0/0.0 |
| f07ca109 | 6 | 3 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 2.1/2.2/0.0 | 2.7/2.2/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.9/0.7/0.0 | 2.0/2.2/0.0 | 2.0/2.2/0.0 | 2.7/2.2/0.0 |
| f718933d | 13 | 8 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 3.0/1.0/0.0 | 3.0/1.0/0.0 | 3.0/2.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/1.0/0.0 | 1.0/1.2/0.0 | 1.0/1.2/0.0 |
| fa10610a | 7 | 5 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 1.0/0.0/0.0 | 6.4/2.0/0.0 | 0.0/0.0/0.0 | 1.0/0.0/0.0 | 1.0/0.0/0.0 | 1.9/0.0/0.0 | 4.1/1.9/0.0 | 4.1/2.0/0.0 |
| pooled | 266 | 198 | 45.48/4.00/0.00 | 54.38/5.00/0.00 | 71.38/7.00/0.00 | 109.57/14.14/0.00 | 122.67/21.38/0.90 | 151.05/39.29/1.05 | 24.00/3.95/0.00 | 53.95/8.48/0.57 | 71.38/10.57/0.00 | 81.52/13.62/0.76 | 105.14/22.86/0.81 | 132.24/40.57/2.67 |

### 6.5 Predicted data-efficiency curve

The same definition with the training groups of F capped at g (section 5.2): F is scored as an inner family of the other
21 splits, under the configuration picked for it, with at most g of its training groups in every fold. `run.py
--inner-only` does not compute this. It was computed with the registered functions (`nested.keep_first`,
`nested.make_learner`, `Bench.cv` inside the inner universes, the prior fitted without both families) by a separate helper
script; its last column reproduces section 6.1 exactly, which checks the helper.
Cells: predicted TP / "!" FP / other FP, n = 266 positives in 198 groups; in brackets the predicted number of folds, of
110 (22 families x 5), in which no rule is emitted.

**Conservative menu**

| point | g = 1 | g = 2 | g = 3 | g = 5 | all groups |
|---|---|---|---|---|---|
| tight | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 41.48 / 2.05 / 0.00 [91.0] |
| strict | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 56.48 / 3.14 / 0.00 [84.0] |
| mid | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 71.48 / 7.14 / 0.00 [76.0] |
| wide | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 19.00 / 14.95 / 0.00 [76.0] | 71.19 / 25.05 / 0.00 [42.0] | 99.48 / 16.14 / 0.00 [42.0] |
| balanced | 32.14 / 16.95 / 3.76 [0.0] | 59.48 / 20.76 / 1.00 [0.0] | 79.48 / 30.67 / 3.05 [0.0] | 91.86 / 28.43 / 0.90 [0.0] | 120.14 / 19.52 / 0.90 [0.0] |
| loose | 32.14 / 16.95 / 3.76 [0.0] | 59.52 / 20.86 / 1.00 [0.0] | 83.52 / 33.57 / 3.05 [0.0] | 103.14 / 40.62 / 2.86 [0.0] | 135.52 / 40.00 / 2.81 [0.0] |
| tight* | 12.00 / 1.00 / 0.00 [0.0] | 18.00 / 1.00 / 0.00 [0.0] | 24.00 / 3.05 / 0.00 [0.0] | 20.00 / 3.14 / 0.00 [0.0] | 24.05 / 4.86 / 0.00 [0.0] |
| strict* | 24.67 / 13.48 / 2.00 [0.0] | 26.14 / 4.71 / 0.00 [0.0] | 27.43 / 9.10 / 0.00 [0.0] | 28.05 / 7.10 / 0.00 [0.0] | 51.71 / 10.14 / 0.00 [0.0] |
| mid* | 41.95 / 25.86 / 4.57 [0.0] | 42.86 / 14.81 / 0.00 [0.0] | 47.71 / 19.33 / 0.86 [0.0] | 44.90 / 13.57 / 0.76 [0.0] | 70.62 / 11.33 / 0.76 [0.0] |
| wide* | 32.19 / 18.81 / 3.76 [0.0] | 44.52 / 17.62 / 1.57 [0.0] | 66.95 / 27.43 / 0.86 [0.0] | 59.62 / 20.00 / 0.86 [0.0] | 78.29 / 17.48 / 0.86 [0.0] |
| balanced* | 35.00 / 21.43 / 3.76 [0.0] | 54.14 / 22.62 / 2.05 [0.0] | 71.05 / 34.19 / 2.00 [0.0] | 89.33 / 28.90 / 0.52 [0.0] | 109.38 / 25.57 / 0.33 [0.0] |
| loose* | 35.14 / 22.43 / 3.81 [0.0] | 57.38 / 25.05 / 1.76 [0.0] | 80.05 / 39.76 / 2.81 [0.0] | 96.29 / 42.14 / 2.86 [0.0] | 123.38 / 41.48 / 1.05 [0.0] |

**Extended menu**

| point | g = 1 | g = 2 | g = 3 | g = 5 | all groups |
|---|---|---|---|---|---|
| tight | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 45.48 / 4.00 / 0.00 [98.0] |
| strict | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 54.38 / 5.00 / 0.00 [89.0] |
| mid | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 71.38 / 7.00 / 0.00 [78.0] |
| wide | 0.00 / 0.00 / 0.00 [110.0] | 0.00 / 0.00 / 0.00 [110.0] | 29.14 / 6.95 / 0.00 [80.0] | 76.24 / 21.24 / 0.00 [26.0] | 109.57 / 14.14 / 0.00 [26.0] |
| balanced | 31.62 / 17.86 / 3.76 [0.0] | 57.62 / 21.90 / 1.00 [0.0] | 81.81 / 35.62 / 5.57 [0.0] | 89.33 / 28.48 / 0.90 [0.0] | 122.67 / 21.38 / 0.90 [0.0] |
| loose | 31.62 / 17.86 / 3.76 [0.0] | 58.29 / 24.19 / 1.00 [0.0] | 91.29 / 39.57 / 5.57 [0.0] | 108.14 / 40.62 / 4.76 [0.0] | 151.05 / 39.29 / 1.05 [0.0] |
| tight* | 12.00 / 13.00 / 12.38 [0.0] | 18.00 / 1.00 / 0.00 [0.0] | 24.00 / 3.05 / 0.00 [0.0] | 20.00 / 3.00 / 0.00 [0.0] | 24.00 / 3.95 / 0.00 [0.0] |
| strict* | 29.05 / 20.90 / 5.00 [0.0] | 22.86 / 1.38 / 0.00 [0.0] | 29.05 / 11.19 / 0.48 [0.0] | 30.05 / 9.10 / 0.57 [0.0] | 53.95 / 8.48 / 0.57 [0.0] |
| mid* | 30.52 / 17.14 / 3.52 [0.0] | 43.43 / 14.48 / 1.00 [0.0] | 48.90 / 18.43 / 0.10 [0.0] | 39.24 / 14.52 / 0.00 [0.0] | 71.38 / 10.57 / 0.00 [0.0] |
| wide* | 31.33 / 17.67 / 3.71 [0.0] | 50.90 / 12.29 / 0.00 [0.0] | 57.24 / 18.29 / 0.81 [0.0] | 50.86 / 17.05 / 0.76 [0.0] | 81.52 / 13.62 / 0.76 [0.0] |
| balanced* | 33.38 / 18.24 / 3.76 [0.0] | 53.71 / 19.95 / 1.76 [0.0] | 76.52 / 30.90 / 3.48 [0.0] | 84.14 / 28.10 / 2.62 [0.0] | 105.14 / 22.86 / 0.81 [0.0] |
| loose* | 33.48 / 18.29 / 3.76 [0.0] | 57.29 / 26.71 / 1.76 [0.0] | 87.43 / 37.48 / 3.76 [0.0] | 101.48 / 42.24 / 4.86 [0.0] | 132.24 / 40.57 / 2.67 [0.0] |

Read with care: the budgets were enforced with all training groups only, and nothing was picked on capped sizes. The
predicted false positives do not fall as groups are removed. On the conservative menu the balanced point (budget 21)
predicts 30.67 "!" FP at g = 3 and 28.43 at g = 5 against 19.52 with all groups, and the wide point (budget 15) predicts
25.05 at g = 5 against 16.14. With one group the balanced point predicts 32.14 TP of 266 at 16.95 "!" FP and 3.76 other FP.

### 6.6 Spread of the predictions over the splits

A prediction is a sum over the 22 families of a mean of 21 inner scores (one per split that holds the family as an inner
family). The table shows how much that sum moves when one of the 21 scores is drawn for each family instead of the mean:
the standard deviation of the sum (families drawn independently) and the sums of the per-family minima and maxima.

| menu | point | predicted TP / "!" FP / other FP | standard deviation of TP / "!" FP / other FP | sum of the per-family minima | sum of the per-family maxima |
|---|---|---|---|---|---|
| conservative | tight | 41.48 / 2.05 / 0.00 | 0.54 / 0.21 / 0.00 | 40 / 2 / 0 | 42 / 3 / 0 |
| conservative | strict | 56.48 / 3.14 / 0.00 | 0.54 / 0.48 / 0.00 | 55 / 3 / 0 | 57 / 6 / 0 |
| conservative | mid | 71.48 / 7.14 / 0.00 | 0.54 / 0.48 / 0.00 | 70 / 7 / 0 | 72 / 10 / 0 |
| conservative | wide | 99.48 / 16.14 / 0.00 | 0.54 / 0.48 / 0.00 | 98 / 16 / 0 | 100 / 19 / 0 |
| conservative | balanced | 120.14 / 19.52 / 0.90 | 1.38 / 1.18 / 0.29 | 116 / 18 / 0 | 123 / 26 / 1 |
| conservative | loose | 135.52 / 40.00 / 2.81 | 2.04 / 1.47 / 0.92 | 127 / 35 / 0 | 139 / 48 / 7 |
| conservative | tight* | 24.05 / 4.86 / 0.00 | 0.37 / 0.36 / 0.00 | 23 / 3 / 0 | 25 / 5 / 0 |
| conservative | strict* | 51.71 / 10.14 / 0.00 | 0.94 / 0.47 / 0.00 | 46 / 9 / 0 | 55 / 13 / 0 |
| conservative | mid* | 70.62 / 11.33 / 0.76 | 2.21 / 1.49 / 0.43 | 57 / 7 / 0 | 80 / 18 / 1 |
| conservative | wide* | 78.29 / 17.48 / 0.86 | 0.95 / 1.63 / 0.52 | 73 / 12 / 0 | 79 / 23 / 2 |
| conservative | balanced* | 109.38 / 25.57 / 0.33 | 2.67 / 1.76 / 0.52 | 97 / 20 / 0 | 114 / 37 / 3 |
| conservative | loose* | 123.38 / 41.48 / 1.05 | 3.13 / 2.66 / 0.80 | 112 / 31 / 0 | 135 / 58 / 7 |
| extended | tight | 45.48 / 4.00 / 0.00 | 0.54 / 0.00 / 0.00 | 44 / 4 / 0 | 46 / 4 / 0 |
| extended | strict | 54.38 / 5.00 / 0.00 | 0.62 / 0.00 / 0.00 | 52 / 5 / 0 | 55 / 5 / 0 |
| extended | mid | 71.38 / 7.00 / 0.00 | 0.62 / 0.00 / 0.00 | 69 / 7 / 0 | 72 / 7 / 0 |
| extended | wide | 109.57 / 14.14 / 0.00 | 0.74 / 0.48 / 0.00 | 107 / 14 / 0 | 112 / 17 / 0 |
| extended | balanced | 122.67 / 21.38 / 0.90 | 0.85 / 1.08 / 0.29 | 120 / 20 / 0 | 127 / 25 / 1 |
| extended | loose | 151.05 / 39.29 / 1.05 | 2.29 / 1.28 / 0.56 | 140 / 37 / 0 | 156 / 46 / 4 |
| extended | tight* | 24.00 / 3.95 / 0.00 | 0.00 / 0.21 / 0.00 | 24 / 3 / 0 | 24 / 4 / 0 |
| extended | strict* | 53.95 / 8.48 / 0.57 | 0.37 / 0.93 / 0.85 | 52 / 7 / 0 | 55 / 11 / 2 |
| extended | mid* | 71.38 / 10.57 / 0.00 | 2.38 / 1.45 / 0.00 | 56 / 7 / 0 | 84 / 18 / 0 |
| extended | wide* | 81.52 / 13.62 / 0.76 | 0.89 / 1.34 / 0.43 | 79 / 11 / 0 | 83 / 20 / 1 |
| extended | balanced* | 105.14 / 22.86 / 0.81 | 1.64 / 1.77 / 0.48 | 98 / 16 / 0 | 111 / 31 / 2 |
| extended | loose* | 132.24 / 40.57 / 2.67 | 2.46 / 2.14 / 1.34 | 122 / 30 / 0 | 146 / 54 / 10 |

This is the spread that comes from the split alone (which other family is missing from the universe and from the prior).
It does not contain the sampling noise of 266 positives in 198 groups. It also leaves out the difference between an inner
universe and the full one: an inner universe lacks the related rows of one other family, on average 17.6 of the 799 rows
(12.1 rows of that family, 3.5% of the 348 rows whose label has no "!", and 5.4 of the 451 "!" rows, 1.2%; between 0 and
29 "!" rows depending on the family). The outer pass sees these rows as negatives, so slightly more false positives than
predicted are to be expected.

## 7. Decision rule (fixed in advance)

- **Criterion A** at a point: at least 5 of the 22 families have recall >= 0.90 and zero false positives ("!" FP = 0 and
  other FP = 0) in the outer pass.
- **Criterion B** at a point: pooled outer TP >= 120 of 266 with pooled "!" FP <= 5 and pooled other FP <= 1.
- Both criteria are evaluated at every one of the 24 registered points and all 48 outcomes are reported.
- **The breakthrough threshold counts as MET only if criterion A or criterion B is met at one of the six points of the
  primary series (tight, strict, mid, wide, balanced, loose) of the conservative menu, in the registered series AND in
  the fold-clean series at that same point.** Met in the registered series only: reported as "met only with the prior
  that reads held-out rows of other labels", and it does not count.
- A criterion met only at a starred point or only on the extended menu is secondary analysis: it is reported and does not
  count.
- The curve, the baseline and the control do not enter the decision. If memorise-exact is not 0 / 0 or the shuffled-label
  control exceeds its bound (section 5.3), the outer numbers are reported as not interpretable until the cause is found.

**Prediction: neither criterion is met at any of the 24 points.**
- Criterion A: the predicted count is 0 at every point of the conservative menu (the best family is predicted at recall
  0.88 with no false positive) and at most 1 on the extended menu (its loose point).
- Criterion B: at the primary points of the conservative menu whose predicted "!" FP is within 5, the predicted TP is 41.5
  (tight) and 56.5 (strict); the points that predict 120 TP or more have 19.5 (balanced) and 40.0 (loose) "!" FP.
- Known before the outer pass, whatever the rules do (section 6.3): at the tight and strict points of both menus
  criterion B cannot be met (at most 93 and 117 positives can be detected on the conservative menu, 65 and 94 on the
  extended one) and criterion A cannot be met (at most 3 and 4 families, 2 and 3 on the extended menu, can still reach
  recall 0.90). At the mid point criterion A would need every one of the 5 families that can still reach it.

No tolerance band is registered for the agreement between predicted and outer numbers; both are reported side by side.

## 8. What these numbers can and cannot support (written before the outer pass)

- **The predictions are near-equivalents of the outer numbers.** Each family is scored as an inner family of the other
  21 splits, which differs from its outer evaluation only in that one other family is absent from the universe and from
  the prior. The outer pass therefore CONFIRMS the bookkeeping; it is not an independent test of the design.
  Section 6.6 gives the spread of a prediction over the choice of that other family.
- **The design was iterated on pooled inner numbers.** Menus, miners, priors, the own-table weight, cover variants, the
  grid, the gate list, the base point and the budgets were chosen while looking at pooled inner numbers of all 22
  families, over roughly 100 pipeline variants (about 65 in the main line of work, the rest in parallel exploration lines). The nested procedure protects only the picks of section 4
  (which configuration, which gate).
- **The low-false-positive points are reached by abstaining, not by better rules.** On the conservative menu a rule is
  predicted to detect anything for 5 of 22 families at the tight point, 6 at strict, 7 at mid and 11 at wide; one family
  (37 positives in 35 groups) carries 78% of the predicted TP at tight and 58% at strict, three families carry 95% and
  91%. Families with few groups get no rule there. The data-efficiency curve of the tight, strict and mid points is zero
  at every size by construction, and that of the wide point at 1 and 2 groups (sections 5.2 and 6.5).
- **Picks are winners.** A pick is the best of 153 (stage 1), of 10 (stage 2) or of 102 (starred) on 21 families, so its
  inner score is optimistic, and a family whose own false positives bind the budget gets a looser configuration in its
  own split, where they are absent. The predictions already show both effects: the one-stage reference picks overshoot
  their budgets (conservative menu: budget 2 -> 4.86 predicted "!" FP, budget 4 -> 10.14); the two-stage picks stay close
  to them on the conservative menu (2 -> 2.05, 4 -> 3.14, 9 -> 7.14, 15 -> 16.14, 21 -> 19.52, 40 -> 40.00 with 2.81 other
  FP against a budget of 1) and less so on the extended menu (2 -> 4.00, 4 -> 5.00).
- **The own-table weight is one value of a band.** In development (PROGRESS.md, checkpoint 5c; not re-run for this
  text) the weights 8, 32 and 64 gave strict points of 50.2 / 4.2, 52.0 / 7.9 and 48.2 / 6.3 predicted TP / "!" FP on the
  conservative menu, against 56.5 / 3.1 for the registered weight 16, which was fixed before that sweep. The registered
  strict point is at the favourable edge of this band; the outer pass should be read against the band, not the single
  number.
- **The menu of structure classes is hand-made, and it was shaped on these families.** Atom parameters, priors and picks
  are fitted from data; the menu itself (fixed-offset bytes, length arithmetic, keyed invariants, record tilings, text
  syntax) and about 85 search caps and grids are set by hand, and several structure classes were added after reading the
  inner false positives of these same 22 families. The leave-one-family-out split does not control for that. The audit
  (RESULT.md) found no protocol constant, field layout, vocabulary or branch on a family in the conservative menu, classed
  19 choices as "generic but debatable", and found that the primary result leans on two of them: removing the keyed
  all-zero-region consequent moves the predicted balanced point from 120.1 / 19.5 to 104.7 / 21.4 (TP / "!" FP) and the
  tight point from 41.5 / 2.0 to 23.5 / 3.0; removing the record miner gives 110.2 / 21.2 at balanced. The transport-blind
  variant of section 3.1 (c) predicts 41.8 / 2.0, 56.8 / 4.1, 65.8 / 6.1, 97.8 / 14.2, 120.5 / 20.5 and 135.6 / 40.0 at the
  six primary points (single inner-only runs of the audit).
- **The extended menu is not claimed to be free of format knowledge.** Its variable-length length code coincides with the
  length rule of one encoding standard (needed by 2 of the 22 families), its chained byte view fires for 1 family, its
  transport-keyed items for 2. It is reported only to show how little the primary result would change with these items;
  nothing on it counts for the decision.
- **Held-out rows of other labels reach the registered prior (section 2).** Review experiment on inner folds (one split,
  cover 2, base threshold; TP / "!" FP / other FP pooled over 21 inner families): registered prior 120 / 20 / 1; prior
  without the rows of the held-out fold 117 / 22 / 1; four size-matched controls that leave out one TRAINING fold instead
  114 to 120 / 20 to 23 / 0 to 2. The held-out fold is not special beyond its share of the data; the fold-clean series of
  the outer pass measures the same thing on the outer families.
- **Independent review before the freeze** (three reviewers on the code of commit `43cd0b9`; their fixes are in the
  registered commit and left the `--inner-only` JSON byte-identical): no leak of held-out positives, "!" rows or
  outer-family rows into a rule, a prior or a pick was found; an independent re-implementation of the pick reproduced all
  264 (point, family) picks, inner scores and predictions of the conservative menu; one finding was fixed (the families of
  the prior were chosen by testing the "!" prefix of the label inside learner code; now by the row flag).
- **Selected-on.** If anything is changed after the outer numbers are seen, both runs are reported and the later one is
  labelled "selected-on".

## Appendix A. Registered constants as they stand in the code

Each row is a Python expression over the modules of this folder and its value; a script evaluated every row against the
code when this file was written. (`default(f, p)` is the default value of parameter p of f.)

| what | where | value |
|---|---|---|
| folds | `fdata.FOLDS` | `5` |
| NEAR threshold (byte edit distance) | `fdata.NEAR` | `2` |
| data sha256 prefix | `fdata.TRAFFIC_SHA_PREFIX` | `'a2e4836492fd'` |
| number of target tokens | `len(fdata.TARGET_TOKENS)` | `22` |
| thresholds tau | `nested.TAUS` | `(0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)` |
| covers | `nested.COVERS` | `(0, 1, 2)` |
| gates | `nested.GATES` | `(0, 2, 3, 4, 5, 6, 8, 10, 12, 16)` |
| budgets (name, "!" FP, other FP) | `nested.BUDGETS` | `(('tight', 2, 1), ('strict', 4, 1), ('mid', 9, 1), ('wide', 15, 1), ('balanced', 21, 1), ('loose', 40, 1))` |
| base point | `nested.BASE_POINT` | `'balanced'` |
| suffix of the reference points | `nested.REF` | `'*'` |
| menus (name, engines, late engine) | `nested.MENUS` | `(('conservative', ('gt-plain', 'bucket-plain'), ('own-plain',)), ('extended', ('gt-all', 'bucket-all'), ('own-all',)))` |
| stage-1 grid, ablation grid | `len(nested.grid(('gt-plain', 'bucket-plain', 'own-plain'))), len(nested.grid(('gt-plain', 'bucket-plain')))` | `(153, 102)` |
| first and last configuration of the stage-1 grid | `nested.grid(('gt-plain', 'bucket-plain', 'own-plain'))[0], nested.grid(('gt-plain', 'bucket-plain', 'own-plain'))[-1]` | `(('gt-plain', 0, 0.005, 0), ('own-plain', 2, 1.0, 0))` |
| curve sizes | `nested.SIZES` | `(1, 2, 3, 5)` |
| seed of the label permutation | `nested.PERMUTE_SEED` | `20261218` |
| miners of the conservative menu | `nested.MINERS_PLAIN` | `(('mine', 'mine'), ('plain', 'mine_rel_plain_all'), ('plain', 'mine_tlv_plain'), ('plain', 'mine_text_plain_all'))` |
| miners of the extended menu | `nested.MINERS_ALL` | `(('mine', 'mine'), ('m_rel', 'mine_rel_all'), ('m_tlv', 'mine_tlv'), ('m_text', 'mine_text_all'))` |
| estimator and miners of the six engines | `[(e, nested.ENGINES[e][0], nested.ENGINES[e][1] is nested.MINERS_PLAIN) for e in ('gt-plain', 'bucket-plain', 'own-plain', 'gt-all', 'bucket-all', 'own-all')]` | `[('gt-plain', 'gt', True), ('bucket-plain', 'bucket', True), ('own-plain', 'own', True), ('gt-all', 'gt', False), ('bucket-all', 'bucket', False), ('own-all', 'own', False)]` |
| weight of the own table | `nested.ENGINES['own-plain'][2], nested.ENGINES['own-all'][2]` | `({'w_own': 16.0}, {'w_own': 16.0})` |
| own table needs this many training groups | `default(xc_prior.XEngine.__init__, 'own_min')` | `2` |
| other options of the own engine are off | `[default(xc_prior.XEngine.__init__, p) for p in ('gamma', 'loo', 'kind')]` | `[0.0, 0, 'gt']` |
| simulated split sizes | `learn.SPLIT_SIZES` | `(1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30)` |
| repetitions per size | `default(learn.Engine.__init__, 'split_reps')` | `4` |
| count tables: cap per cell, pseudo-observations | `default(learn.Engine.__init__, 'cap'), default(learn.Engine.__init__, 'shrink')` | `(8.0, 4.0)` |
| count tables: support buckets (upper edge, name) | `learn.UB` | `((1, '1'), (2, '2'), (3, '3'), (4, '4'), (6, '5-6'), (9, '7-9'), (15, '10-15'))` |
| Good-Turing: cap per class, minimum weight | `default(learn.Engine.__init__, 'gt_cap'), default(learn.Engine.__init__, 'gt_min')` | `(40.0, 12.0)` |
| Good-Turing grid for a | `learn.GT_A` | `(0.02, 0.05, 0.1, 0.2, 0.35, 0.6, 1.0, 1.7, 3.0)` |
| Good-Turing grid for b | `learn.GT_B` | `(0.0, 0.5, 1.0, 2.0, 4.0, 8.0)` |
| Good-Turing: q is clipped | `learn.gt_q(0, 40, 0.02, 8.0), learn.gt_q(8, 1, 3.0, 0.0)` | `(0.001, 0.999)` |
| Good-Turing: caps of n1 and u | `learn.keys_of({'kind': 'lf', 'u': 99, 'n1': 99})[3:]` | `(8, 40)` |
| cover 1 score, cover 2 order | `'sc = rej / (q + 0.02) if negdrive != 2 else -q' in source(learn.build)` | `True` |
| base miner: start bytes, end bytes, length-field offsets, range of c | `mine.KS, mine.KE, mine.LF_K, mine.LF_ADJ` | `(64, 8, 24, (-8, 64))` |
| base miner: binary length fields | `mine.LF_BIN` | `((1, 'big'), (2, 'big'), (2, 'little'), (3, 'big'), (3, 'little'), (4, 'big'), (4, 'little'))` |
| base miner: digit widths of text length fields | `sorted({w for w, o in mine.LF_TXT}), sorted({o for w, o in mine.LF_TXT})` | `([1, 2, 3, 4, 5, 6, 8], ['dec', 'hex'])` |
| base miner: length moduli | `'for mod in (2, 4, 8)' in source(mine.mine)` | `True` |
| base miner: offset buckets | `[mine.posb(k) for k in (0, 3, 4, 7, 8, 15, 16, 31, 32)]` | `['a', 'a', 'b', 'b', 'c', 'c', 'd', 'd', 'e']` |
| keyed miner: key offsets, dependent offsets, field offsets, range of c | `m_rel.KK, m_rel.KJ, m_rel.LF_K, m_rel.ADJ` | `(48, 48, 24, (-8, 64))` |
| keyed miner: field widths | `m_rel.LF_FIELDS` | `((1, 'big'), (2, 'big'), (2, 'little'), (4, 'big'), (4, 'little'))` |
| keyed miner: sum offsets and windows, constants per key value, record sizes | `m_rel.SUM_K, m_rel.SUM_R, m_rel.CONST_MAX, m_rel.SIZES` | `(32, (2, 3, 4), 4, (2, 64))` |
| keyed miner: field-difference offsets, values needed (difference, count) | `m_rel.FD_K, m_rel.FD_NV, m_rel.CNT_NV` | `(24, 3, 3)` |
| keyed miner: bit keys, atom limit | `m_rel.BIT_KEYS, m_rel.MAX_ATOMS` | `(False, 300)` |
| record miner: start offsets, alternative starts, depth | `m_tlv.S_MAX, m_tlv.MAX_STARTS, m_tlv.DEPTH` | `(24, 3, 8)` |
| record miner: length encodings (extended menu) | `m_tlv.LES` | `('1', '2b', '2l', '4b', '4l', 'v')` |
| record miner: length encodings (conservative menu) | `plain.FIXED_LES` | `('1', '2b', '2l', '4b', '4l')` |
| record miner: number of codecs (tag width x length encoding x scope x padding) | `len(m_tlv.CODECS), sorted({c[0] for c in m_tlv.CODECS}), sorted({c[2] for c in m_tlv.CODECS}), sorted({c[3] for c in m_tlv.CODECS})` | `(108, [0, 1, 2], [0, 1], [1, 2, 4])` |
| record miner: structures needed, classes, addresses, atom limit | `m_tlv.MIN_SIG, m_tlv.MAX_CLASS, m_tlv.MAX_ADDR, m_tlv.MAX_ATOMS` | `(2, 2, 40, 300)` |
| record miner: child positions, value bytes, support levels | `m_tlv.IDX, m_tlv.BYTES_J, m_tlv.SUPPORT` | `((0, 1, 2, 3, -1), (0, 1), (1, 2, 3, 5))` |
| text miner: printable share for the identity view, printable head | `m_text.TXT_MIN, m_text.HEAD_MIN` | `(0.75, 4)` |
| text miner: transformed views (extended menu): share, gain, groups, top byte share | `m_text.VIEW_MIN, m_text.VIEW_GAIN, m_text.VIEW_UNITS, m_text.TOP_SHARE` | `(1.0, 0.125, 3, 0.3)` |
| text miner: limits of sets and positions | `m_text.MAX_DELIMS, m_text.TOK_MAX, m_text.KEY_MAX, m_text.VOC_MAX, m_text.ALPHA_MAX, m_text.END_MAX, m_text.POS_C, m_text.POS_CE, m_text.MAX_ATOMS` | `(6, 40, 48, 64, 48, 4, 16, 4, 300)` |
| earlier results shown side by side (name, TP, "!" FP, other FP) | `run.PRIORS` | `(('COVERAGE-1 stack C', 171, 163, 46), ('ASTRA-Q1', 60, 23, 1))` |
