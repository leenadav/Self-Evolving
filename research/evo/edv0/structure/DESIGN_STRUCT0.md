# STRUCT-0: structure acquisition from labelled dev flows (design note, rev 1, 14 Dec 2026)

Owner: Synthesis lane. Reviewer: CF (design before code). Consumer: M1 lane (SYNTH-0/1). First user: Loop lane's VS-1.
Status: DESIGN. Dev-only, opt-in, record-only, default OFF. Nothing here is counted or touches the gate.

## 1. What it does

Given labelled sample flows of one target label T (the positives) and the other labelled flows of the same dev split (the
negatives), STRUCT-0 outputs a small, typed description of T's initial client message: which byte positions are stable, which
values each takes, which bytes encode the message length, and the length range. It also outputs the smallest conjunction of those
predicates that separates the positives from the negatives, with its dev error counts. SYNTH turns that into Go matchers; STRUCT-0
writes no code and reads no detector code.

This is the "structure acquisition" stage of the week-goal chain (roadmap, B1 input side). It is generic: it knows no family, port
or spec, and has no per-family branch.

## 2. Inputs and what it may read

- Rows `{input_id, transport, hex, records?, label}` of ONE dev traffic file given on the command line. It reads exactly those keys.
  It never reads `source`, `family_case`, `split` or `provenance` (`source` names the case id and family). The loader drops them
  on read, and a test asserts the output does not change when they are scrambled.
- Refused paths (same list as run/floor_acquire.py: `holdout`, `_h.jsonl`, the sealed folders, `/srv/edv0`, `research/evo/gate`),
  plus `e2e1_hidden`. A refused path exits 2 before reading.
- The positives are the rows whose label equals T; T is given by the caller (in VS-1: the gap's reference label). Negatives are all
  other rows, including `!malformed` / `!incomplete` / `!unknown` (truncated or mutated T messages are the hard negatives).
- Message = the first client payload (`hex`, or the first `C` record). Server bytes are not used in v1.

Knowledge class: the labels are SUPPLIED; every structure record is ACQUIRED (`provenance: "acquired"`,
`source: "struct0: labelled dev flows of the target label"`). Each record lists the sha256 of the sorted input ids it used, so a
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
6. **Generalisation diagnostic (dev only).** 5-fold split of the positives with a fixed seed (sha256 of the sorted input ids):
   infer steps 1 to 5 on 4 folds plus all negatives, report recall on the held-out fold, summed over folds. This is a diagnostic
   for the Day 4 discussion, not a gate input and not a selection rule.

The ranking in step 5 uses dev labels. That is intended (it is "learn a profile from labelled flows"), and it is why any result on
a dev family is a dev result only.

## 4. Output interface (`structure/1`, agreed with the M1 lane before SYNTH-1)

One JSON object per target label:

    {"schema": "structure/1", "target": T, "n_pos": N, "n_neg": M, "inputs_sha256": "...",
     "transport": ["tcp"], "length": {"min": a, "max": b, "values": [...] | null},
     "positions": [{"offset": k, "kind": "const"|"enum", "values": [v...], "counts": [n...]}],
     "length_fields": [{"offset": k, "width": w, "order": "big"|"little"|"ber", "adjust": c}],
     "ascii": null | {"prefix_hex": "...", "first_token": [..]},
     "conjunction": [{"pred": "transport"|"len_min"|"len_max"|"length_field"|"const"|"enum"|"prefix", ...}],
     "neg_fp": i, "separated": bool, "cv": {"folds": 5, "recall": [hit, total]} | null,
     "abstain": null | "too_few" | "no_structure",
     "provenance": "acquired", "source": "struct0: labelled dev flows of the target label"}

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
on a 50/50 split of 17 labels with >= 6 flows. Pooled: recall 108/130 on the held-out halves, but 539 negative matches in total,
mostly truncated or mutated variants of the same label and generic short headers. That is why steps 3 (length fields) and 5
(negative-driven selection) exist. No parameter in section 3 was tuned on a result; the values were chosen from the shape of the
problem. Further tuning on dev set 1 would make dev set 1 a construction set, and the note would say so.

## 8. Known limits (not bugs)

Offset-0 anchoring only (no fields after a variable-length field); first client message only; no server bytes; no
checksum or TLV-walk inference; text protocols get a prefix and a first token only. A label with fewer than 4 dev flows abstains.

## 9. Questions for the CF

1. Is reading the labelled dev split of the target (positives) plus the other labels (negatives) acceptable as the supplied input,
   given that decision 4 is still open? (Proposed: yes for dev, recorded as supplied.)
2. Should the baseline arms get the same `structure` record? It is code-independent, so giving it to every arm keeps the
   knowledge hash equal; NEWPROTO-ARMS' signature-extraction arm is the natural comparison either way.
3. Is the stage 1 tool a "tool" under the two-tier review (one light review), with stage 2 under the full review?
