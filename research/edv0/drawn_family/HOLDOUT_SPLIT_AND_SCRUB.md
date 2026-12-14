# Drawn family: holdout split, holdout swap and the scrub check (draft for the KH, via the PI)

Week goal (14 Dec): the engine adds an unfamiliar protocol family F. This note covers three pieces the key holder (KH) runs in
custody: the dev/holdout split of F (SPLIT-1), the holdout swap into the gate (no gate code change), and the scrub check that the
learner cannot read F's expected outputs (SCRUB-1). The author never sees the drawn family or its rows. This note has no family
names. Dev trials below use dev-set-1 families, called A, B and C.

## 0. Blocking finding: the swap cannot credit a synthesized profile as the gate stands

Checked on `research/evo/gate/backend/edv0_backend.py` at main 8eb413c:

- Gain is counted only for holdout rows whose case id is in `cand`. `cand` holds only the replay of base `cases.json` (the OPAQUE
  map built from `cases_doc`; gain is computed at the `gain = ...` line). A row whose id is not in base `cases.json` gains 0.
- Every case in base `cases.json` is under retention. A changed answer must pass `migration/parity/compare.py` exactly, and that
  comparator normalizes nothing: reason sentences, evidence tuples and metrics all count. Offline test on 3 frozen cases of
  family B at protocol-detector e5c0f90: the exact frozen answers give 0 mismatches. The right label with the profile's own
  reason and evidence gives 3 of 3 mismatches.

So if F's frozen cases stay in base, an admission needs the reference's exact reason and evidence text, which an unfamiliar-protocol
engine cannot honestly produce. If they leave base, the holdout rows naming them gain 0. A label-binding question comes on top
of this: `label_of(cand) == row label` needs the engine to emit F's real name string. UP-1 proposes an opaque token instead.

The smallest gate change I see (only if the KH agrees; nothing is drafted yet):

- A KH-private exclusion list drops F's frozen ids from replay and retention. The gate checks that the list is exactly one
  label's whole set.
- Holdout rows carry their own inputs and are replayed under opaque ids.
- Those rows get a label-level retention rule: a changed label that is not the truth is a REJECT.
- With both inputs absent, the gate stays byte-identical to v1.

Sections 1 to 3 are needed under any outcome.

## 1. SPLIT-1: a leak-resistant dev/holdout split (`research/edv0/tools/family_split.py`)

The red-team's RT-0 F1 found that splitting by case id puts payload variants (/whole, /whole-fin, /bytes, chunk splits) in both
splits. On public dev traffic, 75% of holdout positives were byte-identical to a dev row. SPLIT-1 therefore splits by group:

- Rows are joined into one group when any of these holds:
  - they share a case-id stem;
  - they share an input byte string (the whole input, or any chunk or frame of 8 bytes or more);
  - they are near duplicates (Levenshtein distance at most 2, the Day 4 rule's NEAR; grouping is single-linkage).
- A group goes to one side whole.
- Groups are ordered by sha256(seed, the group's smallest key) and walked in that order. A group goes to the holdout while it
  still fits under the target fraction, and otherwise to dev. Only the seed and the group sizes decide; no content or label does.

Before the draw, these go in the ledger:

- the procedure version `family-split/v1`;
- the tool's sha256;
- the parameters: fraction 0.5, near 2, minimum 30 unique holdout positives (the UP-1 draft);
- `sha256(seed)`, from `family_split.py --commit SEED`.

The seed is revealed after the counted run, so anyone can recompute the split. Stdout is the public record and holds counts and
hashes only. The rows stay in custody.

A run exits 1 ("do not draw this family") when any of these holds:

- fewer unique holdout byte strings than the minimum;
- an empty dev side;
- any holdout byte string that is also in dev.

**Dev trial on the frozen cases alone (seeds "devseed", "s2" and "s3", none of them a counted seed):**

| family | rows | groups | largest group | dev / holdout rows | unique holdout byte strings | verdict at minimum 30 |
|---|---|---|---|---|---|---|
| A | 123 | 19 | 68 | 68 / 55 | 48 | ok |
| B | 73 | 6 | 40 | 40 / 33 | 20 | below |
| C | 24 | 4 | 11 | 19 / 5 or 13 / 11 | 5 to 11 | below |

Once variants and near duplicates are grouped, frozen cases alone give very few independent units (4 to 19 groups). Two of the
three dev families miss the 30-unique minimum. The pool census should count grouped units, not cases. Extra KH-held traffic rows
(`--rows`) may close the gap. If not, the minimum has to change in a pre-draw amendment, never fitted to a family.

## 2. Holdout swap with gate code identical

1. The KH writes F's holdout rows in the gate's holdout format and calls `supervisor.provision_edv0(..., holdout_file=PATH)`. The
   file is copied to `private/`, and `criteria/backend.json` names it.
2. Gate code, `backend/checks.json`, `lengthprobe_test.go`, `vacuous_guard.py`, `diff_scope.py` and `cand_job.py` stay
   byte-identical. The CF recomputes the `checks.json` raw and canonical hashes
   (`/mnt/project-files/edv0/gate_checks/recompute_checks_hash.py`, expecting `1bbe3067…` raw and `5f27792e…` canonical) and the
   backend file hashes against main.
3. The KH ledgers the sha256 of the holdout file and of `criteria/backend.json` before run_start. `min_holdout_gain` is
   unchanged.
4. Regression evidence: the gate run with the old holdout file gives the same verdicts as before on the existing dev sets.

Section 0 still blocks this step from crediting anything.

## 3. SCRUB-1: no trace of F's expected outputs in what the learner can read (`research/edv0/tools/family_scrub_check.py`)

The KH runs it on every path the learner can read. That means the whole learner clone, not only `go/`: the freeze lane notes that
SYSTEM's driver runs with go_only=False and reads `migration/`, and RT-0 F2 notes the clones and the dev traffic folder.

The check searches files, including gzip contents, for five kinds of trace:

- F's name spellings;
- F's case ids;
- F-specific byte runs of its frozen inputs (raw, hex text, or Go byte literals);
- F-specific strings from its frozen answers;
- a `.git` directory or an escaping symlink.

"F-specific" means not present in any other family's frozen cases. Stdout holds counts only, and the hit list (paths and offsets,
no terms) stays in custody.

A positive control is required. `--control-tree` is the tree before removal, and it must show traces, otherwise the run is
INVALID.

**Dev trial on the unremoved protocol-detector e5c0f90 (the positive-control side):**

- Family A, whole clone: 37 hits in 26 files.
  - name: 25 files
  - answer_text: 8 files, including the frozen cases, the golden gz files, requirements.json.gz and parity/cases.py
  - payload: 2 files
  - case id: 1 file
  - .git: 1
  - This agrees with the KH's own VS-1 exposure census.
- Family A, `go/` only: 10 hits. The validator file is named after the vendor, not the label, so the KH must pass code-name
  spellings with `--term`. Without them, the file is caught only by an answer string.
- Family B, `go/` only: 8 hits.
- Runtime: about 60 s for the whole clone (1,325 files) and 2 s for `go/`.

Open questions for the KH and CF:

- Which documentation hits are allowed as labelled supplied knowledge. The freeze lane notes that the supplied PROTOCOLS.md
  describes every family.
- Whether a hit in shared D0 code voids the run (UP-1 proposes VOID only outside shared code).
