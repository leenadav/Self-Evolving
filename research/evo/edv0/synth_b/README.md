# SYNTH-B: a predicate learner that writes a detector rule from labelled dev flows

Dev-only, opt-in research tool for the one-week goal (the engine adds a protocol it does not know). It is the
**independent, competing** attempt beside the M1 lane's SYNTH-0. Its author did not read SYNTH-0's design or code, by
design. Python 3.9, standard library only, no LLM, no network. Nothing here runs unless called; no existing code path
changes.

## What it does

1. `learn.py` reads a dev traffic file and keeps only `hex`, `transport` and `label` of each row. Source ids, input ids
   and `family_case` are dropped on load, so the learner never sees a fixture id. For one target label it learns a
   **profile**: a few conjunctions ("rules") of payload predicates.
2. `emit_go.py` turns profiles into Go in a scratch protocol-detector export: one generated file per package plus one
   hook line in `candidates()` (UDP) and one in `Select()` (TCP stream dispatch).
3. `devcheck.py` runs the Go-level dev check on one WHOLE-FAMILY-1 set: it builds BASE, GAP (the set's
   `removal.patch`) and SYNTH (GAP plus the emitted rule) on the pinned Go through the adapter's build jail, replays
   every dev row through all three, and counts recovered family rows, dev false admissions and regressions on every
   other row. It never opens a holdout file.

## The model

Candidate predicates over a payload `d`:

| kind | meaning |
|---|---|
| `minlen` | `len(d) >= n`, the smallest positive length (also the read guard) |
| `byte` | `d[o]` in a set of at most 4 values, `o < 32` |
| `bits` | `d[o] & m == v`: the bits every positive agrees on when the byte itself varies (at least 4 bits) |
| `lenfield` | an unsigned 1/2/4-byte field (BE or LE) equals `len(d) - c`, `0 <= c <= 64` |
| `text` | the payload decodes to printable text under one transform of a small library |
| `json` | the decoded text is one JSON document (RFC 8259 plus NaN/Infinity, our own grammar) |

Learning per transport, per target label:

* **Find-S pool**: every predicate that holds on all positives. A byte set needs no value seen only once
  (Good-Turing unseen mass <= 0.05) and at least 5 positives per value; a length field needs two or more distinct
  positive lengths.
* **Policy** `core` (default): the strong invariants of the pool (length fields, text/JSON, single-valued bytes, the
  read guard), then weak ones (byte sets, bit masks) chosen greedily only while a dev negative still passes. `full`
  takes the whole pool, `minimal` a greedy cover. The default was picked on the dev k-fold below, before any held-out
  number existed.
* **Tolerance**: a dev negative that the whole pool accepts is tolerated only when it carries a verdict label
  (`!malformed`, `!unknown`, ...), and only up to max(2, 15% of the positives). It is then a counted dev false admission.
  Another family's flow is never tolerated. Otherwise the positives are split on a byte value (sequential covering, up
  to 3 rules), and a positive that cannot be covered is reported as uncovered, never forced.

## Supplied knowledge (declared in every profile that uses it)

* Text transforms: identity, XOR with a constant, XOR autokey with a seed. The learner picks the transform and key from
  the positives (identity first). The transform names no protocol.
* Grammar: one JSON document.

Disclosure: the JSON grammar, the autokey transform, the bit masks and the tolerance rule were added **after looking at
the three burned dev families' rows**. The design is therefore tuned on dev set 1. While diagnosing, the author also
printed the source ids of a few dev rows of these public families. The learner code never reads them. This is why the
real test is a family the author has never seen, under the comparison rule below.

## Settings (named, recorded in every profile)

- `--tolerance default|0`: `0` is the gate-bound setting (red-team B2). No dev negative may pass, which matches the gate's
  0-regression rule. `default` tolerates verdict-labelled negatives as described above.
- `--transforms all|no-autokey|id|none`: the text-transform library, for the ablation (red-team B1).
- `--min-branch 3`: every rule (branch) needs at least 3 positives of its own (SYNTH-B's private-support rule; SYNTH-0 uses 4).
- `--split byte|byte+menu` (entrant v2): `byte+menu` lets sequential covering also split the positives on ONE shared-menu
  setting (T, parameter, s = 0, validator json or printable_balanced) that holds on MORE THAN HALF of them; only a strictly
  larger consistent subset replaces the byte split. Why: one positive the strict validator refuses (a NaN literal) removed the tv
  atom from Find-S on the whole set, and the rules fell back to ciphertext prefixes. The majority condition stops a validator
  that holds by coincidence on a few binary positives from splitting them (seen on lifx). Both were found on dev set 1:
  SELECTED-ON.

## Dev results (dev set 1 traffic only, 799 rows; report-only, no held-out data)

Since Day 4 rule rev 3, builders read dev set 1 traffic only. dev_run_1 also read the WHOLE-FAMILY-1 sets' own traffic_dev
files (85 labels, 13 of them outside dev set 1). That exposure was reported to the KH, CF and PI, with a manifest. Every
run now writes `manifest.json` (files read, sha256).

**Python 5-fold, grouped by payload, `core` policy, permuted control with B = 19 shuffles (seeds 1..19, whole pipeline
refit each time).** MEMORISE recall is 0.00 in every row (no byte copies across folds).

| family (gap) | tolerance | transforms | P | R | dev FP | shuffles with any TP / meeting P>=.99,R>=.8 |
|---|---|---|---|---|---|---|
| wf-a | default | all | 0.93 | 0.96 | 2 | 2 / 0 |
| wf-a | default | no-autokey | 0.41 | 0.26 | 10 | 2 / 0 |
| wf-a | 0 | all | 0.75 | 0.22 | 2 | 1 / 0 |
| wf-a | 0 | no-autokey | 0.50 | 0.04 | 1 | 1 / 0 |
| wf-b | default | all | 0.95 | 1.00 | 2 | 2 / 0 |
| wf-b | 0 | all | 0.95 | 1.00 | 2 | 2 / 0 |
| wf-c | default | all | 0.67 | 0.89 | 8 | 0 / 0 |
| wf-c | 0 | all | 0.64 | 0.50 | 5 | 0 / 0 |

wf-b and wf-c are unchanged without autokey, since they use no transform.

**Library ablation (red-team B1).** On wf-a, recall falls from 0.96 to 0.26 without the autokey transform. The autokey
transform matches the removed rule of that family, and it was added after looking at its rows. **wf-a is SELECTED-ON for
SYNTH-B.** Its number is not evidence of generalisation, and it cannot decide a SYNTH-B win (C-SYNTH, section 2). An unseen
family benefits from the library only if it happens to be an XOR-obfuscated text or JSON protocol.

**Go-level, in-sample** (learned on all dev rows, then all 799 rows replayed through BASE, GAP and SYNTH builds on go1.27.4;
SYNTH-B's own emitter, `emit_go.py`):

| gap | tolerance | family rows recovered (BASE / GAP / SYNTH) | dev false admissions | regressions | atoms |
|---|---|---|---|---|---|
| wf-a | 0 | 27 / 0 / 13 | 0 | 0 | 44 |
| wf-b | 0 | 37 / 0 / 37 | 0 | 0 | 77 |
| wf-c | 0 | 18 / 0 / 14 | 0 | 1 | 18 |
| wf-a | default | 27 / 0 / 27 | 2 | 1 | 5 |
| wf-b | default | 37 / 0 / 37 | 2 | 0 | 21 |
| wf-c | default | 18 / 0 / 18 | 3 | 0 | 10 |

The one tolerance-0 regression (wf-c) is one flow of another family that `emit_go.py`'s top-of-Select hook pre-empts. The shared profile/1
compiler (PR #489) hooks only the unknown path, plus a bounded first-byte hook where it is needed. Evaluation goes through
the shared compiler (`learn.py learn ... --profile1 P.json`), and `emit_go.py` stays for dev diagnosis only.

Through the shared compiler (PR #489 head 6a48e0b, `profile1/verify.py`, same trees and traffic). The profiles are
`learn.py --profile1` output; their clauses are identical to the ones checked here, and only the entrant name differs:

| gap | tolerance | engine == reference | regressions | family rows repaired |
|---|---|---|---|---|
| wf-a | 0 / default | 799/799, 799/799 | 0, 0 | 13, 27 |
| wf-b | 0 / default | 799/799, 799/799 | 0, 0 | 37, 37 |
| wf-c | 0 / default | 799/799, 799/799 | 0, 0 | 14, 18 |

That regression is gone because the shared compiler does not pre-empt Select. Outputs:
`/mnt/project-files/edv0/synth_b/profile1_verify/draft3/`.

Read honestly: tolerance 0 removes the dev false admissions but costs recall on wf-a and wf-c, which have 6 to 15 unique
positives. Their negatives are verdict-labelled family messages that only body semantics can separate. RT-1 applies too:
dev set 1's generated positives were filtered by the base detector, so these recalls are optimistic. Generator-disjoint
recall is not measured here, because the learner never reads row origin.

Run outputs (profiles, patches, reports, manifests, sha256s): `/mnt/project-files/edv0/synth_b/dev_run_1/` (WF1 traffic,
superseded) and `dev_run_2/` (dev set 1 traffic), not in git.

## Comparison with SYNTH-0

C-SYNTH, accepted by the PI and the CF with amendments, is filed at `/mnt/project-files/edv0/synth/C_SYNTH_RULE.md`. It is a dev
check on set 1 (SELECTED-ON where a choice follows a result), never the Day 4 pass. In short: one declared entrant per lane, and
arms (MEMORISE, "STRUCT-0 alone") scored the same way. Everything goes through the shared profile/1 compiler. Each entrant is
frozen with patch shas, then evaluated once by the CF on its own export. Admissibility means a deterministic build, the other
families' Go tests, and 0 regressions. Then the Day 4 per-gap bars apply, and only (a) gaps passed or (b) fewer FP can decide a
win. There is a fixed-seed permuted-label control, and wf-a is excluded as SELECTED-ON for SYNTH-B. Dev numbers never decide.

## Entrant v2 (proposed; declaration in project files, edv0/synth_b/entrant_v2/)
`learn.py learn TRAFFIC LABEL --policy core --tolerance default --transforms all --min-branch 3 --split byte+menu --profile1 P1.json`.
Chosen by a rule written before scoring (edv0/synth_b/entrant_v2/SELECTION_RULE.md, sha 610fca51): two candidates (split + tol 0,
split + tol default), grouped 5-fold CV pooled over the three dev families, eligible if UCB95(FP) <= 0.02 over pooled negatives and
0 other-family FP, then the higher pooled recall.
| | pooled CV tp/fn | FP ('!' rows) | other-family FP | UCB95 FP | tplink | lifx | tacacs |
|---|---|---|---|---|---|---|---|
| v1 (tol 0, byte split) | 52/30 | 9 | 0 | 0.0068 | 6/27 | 37/37 | 9/18 |
| split + tol 0 | 52/30 | 9 | 0 | 0.0068 | 6/27 | 37/37 | 9/18 |
| v2 = split + tol default | 78/4 | 12 | 0 | 0.0084 | 25/27 | 37/37 | 16/18 |
All SELECTED-ON dev set 1; not held-out evidence. Go level (full fit, wf gap trees): 799/799 agree, 0 other rows changed.

## Declared entrant v1 (superseded by v2 if accepted)
`learn.py learn TRAFFIC LABEL --policy core --tolerance 0 --transforms all --min-branch 3 --profile1 P1.json`, compiled by the
shared profile/1 compiler. Tolerance 0 because it is gate-bound (red-team B2). `text`/`json` under autokey/xor are SUPPLIED
knowledge and declared in the profile. No setting is chosen from held-out data.

## Disclosed residue
Intermediate commits on this PR's public ref (before 79300f0) named one non-set-1, already-burned family in the README. The
KH found no exposure change. The PR is squash-merged so the text stays off main.

## Input allowlist (PI ruling 14 Dec 17:04Z)
`learn.load` reads only `/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl` (dev set 1), resolved through symlinks, and only
when its sha256 equals the pinned one; anything else raises `TrafficRefused` before a row is parsed. `devcheck.py` reads rows
through it and writes a manifest of every file a run reads. Tested in `tests/test_synth_b.py` and the self-test.

## Transform library: the shared menu (CF ruling 14 Dec 17:03Z)
Default `--library menu`: transform atoms come ONLY from the shared menu (struct0-transform-menu/2, sha256 a2fe8e2a..., rev 2: const_run not with xor/autokey) as
profile/1 `tv` atoms, evaluated with the shared compiler's own semantics (`profile1/compile.py`, imported, not copied), so
every arm and entrant has the same menu. Search: every menu transform setting in its fixed order (T, parameter) from start 0
and from each found length field's end; for each validator (strict JSON, printable_balanced, const_run = the decoded
positives' common prefix, 2..32 bytes) the first setting that holds on EVERY positive is offered to the rule. Report every
number that uses it with "transform atoms: designer-knowledge menu, not discovered". `--library own` reproduces the earlier
private predicates (lenient JSON with NaN, all-printable text) and is not an entrant setting.

Dev set 1 CV with the menu (`dev_run_3/cv_matrix_menu.txt`, grouped 5-fold, B = 19 permuted controls, SELECTED-ON for wf-a):

| gap | tolerance | menu P/R | own-library P/R (dev_run_2) | perm shuffles meeting bars |
|---|---|---|---|---|
| wf-a | default | .81/.63 | .93/.96 | 0 |
| wf-a | 0 | .75/.22 | .75/.22 | 0 |
| wf-b | default, 0 | .95/1.0 | .95/1.0 | 0 |
| wf-c | default | .67/.89 | .67/.89 | 0 |
| wf-c | 0 | .64/.50 | .64/.50 | 0 |

Read honestly: the menu's strict JSON and printable_balanced are narrower than the old lenient grammar, which cost wf-a recall
at the default tolerance. The entrant setting (tolerance 0) is unchanged. Go level through the shared compiler, in-sample,
dev set 1: tolerance 0 repairs 13 / 37 / 14 family rows, default 27 / 37 / 18; 799/799 engine == reference and 0 other rows
changed on all six (`dev_run_3/verify_menu_*.json`).

## Commands

    python3 -B learn.py learn TRAFFIC.jsonl LABEL [--policy core|full|minimal] [--tolerance default|0]
                             [--transforms all|no-autokey|id|none] [--out P.json] [--profile1 P1.json]
    python3 -B learn.py cv TRAFFIC.jsonl LABEL [--shuffles 19]   # grouped k-fold + MEMORISE + B permuted controls
    python3 -B emit_go.py apply TREE P.json [...]        # TREE: a scratch export only
    EVO_GOROOT=... python3 -B devcheck.py --set WF_SET_DIR --work NEW_DIR [--tolerance 0]   # dev set 1 traffic by default
    python3 -B learn.py --self-test; python3 -B emit_go.py --self-test; python3 -B -m unittest discover -s tests

Out of scope: any held-out evaluation, the gate, protocol-detector itself (only scratch exports are written), and
counted runs.
