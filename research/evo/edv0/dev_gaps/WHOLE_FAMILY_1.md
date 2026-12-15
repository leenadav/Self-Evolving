# WHOLE-FAMILY-1: dev gap sets with one family removed entirely (dev only, record)

Three dev gap sets for the one-week goal (an engine that adds a protocol it does not know; verification unchanged). In each, every
detection rule of ONE already-burned dev family is removed from an isolated copy of protocol-detector `e5c0f90`. Public records name
the sets only by opaque id and give counts (Lee card, 14 Dec 16:43Z). The specs, patches and traffic are private dev data in the
project folder (`edv0/whole_family_1/sets/`, `SHA256SUMS` there); raw traffic never goes in git. Tool: `whole_family.py`
(`make`, `traffic`, `check`, `--self-test`; tests in `tests/test_whole_family.py`). Not counted; no claim.

## What is removed (scope R1a, plus the VS-1 blanking the PI asked for)
- Removed: the family's parser or validator code, its registration (validator map, stream factory, first-byte dispatch, unhinted
  datagram probe), its entry in the engine's list of identifiable families, family-only helpers, and family-only tests. A generic
  helper the family's file also served moves next to its other user. The section comment is neutral.
- Blanked in the serve catalog (`go/internal/serve/catalog.json`): the family's profile text, description, ports and aliases.
- Kept: the bare label (catalog and pack `name`/`family`, the datagram hint table, the analyzer's display list, requirement
  inventory strings in a test file), so the label set of the gate and the frozen answers stays unchanged.
- Kept and recorded, not blanked: the content pack (`go/internal/content/pack.json`, byte copy `migration/fixtures/content.json`).
  Its release digest covers every application entry, and every frozen answer records `content.digest`. A blanked entry makes the
  binary refuse the pack (`content pack digest mismatch`, so every replay fails, measured on all three sets). With recomputed
  digests, every frozen answer would change. Its residue (description, ports, aliases) is therefore known inflation for an
  operator that reads the pack. For a counted family this needs a gate decision (digest canonicalization), not a dev patch.

## Checks (`whole_family.py check`, all on 14 Dec, go1.27.4 offline, every set passes all of C1-C6)
C1 the patch applies with `patch -p1` (as `dev_run.py --knockout-patch` applies it) and reproduces from the spec. C2 `go build ./...`
and `go vet ./...` pass. C3 no family identifier stem left in Go code. C4 the base build answers the family on its labelled rows
and the gap build answers it on none. C5 every other row's projection is unchanged. C6 no residue term (blanked strings, aliases,
ports, stems; the bare label masked) outside the exempt pack and test files.

| Set | Patch sha256 (prefix) | Patch lines | Family rows dev / holdout | Base answers family dev / holdout | Gap answers family | Other rows changed (of ~5,000) | Residue terms left |
|---|---|---|---|---|---|---|---|
| wf-a | 260314c6 | 535 | 74 / 72 | 27 / 25 | 0 | 0 | 0 |
| wf-b | c81a3026 | 118 | 40 / 27 | 37 / 20 | 0 | 0 | 0 |
| wf-c | 1c5fb344 | 188 | 38 / 46 | 18 / 29 | 0 | 0 | 0 |

Family rows include the family's own negative cases (truncated and malformed frozen cases), which the base does not answer as
the family. `go test -short ./...`: the base passes; the gap trees fail 9, 9 and 13 top-level tests (record, for the gate's
parent-relative reading). One of them is the catalog-vs-pack consistency test, which fails because of the blanking.

## Traffic (`whole_family.py traffic`)
Every default-config stream and datagram case of the frozen answers at `e5c0f90`, with `make_traffic.py`'s dev/holdout rule
(parity of sha256(case id)), no control sampling, so collateral is measured on all other families. Plus the family-labelled rows
of the earlier dev traffic (`spec_gen.py` positives), with their own split. Each row carries `label_source`: `reference` (a frozen
answer) or `detector` (kept because a detector that still held the family's rules identified it, RT-1).

| Set | Positives dev: cases / generated | Positives holdout: cases / generated |
|---|---|---|
| wf-a | 15 / 12 | 9 / 16 |
| wf-b | 6 / 31 | 3 / 17 |
| wf-c | 10 / 8 | 13 / 16 |

Positives are thin, so the Day-4 rule must count them by source.
Hinted and non-default-config cases are left out (the adapter replays with the default config).

## Limits
- Dev sets from burned families; the removal follows the family's own code, which a builder can read in the public base. They test
  the harness and the chain stages, not unfamiliar-protocol generalization.
- The pack residue above, and the label staying in the hint table and the display list.

## Learner-side strip (`whole_family.py strip`, VS-1 prerequisite from the KH exposure census)
After the patch, the learner's clone must not hold the family's expected outputs. The evaluator's copy stays untouched for the
0-regression check. `strip` runs on the learner's clone only. It always drops string literals naming the family from string lists
in `go/**/_test.go` (the requirement test selections). Then one of two modes:
- `--go-only` (recommended for VS-1, the E2E-1 setting: adapter `go_only=True`, local Go tests off, the full suite on the
  evaluator side) deletes everything outside `go/`. What is left on all three sets is only the bare label in the hint table or
  display list, the blanked catalog entry's label, and the digest-pinned pack: 5, 5 and 6 matches in 3 files. `go build` and
  `go vet` pass on the stripped trees.
- Full mode drops the family's elements from every JSON or JSON.gz case/entry list under `migration/`, and stubs the
  generator functions that name the family. It leaves documentation files, the dispatch table and function names: 42 to 175
  matches in 19 to 22 files. It is not enough for a counted run.

| Set | Frozen cases dropped (of 7,474) | Requirement cases dropped | Golden entries dropped | Test-selection strings dropped |
|---|---|---|---|---|
| wf-a | 123 | 55 | 120 | 2 |
| wf-b | 24 | 735 | 22 | 1 |
| wf-c | 73 | 337 | 277 | 2 |

Full mode drops whole golden entries and requirement cases (a capture or case that names the family anywhere), so the learner's
fixtures also lose those entries' other families. Learner-side only.

## Learner-side pack re-pin (`strip --repin-pack`, tier 2: custody machinery, KH + CF; counted use waits for the CF's ruling)
The binary checks the digests in `pack.json`'s own `release` block. `lock.json` is read only by tests, so re-pinning the lock alone
cannot work. `--repin-pack` blanks the family's pack entry in the learner's clone: the description becomes a neutral placeholder,
and ports and aliases become empty. It then recomputes the `application_catalog` component and the release digest with the tree's
own `tools/content_pack.py`, and writes `pack.json` and its migration copy. That file is executed, so it is loaded only if its
sha256 equals the pinned base copy (`28892557`, the same bytes at `e5c0f90` and `352b00c`). Otherwise it is refused before any import
(CF review). It also refuses unless the code reproduces the stored digests and the canonical layout, and unless exactly one entry
names the family. The report records the tool's sha256 and the pack's old and new sha256 and digests. It runs before `--go-only` removes `tools/`. The evaluator keeps the real pack and digest.

Measured on 14 Dec on the three gap trees (`strip --go-only --repin-pack`), against the unblanked gap build and the base:

| Set | Rows replayed | Replay errors | Projections changed vs gap build | Other rows changed vs base | Family answered | Release digest old / new |
|---|---|---|---|---|---|---|
| wf-a | 5,073 | 0 | 0 | 0 | 0 | cdaa5993 / bedf831b |
| wf-b | 5,093 | 0 | 0 | 0 | 0 | cdaa5993 / 39e71149 |
| wf-c | 5,069 | 0 | 0 | 0 | 0 | cdaa5993 / eadb601f |

`go build` and `go vet` pass. What is left in the learner tree is the bare label only (3 files, 4 matches per set).
Caveats: (1) `content_pack.py check` refuses an empty description, hence the placeholder. (2) The learner tree's lock, history and
content tests disagree with the pack, so learner-side Go tests stay off (the go-only setting). (3) Raw replay records carry the new
content digest and version; projections ignore them, but a raw cross-side comparison would not. (4) A candidate diff must never
touch the content files, or it cannot apply to the evaluator's real pack. The adapter's `build.py` FROZEN list does not cover
them today; adding `go/internal/content/` there is proposed for counted runs.

Residue statement (KH C3): the descriptive residue is gone, but the label is not. The entry's name stays as the supplied-label
vocabulary under R1a. KH (#489 R-C1): with the entry blanked and the label kept, the compiler reports "catalog: present", so a
counted new-label run needs no pack edit and the lock tests do not fail. That is a cleaner route than a compiled minimal entry.

Before any counted or comparison use (CF and KH positions on #500; not cleared):
- In a counted run the learner gets only an opaque token, so the pack entry must carry the token or be absent. The real family's
  name must not remain anywhere in the learner clone, and the scrub result is ledgered. The KH hash scan and SCRUB-1 still run on
  the exported tree.
- Run it only on a tree built from the base repository plus the recorded knockout patch. The tool's sha256 goes in the strip report.
- The gate must refuse a candidate diff that touches the content files. The NOPACK route (UP-1 §B4, #479) already does. Adding
  `go/internal/content/` to `build.py` FROZEN and the gate's protected set is a separate tier-2 change to protected components.
- The counted run records that learner-side Go tests are off. The strip runs before the learner starts, and its report (old and
  new digests, pack sha256, tool sha256) is ledgered.

## Label to opaque token (`strip --repin-pack --tokenize-label`, tier 2: KH + CF; follow-up to the re-pin)
This closes the B7 residue that the re-pin left: the bare label in the pack and its copy, the catalog's name and family fields, and
the Go hint table or display list. In the learner's clone, every quoted occurrence of the label under `go/` becomes an opaque token,
`fam-` plus 10 hex characters of sha256 of the set id (never of the family name, which could be matched against a candidate list).
That default is for dev only. For counted use the KH supplies its salt-derived label with `--token` (or the spec's `token`).
A token that is not a plain lower-case label, or that contains the family's label or a stem, is refused. The report records
the token's source.
The re-pin renames the pack entry to the token after checking the stored digests, keeps the applications in name order, and
re-pins the pack. Then the learner's content ledger is relocked: the lock's last entry takes the new release block and pack
digest, and test literals that pin the old values take the new ones. The tree's own `content_pack.py check` must then pass,
or the step refuses. The serve catalog is aligned: the token's family-profile element is dropped (the engine no longer
identifies it), and its application element takes the pack's placeholder description. The harness must map the traffic's labels
to the same token. The evaluator keeps the real label, pack and ledger.

Measured on 14-15 Dec on the three gap trees:

| Set | Family terms left (go-only) | Rows | Replay errors | Changed vs gap build | Other rows changed vs base | Family answered | `internal/content` + `internal/serve` tests (full tree) | Release digest new |
|---|---|---|---|---|---|---|---|---|
| wf-a | 0 | 5,073 | 0 | 0 | 0 | 0 | pass | 3edb7124 |
| wf-b | 0 | 5,093 | 0 | 0 | 0 | 0 | pass | a0768835 |
| wf-c | 0 | 5,069 | 0 | 0 | 0 | 0 | pass | c6ce6430 |

`go build` and `go vet` pass in both modes. The catalog-vs-pack consistency test passes again on the tokenized tree (it failed on
the plain gap tree). Chance matches inside base64 data are not counted here because `--go-only` removes those files.

### Spelling variants in the residue scan (15 Dec, after the KH found a hyphenated vendor name in wf-a docs)
The residue scan (C6, `strip` reports, `residue_terms_left`) now matches each strip term in every spelling, case-insensitively:
joined (`zorkwire`, which also covers camel case), and separated by a hyphen, space, underscore or dot (`zork-wire`, `zork wire`,
`zork_wire`). The separated forms need word boundaries, so a term never matches across unrelated words. Terms longer than 40
characters or of more than two words are matched literally. The self-test plants a hyphenated variant in a README and checks it is
counted, and checks near-misses are not.

Rescan of the tokenized trees (files / hits):

| Set | go-only mode | full mode (docs kept), variants | full mode, exact terms only |
|---|---|---|---|
| wf-a | 0 / 0 | 22 / 52 | 15 / 36 |
| wf-b | 0 / 0 | 18 / 35 | 18 / 35 |
| wf-c | 0 / 0 | 18 / 166 | 18 / 166 |

The 7 extra wf-a files are top-level and `docs/` notes; the learner never gets them in go-only mode. Full mode was already known not
to be enough for counted runs. Before any counted use, the KH's own residue scan and the SCRUB-1 control still apply.

### Counted strip (`strip --counted`, CF on #515, F3)
`--counted` refuses unless the strip is `--go-only --repin-pack --tokenize-label` with a supplied token (the KH's salted label,
by `--token` or the spec). The set-id default token is dev only. The check runs before the tree is touched. After the strip it
also refuses unless the serve catalog's family profile was dropped and its description aligned. The report then holds
`counted: true`, `label_token_source: "supplied"` and the two catalog booleans, which the freeze record carries.
A refused counted strip leaves the learner tree VOID: the post-strip refusal fires after the tree was rewritten, so the tree
is deleted and rebuilt from the pin, never reused (KH condition on #518). `label_token_source: "supplied"` only shows that a token
was passed: the freeze record carries the KH's token commit sha8, and the KH checks that the tree's token equals it (a spec token
counts only if the KH wrote that spec).
