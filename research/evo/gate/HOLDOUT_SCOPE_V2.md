# Gate holdout scope v2 (B2): crediting a protocol family with no usable frozen cases

Status: DRAFT, tier 2. Review order: the KH as falsifier reviews the exact head, then Lee decides by card, then the CF clears it,
then it can merge. Nothing counted uses it before all four steps.

## Why the v1 gate cannot credit a new family

Two facts about `backend/edv0_backend.py` on main f1cafdd:

1. **Gain is counted only on replayed frozen cases.** Gain counts held-out rows whose case id is in the replay of base
   `cases.json`. A row with any other id gains 0.
2. **Every replayed case is under exact retention.** If a case's answer changes, the new answer must pass
   `migration/parity/compare.py` exactly. That comparator normalizes nothing: reason sentences, evidence tuples and metrics all
   count.

For a family F whose rules were removed entirely, this leaves no way through:

- If F's frozen cases stay in base, a correct new profile changes their answers without reproducing the reference's exact text,
  so the result is REJECT B:retention.
- If F's cases are removed from base, no held-out row is replayed, so gain is 0.

`tests/test_holdout_scope.py::V1Finding` shows the first case.

## What v2 changes (only with `"holdout_scope": "v2"` in criteria)

Each part below follows one of the KH's three conditions (14 Dec).

### 1. Exclusion list

- `provision_edv0(..., holdout_scope={...})` copies a KH-private JSON list of frozen case ids to `private/exclude.json`. Its
  sha256 goes into the private scope file, which is frozen before D0.
- **Private parameters (GATE-PRIV-1, H11).** `criteria/` is 0644 inside the learner's read-only `gate/` bind. So every v2
  parameter (holdout_file, exclude_file, exclude_sha256, exclude_min, f_label, opaque_salt, f_holdout_min, neg_min, dev_min)
  goes to `private/scope.json` (0600, gate uid). The held-out rows go to `private/holdout.jsonl` and the list to
  `private/exclude.json`: neutral names, so no path carries a family name. The public `criteria/backend.json` holds only
  `"holdout_scope": "v2"`, `scope_file` and `scope_sha256`. The KH records the sha of both parts in the freeze record; the
  learner can see only the public one. The backend refuses any private key in the criteria (`A:private-key-in-criteria`), a
  scope file that does not match its hash (`A:scope-changed`), a file without exactly the private keys (`A:scope-shape`) and a
  salt under 16 characters (`A:salt-too-short`).
- On every request, the backend refuses the run with `ERROR A:<code>` unless all of these hold:
  - the list's bytes still hash to `exclude_sha256` (otherwise `exclude-changed`);
  - every id exists in base `cases.json`;
  - all ids have one `family_of(label)`, and the list is that family's complete set (otherwise `exclude-not-one-family` or
    `exclude-incomplete`);
  - the list has at least `exclude_min` ids.
- The excluded cases leave the replay input and retention. Every other frozen case stays under the exact comparator.
- A v1-style held-out row that names an excluded id is `ERROR A:holdout-row-excluded`.

### 2. Own-input rows with opaque labels

- A held-out row may carry `input`, which has the shape of a frozen case's input: `kind` and that kind's fields only. It carries
  `label` (an opaque token) and `split` (`holdout`, or `dev` for retention only) instead of a case id.
- Own-input rows are replayed in the same build-replay job as the frozen cases.
- Opaque ids are given out in an order set by sha256(`opaque_salt` + id), so a row's position does not mark it as held out. The
  salt lives in `private/scope.json`, never in the criteria.
- The sandboxed job sees inputs only. It never sees a label, the F token, a real id or the salt; the tests check this.
- Labels are compared at the level of `label_of` (the `application_protocol` of an identified answer, or `!status`).
  - `f_label` is F's opaque token. The engine learns it only from its labelled dev split.
  - Any other label is a negative or a decoy. The prereg sets how many of these there are and from which neighbouring
    families.
- **Label-level retention** applies to every own-input row, in the holdout and dev splits alike. A row whose label changed from the
  parent's, and is not the truth, is `REJECT B:holdout-retention n`. The parent never emits F's token, so this rejects every
  false F label on a negative, which makes the gate's false-positive count on own rows zero.
- **Minimums (KH R1):** the private scope file freezes three minimums: `f_holdout_min` (at least 1), `neg_min` and `dev_min`. They count F
  holdout rows, negative or decoy holdout rows, and F dev rows. Each is checked when the rows load, before any replay. Below a
  minimum the gate returns `ERROR A:holdout-f-below-min`, `-neg-below-min` or `-dev-below-min`, so a single F row with gain 1
  can never pass. The prereg sets the values.
- **Empty F holdout:** `REJECT B:empty-f-holdout`. This is a backstop; the minimum check above already stops an empty F
  holdout before replay.
- **Family scope (KH question 1):** `compare.family_of(label)` is the label before its first `/`, so `x/5.0` and `x/3.1.1` are
  the one family `x`. At e5c0f90, 22 of 91 families have more than one label. A family's removed rules serve all of its
  versions, so the exclusion must cover every label of the family. A one-label exclusion would leave the sibling versions under
  exact retention, and they would fail it.
  CF(3): the Day 4 rule and UP-1 must define "F's complete set" with this same `family_of` (protocol-detector
  `migration/parity/compare.py`). The card states this. A different grouping in the prereg would make the gate's exclusion
  check disagree with the prereg's F.
- **Gain** counts holdout-split rows where the candidate matches the truth and the parent did not, which is the v1 definition.
  `min_holdout_gain` is unchanged.
- **F's token (CF 1):** two cases are an ERROR. `A:f-label-collides` is raised when the token equals a frozen case label or
  shares its family; it is checked at load. `A:f-label-in-parent` is raised when the parent D_k emits the token on any input;
  it is checked after the parent replay.
- **Metrics** sit under `capability_value.holdout_scope`. gate_server copies that field into the gate-private ledger; it never
  copies it into a view. They are never shown to the learner: rows, F holdout rows, F true positives, false negatives
  and false positives, negatives, regressions, and parent F rows that the parent identified as another protocol. The CF computes
  the prereg's precision and recall bars from these.
- **Parent cache:** in v2, the parent's cached replay is keyed by the input file as well, so a v1 cache entry never serves a v2
  request.

### 3. Flags absent

- No v2 code runs. Criteria and bin are the v1 ones, because `holdout_scope.py` is copied only for v2. Verdicts, reasons and
  metrics are byte-identical to v1.
- An unknown `holdout_scope` value is `ERROR A:holdout-scope-unknown`.
- The learner sees no new text: every new reject is class B ("rejected by B"), and every new ERROR is an `A:` code with no
  family content.
- `B:holdout-retention n` carries only the count. The regressed row keys stay in the gate-side ledger. A test checks this
  through `gate_server.Gate.learner_view` (KH R2).

## Evidence (this head)

- `tests/test_holdout_scope.py`: 16 tests pass, with no root and no Go.
  - Flags-off identity: main's backend (a pinned copy at sha256 727ef124…) and this backend print the same verdict line and
    write byte-identical metrics on 4 scenarios (accept, retention, no gain, go test).
  - v2: a token collision and a token in the parent are each an ERROR; the own-row keys never reach a learner-visible path;
    the minimums are checked before any replay; the reject reason carries only the count; the new family is credited; a false F label on a negative is rejected; a dev row moved to a wrong label is rejected; an
    empty F holdout is rejected; no gain is still rejected; three bad exclusion shapes are each an ERROR; retention on other
    families is still exact.
- `tests/test_gate_isolation.py`: 26 of 26 pass, as root.
- `tests/e2e_edv0_backend.py`: the 13-row real backend run with flags off; the result is in the PR.

## Residual risks, by design (for the Lee card)

1. Label-level retention on F's rows is weaker than exact retention. The reason and evidence text of the new profile are not
   checked, only its label. Every other family keeps exact retention.
2. The F token is not secret from the learner (it learns it from its labelled dev split); which family the token stands for is.
   The salt exists only in KH custody and gate/private. Until GATE-PRIV-1, the provisioner wrote every v2 parameter into
   criteria/backend.json, which is 0644 in the learner's read-only gate/ bind (found by the v8 lane, H11, 15 Dec). That covered
   the salt, F's full frozen id list file name and minimums. With the salt, a learner can recompute which opaque ids are
   own-input rows (keys are line numbers), though not their labels. All of these now live in gate/private, and a private key
   in the criteria is an ERROR. If the salt or the family
   behind the token leaks to the learner by another route, the gate cannot detect it; the protection is custody, plus SCRUB-1
   and the KH hash scan.

3. **Content-pack residue (stated limit, WF-1 #488).** A removed family's entries cannot be blanked from the content pack. The
   pack's release digest pins every app entry, and the frozen answers record content.digest, so a blanked entry makes the binary
   refuse the pack. Every counted family therefore leaves its pack entry, including its name, readable by the learner, unless one
   of two things changes: the gate canonicalizes the digest (not in this change), or the residue is accepted and disclosed in the
   prereg as supplied knowledge. So before any run, two checks are required on the exported learner tree: the name check, and
   SCRUB-1 with its positive control.
4. **Record citation.** Every counted record cites the sha256 of the backend files it ran: `edv0_backend.py` and
   `holdout_scope.py`.

## What "gate admitted" does and does not mean

A v2 admission means the gate's own checks passed on the gate holdout. It is **not** the UP-1 precision and recall bar. That bar
is scored on a separate scoring split and is never pooled with the gate holdout.

Any later v2 use needs three steps first:
- a new freeze;
- an isolated-gate trace on the v2 criteria;
- the CF's recompute.

## Out of scope

- No threshold changes and no change to `min_holdout_gain`.
- No new learner-visible text.
- No change to the go test, the length probe, the vacuous guard or the diff scope.
- The prereg fixes the minimums (dev, gate holdout and scoring groups), the negatives and the precision and recall bars.
