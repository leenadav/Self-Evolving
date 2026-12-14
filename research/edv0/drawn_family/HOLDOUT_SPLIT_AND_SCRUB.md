# Drawn family: what the gate needs, split findings, and the scrub check (SCRUB-1)

Week goal (14 Dec): the engine adds an unfamiliar protocol family F. This note does three things:

- it records why a holdout swap alone cannot credit F (section 0);
- it gives findings for the split rule and the prereg minimums (section 1);
- it documents SCRUB-1 (section 2).

The author never sees the drawn family or its rows. There are no family names here. Dev trials use dev-set-1 families A, B and C.

## 0. Credit for a new family needs a gate change

Swapping the holdout file is not enough. The current gate (`research/evo/gate/backend/edv0_backend.py` at main 8eb413c) cannot
credit a synthesized profile, for two reasons.

**Gain is counted only on replayed frozen cases.** It counts holdout rows whose case id is in the replay of base `cases.json`
(the OPAQUE map). A row whose id is not in base `cases.json` gains 0.

**Every replayed case is under exact retention.** A changed answer must pass `migration/parity/compare.py`, and that comparator
normalizes nothing: reason sentences, evidence tuples and metrics all count. An offline test ran on 3 frozen cases of family B at
protocol-detector e5c0f90:

- the exact frozen answers gave 0 mismatches;
- the right label with the profile's own reason and evidence gave 3 of 3 mismatches.

This puts F's frozen cases in a bind:

- If they stay in base, a profile that labels them correctly is rejected by retention, unless it reproduces the reference's
  exact text.
- If they are removed from base, holdout rows that name them gain 0.

**The label also has to match.** `label_of(cand) == row label` forces the engine to emit F's real name, unless an opaque token is
used.

A gate change is therefore being built, to the KH's three conditions:

1. A hash-frozen, KH-private exclusion list. The gate checks that the list is exactly one label's complete set, of at least the
   prereg minimum size. Any other shape is an ERROR.
2. Holdout rows that carry their own inputs and opaque labels, including decoys and negatives. They get label-level retention and
   an empty-F-holdout reject. The thresholds are fixed in the prereg.
3. With the flags absent, the gate is byte-identical to v1.

Until that change has passed the KH falsifier review, a Lee card and CF clearance, no counted run can show an admission for F.

## 1. Split findings, for the prereg minimums

There is one split tool, the KH's `day4/tools_kh/group_split.py`. It follows the signed Day 4 rule: NEAR means equal or
Levenshtein distance at most 2, merged with the case-id stem. A second split tool (SPLIT-1) was tried here and then dropped. Two
findings from it may help the prereg and the KH tool.

**Counts in groups.** Grouping used the case-id stem, shared input bytes, and Levenshtein distance at most 2 (single linkage).
The data was the frozen cases only, across 3 dev seeds.

| family | frozen cases | groups | largest group | unique byte strings on the holdout side at fraction 0.5 |
|---|---|---|---|---|
| A | 123 | 19 | 68 | 48 |
| B | 73 | 6 | 40 | 20 |
| C | 24 | 4 | 11 | 5 to 11 |

Frozen cases alone give very few independent units. Minimums should be stated and checked in grouped units, and 2 of the 3
families would miss a 30-unique minimum without added traffic.

**Group-size steering.** One fill rule takes groups into the holdout in seeded order until the target is reached. With few, large
groups, that rule overshoots badly: B put 51 of 73 cases in the holdout in the first version, and A put 111 of 123 under single
linkage. A rule that keeps an oversized group on the dev side bounds the overshoot. The split is then decided by the seed and the
group sizes only. The KH may adopt that rule if it wants.

## 2. SCRUB-1: no trace of F's expected outputs in what the learner can read

Tool: `research/edv0/tools/family_scrub_check.py`. It is tier 2: the KH and the CF review the exact head.

**Where to run it.** The KH runs it in custody, together with the KH hash scan, on every path the learner can read. That means the
whole learner clone, not only `go/`. Two reasons:

- the freeze lane notes that SYSTEM's driver runs with go_only=False and reads `migration/`;
- RT-0 F2 notes the clones and the dev-traffic folder.

**What it searches.** It scans files, including gzip contents, for five kinds of trace:

- F's name spellings (code names are passed with `--term`);
- F's case ids;
- F-specific byte runs of its frozen inputs, as raw bytes, hex text or Go byte literals;
- F-specific strings from its frozen answers;
- a `.git` directory or an escaping symlink.

"F-specific" means the trace appears in no other family's frozen cases.

**The CF's conditions, as built:**

- **Positive control is mandatory.** `--control-tree` is the tree before removal. Without it, or if it shows no name trace, or no
  answer-text or payload trace, the run is INVALID (exit 2). The control's counts are part of the record.
- **Hits are listed in custody only.** Stdout is counts and hashes. `--out`, which is required, holds kind, path, offset and file
  sha256, with no term text.
- **Hashed allowlist for shared D0 code.** `--allowlist` takes `{path: sha256}`, fixed before the draw, and its sha256 is in the
  record. A hit in a listed file whose bytes still match the listed hash counts as allowlisted. A changed file is scanned like any
  other. A structure hit is never allowlisted.

**Dev evidence on the unremoved e5c0f90 tree (positive-control side):**

| family | scope | hits | files |
|---|---|---|---|
| A | whole clone | 37 | 26 |
| A | `go/` only, with its code name passed as `--term` | 10 | 7 |
| B | `go/` only | 8 | 7 |

- Family A's whole-clone hits are spread over the frozen cases, the golden gz files, requirements.json.gz, parity/cases.py, the
  documentation, the content pack and catalog, and `.git`. This agrees with the KH's VS-1 exposure census.
- Runtime is about 60 s for the whole clone (1,325 files) and 2 s for `go/`.

**Limits and run notes (KH review, 14 Dec):**

- Only gzip is decoded. Zip, tar and base64 contents are not scanned. Any such file in a learner-readable path needs the KH hash
  scan, or it has to be unpacked before the run.
- The scan is pure Python. Time it once on the real counted tree before the freeze; on e5c0f90 it took about 60 s for the whole
  clone.
- The allowlist is hashed before the draw. It lists only files that are byte-equal to the evaluator's shared-D0 copy. A hit is
  excused only by an entry for that exact path whose sha256 equals the file's bytes. A hit that only matches a path (the file
  name or directory, not the contents) is held to the same rule. The first review head (64c3302) excused such hits by mistake.
  This is fixed, with a self-test case: an unrelated allowlist entry plus a path-only name hit still fails.

**Open questions for the KH and CF:**

- Which documentation hits are allowed as labelled supplied knowledge. The supplied PROTOCOLS.md describes every family.
- Which shared files go on the allowlist.
