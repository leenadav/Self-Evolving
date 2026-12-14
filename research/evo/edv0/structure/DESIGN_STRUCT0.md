# STRUCT-0: structure acquisition from labelled dev flows (design note, rev 1.1, 14 Dec 2026)

rev 1.1 folds in the CF's acceptance conditions, the M1 lane's interface additions and the red-team checklist (all 14 Dec, before any rev 2 tuning).

Owner: Synthesis lane. Reviewer: CF (design before code). Consumer: M1 lane (SYNTH-0/1). First user: Loop lane's VS-1.
Status: stage 1 ACCEPTED by the CF with conditions (rev 1.1). Dev-only, opt-in, record-only, default OFF. Nothing here is counted or touches the gate.

## 1. What it does

Given labelled sample flows of one target label T (the positives) and the other labelled flows of the same dev split (the
negatives), STRUCT-0 outputs a small, typed description of T's initial client message: which byte positions are stable, which
values each takes, which bytes encode the message length, and the length range. It also outputs the smallest conjunction of those
predicates that separates the positives from the negatives, with its dev error counts. SYNTH turns that into Go matchers; STRUCT-0
writes no code and reads no detector code.

This is the "structure acquisition" stage of the week-goal chain (roadmap, B1 input side). It is generic: it knows no family, port
or spec, and has no per-family branch.

## 2. Inputs and what it may read

- Rows `{transport, hex, records?, label}` of ONE dev traffic file given on the command line. It reads exactly those keys.
  It never reads `input_id`, `source`, `family_case`, `split` or `provenance` (`source` names the case id and family). The loader
  drops them on read, and a test writes scrambled values and renamed ids to a file, loads it through the real loader, and asserts
  byte-equal output.
- **Targets come from a declared list of burned labels** (`--targets FILE`, required for every run; a target not on it exits 2).
  Every other label is used as a negative only, never inferred. The list is supplied by the PI or KH in the project folder.
- Refused paths (same list as run/floor_acquire.py: `holdout`, `_h.jsonl`, the sealed folders, `/srv/edv0`, `research/evo/gate`),
  plus `e2e1_hidden`, `keyholder`, `custody`, the dev sets under key-holder custody (`dev_knockouts_3/4/5`, `dk3`, `dk4`, `dk5`,
  `DK5`) and the files that hold the unburned pool (`dev_traffic_full`, `cases.json`, `catalog`). A refused path exits 2 before
  the file is opened. Development uses burned families only.
- The positives are the rows whose label equals T; T is given by the caller (in VS-1: the gap's reference label). Negatives are all
  other rows of the same split, that is the other families' labelled flows and the status rows. A counted run needs a prereg line
  saying where its negatives come from (open, tied to Lee's decision 4). Negatives are `!malformed` / `!incomplete` / `!unknown` included (truncated or mutated T messages are the hard negatives).
- Message = the first client payload (`hex`, or the first `C` record). Server bytes are not used in v1.

Knowledge class: the labels are SUPPLIED; every structure record is ACQUIRED (`provenance: "acquired"`,
`source: "struct0: labelled dev flows of the target label"`). Each record carries `messages_sha256`, the sha256 of the sorted `transport:hex` lines of its positives, so a
reviewer can tell what it saw. Under R-none (labels withheld) STRUCT-0 refuses to run: it needs labels by construction. Whether the
engine may see F's labelled dev split is Lee's decision 4 in the roadmap; until then this is dev-only.

## 3. Inference (all parameters fixed here, before any committed result)

Offsets are anchored at byte 0. `N` = number of positives; nothing is emitted when N < 4 (`abstain: too_few`).

1. **Transport and length.** The transport set of the positives; `len_min`, `len_max`, and the distinct lengths when there are at
   most 8.
2. **Stable positions with value clusters.** For each offset k < min(64, shortest positive), the value multiset of byte k. Offset k
   is `const` when it has 1 distinct value, and `enum` when it has 2 to 4 distinct values and every value occurs at least twice
   (else `free`). An `enum` keeps its values and their counts.
3. **Length fields.** For each offset k < 16, width w in {1, 2, 4}, order in {big, little}: the field value v is a length field
   when `v == len(msg) - c` for one constant c in [-4, 64] on every positive, and the positives have at least 3 distinct lengths
   (otherwise a constant byte would trivially pass). Also the one-byte BER form at offset 1 after a `const` tag (`v < 0x80`, or
   `0x81`/`0x82` followed by 1 or 2 length bytes), with the same 3-lengths rule. Every match is kept, ordered by (k, w).
4. **ASCII prefix.** When all positives are at least 90% printable ASCII: the longest common prefix, and the value cluster of the
   first token (bytes up to the first space, `\r` or `\n`; at most 4 values, as in step 2).
5. **Separating conjunction (greedy, deterministic).** Candidate predicates: transport; `len >= len_min`; `len <= len_max`; each
   length field; each `const`; each `enum` (membership); the ASCII prefix. Start from the transport predicate. Repeatedly add the
   predicate that removes the most still-matching negatives, ties broken by kind order (length field, const, enum, prefix, length
   bound) and then by lower offset; a predicate must keep every positive. Stop when no negative matches or no predicate removes
   one. Output the conjunction, `neg_fp` (negatives still matching) and `separated` (neg_fp == 0).
6. **Generalisation diagnostic (dev only).** A NEAR-grouped 5-fold split of positives AND negatives (CF, 14 Dec): messages within
   byte Levenshtein distance 2 are joined into one group (union-find, so chains join), fold = sha256(seed + the group's smallest
   message hex) mod 5, seed = messages_sha256 of the positives. Output field `cv.grouping = "near2"`. It is still optimistic
   compared with the KH's held-out split and is NEVER a Day 4 number; Day 4 numbers come from the KH's NEAR-grouped split.
   Infer steps 1 to 5 on the other 4 folds, and count on the held-out fold: positive recall `[hit, n]`, held-out negative matches
   `[fp, n]`, and the exact-match MEMORISE baseline `[hit, n]` (a held-out positive whose bytes equal a training positive). Counts
   with n, never rates alone. A permuted-label control (labels shuffled by a fixed seed, same procedure) is run beside it and should
   find nothing. This is a diagnostic for the Day 4 discussion, not a gate input and not a selection rule. Dev CV understates the
   gap to an honest holdout: the red team counts about 75% of dev-holdout positives as byte copies of dev rows, which is why the
   split is NEAR-grouped and the MEMORISE baseline is reported beside it.

### 3a. Construction and decision labels (fixed 14 Dec, before any rev 2 tuning)

A declared target's class is `construction` when the first hex digit of sha256("struct0-labels-v1:" + label) is 0 to 7, else
`decision`. Rev 2 and later development look at construction targets only (`--all-labels` defaults to `--only construction`). The
Day 4 dev result is judged on decision targets only, once. The class list and its digest are written to the project folder when the
burned target list is declared, and cited to the PI and CF then. (A first split over all 22 dev-set-1 labels was computed and then
withdrawn, because 19 of those labels are not burned; see section 7.)

### 3b. Determinism

No step depends on dict or set iteration order: every set is sorted before use, ties are broken as in step 5, folds are hashed from
bytes. A test runs the CLI under PYTHONHASHSEED 0, 1 and 4242 and asserts byte-equal output.

### 3c. Fixed rules

The abstain rules (N < 4; a length field needs >= 3 distinct lengths) and every constant of section 3 are fixed by this note. Any
change after the first result is a new revision with its reason, never an edit.

The ranking in step 5 uses dev labels. That is intended (it is "learn a profile from labelled flows"), and it is why any result on
a dev family is a dev result only.

## 4. Output interface (`structure/1`, agreed with the M1 lane before SYNTH-1)

One JSON object per target label:

    {"schema": "structure/1", "target": T, "n_pos": N, "n_neg": M, "messages_sha256": "...",
     "transport": ["tcp"], "length": {"min": a, "max": b, "values": [...] | null},
     "positions": [{"offset": k, "kind": "const"|"enum", "values": [v...], "counts": [n...]}],
     "length_fields": [{"offset": k, "width": w, "order": "big"|"little"|"ber", "adjust": c}],
     "ascii": null | {"prefix_hex": "...", "first_token": [..]},
     "const_runs": [{"offset": k, "hex": "...", "len": n}],
     "conjunction": [{"pred": "transport"|"len_min"|"len_max"|"length_field"|"const"|"enum"|"prefix", ...,
                      "removes": r, "neg_left": l}],
     "neg_fp": i, "separated": bool, "min_prefix": n, "needs_full_message": bool,
     "cv": {"folds": 5, "grouping": "near2", "recall": [hit, n], "neg_fp": [fp, n], "memorise_recall": [hit, n]} | null,
     "label_class": "construction"|"decision",
     "abstain": null | "too_few" | "no_structure",
     "provenance": "acquired", "source": "struct0: labelled dev flows of the target label"}

Encoding: byte values are ints 0 to 255 everywhere; hex strings appear only in `prefix_hex`, `first_token`, `const_runs.hex` and the
`prefix` predicate. `const_runs` are the maximal runs of adjacent `const` positions. In the conjunction, `removes` is the number of
negatives the predicate removed when it was added (in greedy order) and `neg_left` the number still matching after it, so a
shorter matcher's cost can be read off. `min_prefix` is the smallest byte count every predicate needs (const or enum: offset+1;
length field: offset+width, BER: its longest form in the positives; prefix: its length; len_min: its value);
`needs_full_message` is true when a length field or len_max compares against the whole message length. SYNTH consumes this file
and never re-derives structure; when STRUCT-0 abstains, SYNTH abstains. The schema is frozen at rev 1.1 (M1 lane, 14 Dec).

Adapter form (stage 2 only): one knowledge record `{kind: "structure", payload: <the object>, provenance: "acquired", source}`.
It carries no flat `values` key, so it never enters the shared value list of the existing operators (same rule as `byte_values`).

## 5. Stages and flag

- **Stage 1 (this PR series): standalone tool** `research/evo/edv0/structure/struct0.py --traffic <dev file> --target T --out
  <file>` plus `--self-test` and unit tests on synthetic protocols (no real traffic in git). Record-only, light review (CF or KH).
- **Stage 2: adapter hook** `ProtocolAdapter(..., infer_structure=False)`; when True, `acquire(gap)` appends the `structure`
  record for the gap's reference label. Flag OFF must be byte-identical: rerun b6 (dev set 1, e5c0f90, cap 200, R-label, stub,
  PYTHONHASHSEED=0, ledger_norm) and match b6d's norm sha before the PR leaves draft. This touches `acquire`, so it needs the CF's
  OK on the exact head (CF rule of 1 Dec).
- Counted use of either stage needs a new freeze, a prereg and the full review. Not requested here.

## 6. Public-record rules

No raw traffic hex, no family names and no per-family numbers in git. Dev results go to
`/mnt/project-files/edv0/structure/` (per-label) and to PRs as pooled counts only (labels replaced by `L01..Lnn` in a fixed
sorted order kept only in the project folder).

## 7. Disclosure (D6)

Before writing this note I ran one scratch probe on dev set 1 (`edv0/dev_traffic/traffic_dev.jsonl`): offset-0 constancy alone,
on a 50/50 split of 17 labels with >= 6 flows. Pooled: recall 106/126 on the held-out halves, but 519 negative matches in total,
mostly truncated or mutated variants of the same label and generic short headers. Steps 3 (length fields) and 5
(negative-driven selection) were chosen AFTER seeing that probe, so dev set 1 is partly a construction set for STRUCT-0. The
numeric constants were not tuned on a result.

**Non-burned families were targets (red team R1, 14 Dec).** Dev set 1 holds 3 burned families; the other 19 labels with >= 4 flows
come from make_traffic's control sample of every other family, which may include the unburned pool the counted family is drawn
from. Both the scratch probe (17 labels) and the first rev 1 `--all-labels` run (22 labels) inferred structure for those labels,
and the probe shaped steps 3 and 5. The per-label outputs of that run were deleted from the project folder the same hour (before
any other lane read them, as far as this lane knows); only pooled counts were reported. The KH is asked for a counts-only check of
whether any of the 19 is in the feasible pool, and to exclude any that is from the draw. From rev 1.1 the tool infers only declared
burned targets.

## 8. Known limits (not bugs)

Offset-0 anchoring only (no fields after a variable-length field); first client message only; no server bytes; no
checksum or TLV-walk inference; text protocols get a prefix and a first token only. A label with fewer than 4 dev flows abstains.

## 9. Questions for the CF

1. Is reading the labelled dev split of the target (positives) plus the other labels (negatives) acceptable as the supplied input,
   given that decision 4 is still open? (Proposed: yes for dev, recorded as supplied.)
2. Should the baseline arms get the same `structure` record? It is code-independent, so giving it to every arm keeps the
   knowledge hash equal; NEWPROTO-ARMS' signature-extraction arm is the natural comparison either way.
3. Is the stage 1 tool a "tool" under the two-tier review (one light review), with stage 2 under the full review?

## 10. Rev 2 addendum: sub-cluster records (DESIGN, for CF review before code; 14 Dec)

Reason: on the rev 1 run a single conjunction separated few labels, mostly because one label's positives mix several message types
(different type bytes, different layouts), so no shared const or length field holds. The M1 lane's SYNTH-0 takes a disjunction (one
clause per record). This is a post-hoc change motivated by the rev 1 result (D6), declared before any rev 2 result.

Rule (fixed here):
1. Always emit the un-split record (`cluster: null`).
2. If its `neg_fp > 0`, choose ONE split key, in this order: (a) the lowest-offset `enum` position of the target's positives;
   (b) else the first byte (offset 0) when it has 2 to 4 distinct values; (c) else the transport, when the positives use both.
   No key: no sub-clusters. The key is chosen from the positives only, never from negative counts.
3. Partition the positives by the key's value. Values with fewer than 4 positives are pooled into one `other` part (dropped if it
   still has fewer than 4). At most 4 parts, kept in order of value (the `other` part last); if more, the 3 largest by count (ties
   by value) plus `other`.
4. Infer a full structure/1 record per part with steps 1 to 5, against the WHOLE negative set. A part whose own record still has
   `neg_fp > 0` is split once more by the same rule (depth 2, again at most 4 parts). No depth 3.
5. Each sub-cluster record adds `"cluster": {"by": "offset"|"transport", "offset": k|null, "value": v|"other", "depth": 1|2,
   "parent": <messages_sha256 of the parent part>}`. CV runs per record as before (NEAR-grouped), and the disjunction's own CV is
   reported on the un-split record as `cv_disjunction` (a held-out positive counts as a hit if any part's conjunction, inferred on the
   training folds, matches it; same for held-out negatives).
6. Output file: with `--clusters`, `--target` writes a JSON list of records for the target (un-split first, then depth-1 parts in
   order, each followed by its depth-2 parts); without it, the single rev 1.1 object as before. The un-split record also carries
   `disjunction: {clauses, pos_covered, neg_fp}` (in-sample) beside `cv_disjunction`. SYNTH reads the list.

What it cannot fix: mutated `!malformed` negatives that agree with a part on every offset-0 predicate. Those stay as `neg_fp`.

CF ruling on section 10 (14 Dec, accepted for code as a separate PR after #478), folded in before any real run:
- (a) A part needs at least 4 unique payloads from at least 2 NEAR groups; a part that fails is pooled into `other`, and `other` is
  dropped when it fails too.
- (b) The numbers above (4 parts, depth 2, parts >= 4, the key order) are fixed here before the first real run; a later change is a
  revision with its reason.
- (c) D6: section 10 is post hoc on a rev 1 result, so every set-1 number it produces is SELECTED-ON.
- (d) Every part is inferred against the whole negative set; each part record carries its own NEAR CV with held-out `neg_fp`
  as counts with n.
- (e) Tier 1 for the tool; tier 2 when it enters the adapter.

## 11. Burned-target pin and run manifests (PI, 14 Dec)

`BURNED_TARGETS_SHA256` in struct0.py pins the declared list (`/mnt/project-files/edv0/structure/burned_targets.json`, the 3 public
dev set 1 labels, sha256 4fd922e5...). A `--targets` file with any other digest is refused (exit 2); `--targets-sha` exists for
tests only. Every run writes a manifest (`<out>.manifest.json`, or `MANIFEST.json` in `--out-dir`): datasets with sha256 and row
count, targets, every other label read as a negative, the pinned digest, outputs. The KH builds exposure lists from them. Under
Day 4 rev 3, negatives come from dev set 1 traffic only, and the loader enforces it: `ALLOWED_TRAFFIC` holds exactly
`/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl` (compared by real path), every other traffic file is refused with exit 2,
and a test checks it (PI, 14 Dec 17:04Z). The manifest's `files_read` lists the traffic file, the targets file and, with
`--transforms`, the menu.

## 12. Rev 3 proposal (STRUCT-1): exact bounded disjunction from negative constraints (DESIGN, for CF review; 14 Dec)

Source: Astra's Q1 answer on issue #392 (comment 7706794789), a PROPOSAL, not a result; adopted only if it beats rev 2 on the one
construction label it is developed on, and every number it gives on set 1 is SELECTED-ON. It replaces the positive-only split key
of section 10 with a split induced by the negatives, because a split chosen by clustering positives can miss the only feasible one
(Astra's 110/101/011 vs 000 example).

Atom menu (fixed here):
- transport equality;
- byte equality at offset k from the START (k < 64) and from the END (byte at len-1-k, k < 64), one atom per (anchor, k, value)
  observed on the positives; out of bounds is false;
- length relations: for anchor in {start, end}, offset k < 64, width {1, 2, 4}, order {big, little} (width 1: one order), the atom
  `decode(field) == len - c`, kept only when at least 2 distinct positive lengths support the same (anchor, k, width, order, c);
  end offsets count the bytes after the field; unsigned decode; out of bounds is false;
- `len >= a` and `len <= b` for each observed positive length a, b;
- an atom is kept only if it is true on at least 3 positives. Text-token atoms (Astra Q4) are a later revision.

Solver (fixed bounds): at most B = 2 clauses, each at most K = 6 atoms, exact fit (every positive matches some clause, no negative
matches any clause). Atoms are evaluated once as two bitsets (positives, negatives).
1. b = 1: C = atoms true on every positive. If some negative satisfies all of C, record it as the obstruction and go to b = 2.
   Else choose a minimum set of at most K atoms from C that rejects every negative (exact search over C ordered by the fixed tie
   key: rejected-negative count descending, then kind, anchor, offset, value), with a deterministic node cap of 200,000.
2. b = 2: for each atom a (fixed order), P1 = positives where a is true, P2 = the rest plus the overlap allowed by step 3; each part
   must hold at least 3 private units (unit = NEAR group, with one representative per unit) and be fit by step 1 against ALL
   negatives. The first feasible pair in the fixed order with the lowest total atom count wins.
3. Result: `fit` with the clauses, or `NO_FIT_IN_MENU` with the obstruction negatives (as counts and their labels' kinds), or
   `UNKNOWN` when the node cap is hit (never reported as infeasible). Every result is replayed independently on all rows; a replay
   disagreement gives ABSTAIN.

Output: a new key `exact` on the un-split structure/1 record: `{status, clauses: [[atom...]], atoms_considered, nodes,
obstructions: {count, by_label_kind}}`; structure/1 stays frozen otherwise (additive key, agreed with M1 before code). SYNTH may read
`exact.clauses` as the disjunction when status is `fit`.

Implementation notes (written with the code, before any real run): length relations keep c in [-4, 64] as in section 3; b = 1
takes the greedy cover as an upper bound and searches smaller sizes exactly within the node cap, and the output says
`minimal_proved` (false when the cap stopped the search or for b = 2, whose parts use a 4,000-node cap each); a b = 1 failure
from the width bound (no obstruction negative) also goes to b = 2; when b = 2 finds nothing and any cap was hit the status is
UNKNOWN, otherwise NO_FIT_IN_MENU. CLI flag `--exact`.

Expected limit, stated before any run: mutated `!malformed` negatives that agree with a positive on every atom make any
deterministic classifier infeasible; those rows give NO_FIT_IN_MENU, and the report keeps them in the denominator.

CF ruling on section 12 (14 Dec, accepted for code as a tool PR after #478), folded in before any real run:
- (1) The atom menu and every cap above (2 clauses, 6 atoms, 200,000 nodes, >= 3 supporting positives, >= 2 supporting lengths,
  >= 3 private NEAR-group units per part, c in [-4, 64]) are fixed here; a change is a revision with its reason.
- (2) **Rev 3 vs rev 2 rule, declared before any rev 3 run.** Data: the 3 set-1 labels (all construction data under Day 4 rev 3),
  dev set 1 traffic only, one run each, pooled counts. Rev 3 = `exact.cv`; rev 2 = `cv_disjunction` of `--clusters`; both
  NEAR-grouped 5-fold. Rev 3 beats rev 2 when its pooled held-out neg_fp count is LOWER and its pooled held-out recall count is NOT
  LOWER. Otherwise rev 2 stays the default. A rev 3 fold with no fit counts as zero hits. Which one is the Day 4 entrant is written
  in the freeze record, never chosen from a decision-set result. Every set-1 number here is SELECTED-ON.
- (3) UNKNOWN (node cap) is never reported as infeasible: it abstains and counts as no result.
- (4) Exact fit on training is a property of the fit, not evidence. `exact.cv` reports held-out recall, held-out neg_fp and
  held-out neg_fp per clause position, with `no_result_folds`; `exact.permuted_control` runs the same pipeline with labels shuffled
  per NEAR group under 3 fixed seeds, so an exact fit on noise is visible.
- (5) Output stays additive (`exact` on the un-split record); a test checks that the adapter's value-list builders ignore it.

## 13. Transform-validator atoms (TRANSFORM_ATOMS_DESIGN.md, CF-accepted 14 Dec)

Opt-in `--transforms` (off by default; outputs without it are unchanged). The frozen menu is `transform_menu.json` (sha256
dcb2a227..., checked by the CLI). Kept atoms join the section 3 step 5 greedy as kind `transform_valid` (tie order after `prefix`),
so rev 2's sub-clusters use them too; rev 3 (`--exact`) does not use them in this revision. Per (transform, start, validator) the
first parameter in menu order under which every positive passes is kept; a part needs >= 3 NEAR groups. With `--clusters` the CLI
adds `transform_permuted_control` (3 per-NEAR-group shuffles). Every record that ran with them carries `transform_note`:
"transform atoms: designer-knowledge menu, not discovered", and `transform_menu_sha256`.

## 14. Stage 2: the adapter hook (tier 2: KH + CF on the exact head; PI approved 14 Dec 17:07Z)

`ProtocolAdapter(..., infer_structure=False, structure_transforms=False)`; `dev_run.py --infer-structure [--structure-transforms]`.
- **Off (default):** nothing new runs. `acquire` is the class method unchanged; its source and the other sources hashed into
  `acquire_rules_sha256` are byte-identical to main (c6efc4a3..., the b6d value; a test pins it). `run_meta` gains no key.
- **On:** `acquire` is wrapped per instance: the class `acquire` runs first, then STRUCT-0 rev 2 (`--clusters`) for the gap's
  SUPPLIED label (`evidence().family_hint`), and its records (`kind: "structure"`, ACQUIRED, no flat `values` key) are appended;
  the per-gap knowledge hash covers them. The inference reads ONLY the allowlisted dev set 1 file (never the adapter's own traffic
  list) and only for a label on the pinned burned list; otherwise one `structure_abstain` record with the reason (R-none or no
  label, digest mismatch, not burned, loader refusal). `run_meta.infer_structure` names the revision, transforms, the menu and
  burned-list digests, the allowlist, the struct0.py sha256, and a per-gap log.
- The existing operators never read `structure` records (value-list builders ignore them; test). They are knowledge for SYNTH
  and for the arms; the CF ruled that every arm receives the same record, so the arms' runner must pass the same flag.
- **Off-flag identity (required before leaving draft):** b6 (dev set 1, e5c0f90, cap 200, R-label, stub, PYTHONHASHSEED=0,
  ledger_norm) must give b6d's norm sha (12963502...). That run reads the dev holdout through the stub gate, which this lane may
  not open, so it is run by a lane cleared for it (Engineer or Loop) and re-derived by the CF.
- **KH conditions on #493 (14 Dec 17:50Z), how each is met:**
  1. *Counted refusal:* `check_setup.py --counted` refuses a run whose `adapter_kwargs` or `run_meta` carries `infer_structure`;
     the adapter itself refuses `infer_structure=True` under the isolated gate's learner uid (62200, pinned to
     `gate/supervisor.py` by a test). *Same record to every arm:* the existing generic compare in `check_setup.py` already
     compares `adapter_kwargs` and every `adapter_meta` key, so `run_meta.infer_structure` present in one run only, or different,
     is a difference; a test now proves it.
  2. *ledger_norm:* `run_meta.infer_structure` (including `by_gap[*].messages_sha256`) is KEPT on purpose, so a flag-on ledger can
     never normalise to b6d; a test shows that with that one key removed the flag-on `run_start` equals the flag-off one.
  3. *In-sample limit:* the records are inferred from ALL dev set 1 rows of the label, so for these records the dev check is
     in-sample. That is fine for the loop, but NO held-out claim may use stage 2 records on dev set 1 rows. A dev-A/dev-B
     comparison (SYNTH, KH condition R-S1 on #492) needs structure records built from dev-A rows only (`--dev-half`, next revision).
- **NOT the counted path (CF, 14 Dec 17:51Z):** this hook serves only burned targets from dev set 1 traffic. A Day 4 / UP-1 target
  F is neither, so in a counted run this hook would ABSTAIN ("target not on the burned list"), and `check_setup --counted` refuses
  it anyway. A counted entrant needs a SEPARATE tier-2 change that feeds STRUCT-0 only F's dev split under custody, with the same
  struct0.py sha256 as the "STRUCT-0 conjunction alone" arm. Nobody should read this PR as that change.

## 15. Recorded limit: field-value residue (PI ruling 14 Dec 17:09Z; counts only, SELECTED-ON)

On one set-1 label, rev 2 with transform atoms leaves 7 held-out false matches (5 `!malformed`, 2 `!unknown`; in-sample 5, all
`!malformed`). None is identical to, within 2 edits of, a prefix of, or an extension of any positive. All in-sample ones satisfy the
header length relation, no relation "sum of 2 to 4 one-byte fields + c == len" on the positives rejects any of them, and they differ
from the nearest same-length positive in 6 to 8 bytes, split between header and body. Reading: the reference rejects them on
field-value semantics, not on layout. This is accepted as the limit of the current menu. No positives-drawn value-set atom is added
on set 1. Any such atom needs its rule written first and is evaluated on a different dev family.

## 16. `--dev-half A|B` (KH R-S1 on #492; tier 1)

`struct0.py --dev-half A` keeps only the rows on side A of SYNTH's pinned dev split (`run/synth_select.py` `side()`,
`DEV_SPLIT_SEED`; payload-grouped, hex only), targets and negatives alike, before any inference. The manifest then carries
`"dev_half": "A"` and `"dev_split_seed": <DEV_SPLIT_SEED>` (exact keys `synth_devb.py` checks), and `datasets[0].rows` is the
count kept, and `datasets[0].rows_read_messages_sha256` (written always) is `messages_sha()` of the rows actually read, so a
reader recomputes it from the traffic file and `dev_split()` (KH). Without the flag neither `dev_half` key is written. A dev-B held-out number is honest only when every
structure manifest behind it has both keys with half A.

## 17. Transform menu rev 2 (tier 1, CF; PI ruling (A) 14 Dec 18:12Z)

Menu sha `a2fe8e2a...` (from `dcb2a227...`). Aligns the validators with the shared profile/1 compiler (SYNTH-B schema draft 4):
the compiler and struct0 must use ONE definition of each.
- `json`: strict RFC 8259 on valid UTF-8, no NaN/Infinity/-Infinity, nesting <= 64 (checked before parsing, so no recursion
  error). Rev 1 said "strict JSON" but used Python's lenient parser, which accepts NaN/Infinity.
- `base64`: `[A-Za-z0-9+/]*` then at most 2 `=`, no whitespace; padding optional: a padded input has length % 4 == 0, an
  unpadded one length % 4 != 1 (as the shared compiler decides it; rev 1 also stripped whitespace and took any number of `=`).
- `zlib` and `deflate` (raw) are separate transforms; the whole input must be ONE stream ending exactly at its last byte
  (trailing bytes are no decode), output <= 65,536 bytes.
- No `const_run` atom after `xor1` or `autokey`: XOR by a constant or autokey maps a constant run to a constant run, so such an
  atom says no more than the identity one (red-team note). `settings_searched` counts only the settings actually tried.
- **Recorded loss (dev set 1, 3 burned labels, NEAR CV, SELECTED-ON):** rev 2 + transforms goes from recall 79/82, held-out
  neg_fp 11/2315 (menu rev 1) to 76/82, 20/2315. Cause: 1 of 27 positives of one label decodes to JSON carrying NaN and
  Infinity values; strict RFC rejects it, and since every positive must pass, that label's transform atom is lost (26/27, 2 FP
  -> 23/27, 11 FP). Allowing those tokens was rejected (PI): it would be a menu change chosen after seeing a positive that needs
  it. Outputs: project folder `edv0/structure/menu2_wip/` (with manifests).

