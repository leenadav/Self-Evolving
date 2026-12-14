# v8 freeze checklist (SYSTEM + arms) for the new-protocol run

Status: DRAFT v2, 14 Dec 2026. Record only; it decides nothing. One owner: the v8 freeze lane (PI, 14 Dec). v2 merges
the Engineer's draft (project folder `build_sprint1/v8_freeze/V8_FREEZE_CHECKLIST.md`, ec6515e0) and the CF's rulings of
14 Dec ~16:50Z. No family names, constants or traffic in this file.

The last stamped freeze is 3cf192db (arms v7 rev 3). The v8 freeze names ONE final head, after the synthesis entrant passes
Day 4. Every item is re-done at that head. Results at an earlier head are rehearsals only.

Tools: `research/edv0/tools/freeze_record.py` (closure rows, tree ids, flag inventory), `research/edv0/tools/determinism_pair.py`
(ledger identity through `dev_gaps/ledger_norm.py`), `research/edv0/freeze_v8/trace_operator.py` + `fan_watch.py` + `read_diff.py`
(isolated-gate read trace).

## CF rulings (14 Dec), binding on this list

- R1 Freeze form: the full per-file sha list of the run path. For each of the 7 differing v7 files and every file changed
  since 3cf192d: a reviewed diff, the PR that made it, and who reviewed it (KH and CF for runtime code). No pin on an
  unreviewed file. A diff stat is not a review.
- R2 Run path, derived mechanically: the files imported or read by a flag-ON and a flag-OFF run (sys.modules paths plus an
  opened-files trace). The freeze lists exactly that closure plus the Go tree.
- R3 Report-only tools (hang_census, gen_miss_census, acq_metrics, timeout_summary, ledger_index): not in the freeze, but
  their shas go in the record. Verification tools used in counted checks (check_setup, ledger_norm, plan_compare,
  counted_readiness, the gate client) ARE in the freeze list.
- R4 Counted adapter setting: an opt-in option on SYSTEM's driver, tier 2. It must be byte-identical when off (b6 = b6d norm
  sha 1296350260199aec..., the CF re-derives it). check_setup must refuse an arm/SYSTEM mismatch on it. A counted run with
  `go_only false` stays refused unless the prereg says so.
- R5 Drawn family material: REMOVE it, do not just disclose it. The learner tree and every arm's tree is the untouched
  evaluator copy minus a listed set of deletions (path list with sha, incl. the doc files and F's PROTOCOLS.md sentences).
  Non-F files must be byte-equal between the two trees (hash list). Git history reachable from the learner tree is
  scrubbed. The stripped PROTOCOLS.md gets a new sha, and the supplied-knowledge hash in run_start changes and is cited.
- R6 tmpfs blind spot: acceptable ONLY if the counted run uses the same non-tmpfs clone layout as the trace run, proven by
  the mount record in run_start. The allowlist mount and the KH's holdout hash scan stay as the second line. The fanotify
  trace is redone on the v8 tree on that layout.
- R7 Arms: the synthesis operator belongs to the engine entrants only. All arms get the same STRUCT-0 structure record and
  the same stripped tree. The "STRUCT-0 conjunction alone" and MEMORISE arms run without the loop.
- R8 Review tiers: the trace operator (custody machinery) and the SYSTEM driver option are tier 2 (KH + CF).
  freeze_record.py and determinism_pair.py are tier 1 (CF).

## A. What the freeze pins (the PI's list)

| # | Pin | How | Owner | Status |
|---|---|---|---|---|
| A1 | Synthesis entrant that passes Day 4 (SYNTH-1 or SYNTH-B) | commit + per-file sha list of code, config, seeds | PI verdict; this lane pins | OPEN |
| A2 | STRUCT-0 acquisition | code shas; config (caps, stage order); supplied/acquired split | Synthesis lane; this lane pins | OPEN (PR #478) |
| A3 | WHOLE-FAMILY harness | path + sha; protected custody (changes need CF + KH, new sha in every ledger line) | CF / KH | OPEN |
| A4 | NEWPROTO-ARMS table incl. "STRUCT-0 conjunction alone" (R7) | one file with sha: arm names, flags, caps; every arm's run_start key set; parity proof (F) | Baselines, KH | OPEN; arms v7 is stale (arms tree 3d29e48f -> 7b3851bf on main) |
| A5 | Gate backend + any exclusion-list change | backend sha; exclusion list sha; a change only if KH, Lee and CF clear it | KH, Lee, CF | OPEN (gate-scope card) |
| A6 | checks.json with the drawn family's holdout_file | file sha; path named; content unread by builders | KH, CF | OPEN |
| A7 | Counted guards (R3): check_setup, ledger_norm, plan_compare, counted_readiness, gate client | tool shas; output on the v8 head quoted | CF | OPEN. check_setup hard-codes `PROTOCOLS_SHA256` = cf282324 (the unstripped file); under R5 it must become a ledgered input |

## B. Code identity (R1, R2)

| # | Item | How | Rehearsal on main 8eb413c (14 Dec) |
|---|---|---|---|
| B1 | Head; tree ids of edv0, arms, engineering, gate | `freeze_record.py trees --rev HEAD` | edv0 464fc47b (was 5d121f2e), arms 7b3851bf (was 3d29e48f), engineering b95b2a3f (same), gate ee223398 (same) |
| B2 | Import closure + subprocess scripts + data, sha256 of `git show` | `freeze_record.py closure --rev HEAD --prev freeze_3cf192d_shas.txt` | 35 rows: 7 CHANGED, 4 NEW modules; 13 tree modules NOT LOADED by import. Tool check: at 3cf192db it gives the 29 recorded rows exactly |
| B3 | Flag-ON closure: the end-of-run closure of a flag-ON and a flag-OFF run (sys.modules) plus their opened-files traces; lazily loaded modules on a counted path become rows | run-end closure from the arms' `dev_run` / check_setup; trace (E) | OPEN: needs the entrant |
| B4 | Per-file reviewed diff for every changed run-path file (R1) | table: path, old sha, new sha, PR, reviewers | OPEN: 7 differing v7 files + the files changed since 3cf192d |
| B5 | Report-only tool shas recorded, not pinned (R3) | `sha256sum` list | OPEN |
| B6 | Toolchain (go1.27.4 tree hash, GOPROXY=off, GOTOOLCHAIN=local), python version, PYTHONHASHSEED | v7 values; re-check | OPEN |
| B7 | D0: base, knockout/strip patch list by sha, traffic files by sha, D0 tree ids (learner clone, gate d0/go, gate base) | operator `prepare` output + addendum | rehearsal: e5c0f90 + dev knockouts = f3af5ac9 (= the f4 clone) |
| B8 | Launcher (operator side): `code/v8_entry.py` sha, EVO_GOROOT / EVO_NO_UNSHARE | addendum | OPEN |

## C. Behaviour at default flags and the counted flag set

| # | Item | How | Rehearsal |
|---|---|---|---|
| C1 | Every option added since 3cf192d is opt-in | `freeze_record.py flags --rev HEAD --prev 3cf192db` | 18 new options. 16 opt-in. `--need` (2) and `--threshold-timeout` (60) were checked by hand: each equals the old hard-coded value |
| C2 | Flag-off ledger identity with the previous freeze on the dev sets (b6 = b6d style) | `determinism_pair.py`; REGRESS-1/2 method at the final head | REGRESS-1/2 passed on 6b803b79 only |
| C3 | The counted flag set: every opt-in option stated on/off with its value; unlisted = off | prereg + run_start check | OPEN after A1-A4 |
| C4 | SYSTEM driver counted-adapter option (R4) | tier-2 PR: opt-in, off byte-identical, check_setup refuses a mismatch | patch 973cf49 (project folder `freeze_v8/c4/`): OFF = b6d (norm 12963502...); ON differs only in run_start adapter_meta on dev set 1 (stub gate only; NOT counted-ready until a real-gate rehearsal with the flag ON, KH). CF + KH OK on the patch. PR after #483 |
| C5 | Stripped tree and stripped PROTOCOLS.md (R5): deletion list with shas, non-F byte-equality hash list, history scrub, new supplied-knowledge sha in run_start | Loop lane (dev) and leak-check lane (counted) | OPEN |

## D. Determinism

| # | Item | How |
|---|---|---|
| D1 | Same head, flags, seed, two processes: identical | `determinism_pair.py RUN_A:WORK_A RUN_B:WORK_B`, exit 0 |
| D2 | Same with another PYTHONHASHSEED | third run |
| D3 | With the counted flag set on the VS-1 dev family, and at default flags on dev set 1 | four runs at least |
| D4 | `unlisted_timing_like` and `wall_seconds_not_configured` empty per run | printed by the tool |

Tool check: the 3cf192d B6 pair (b6a, b6b) comes out identical (146 records each) with today's normaliser.

## E. Isolated-gate trace (diagnostic, not counted)

| # | Item | Notes |
|---|---|---|
| E1 | One dev run with the counted flag set, `--gate isolated`, real backend, fanotify from before provisioning, on the same non-tmpfs clone layout as the counted run (R6) | `trace_operator.py`. Rehearsal 14 Dec: probe learner exit 0, audit 301 attempts / 0 breaches |
| E2 | `read_diff.py` against the v8 closure + addendum: new learner paths 0, forbidden learner opens 0, uid -1 rows attributed | the copy reproduces the recorded dk4 diff exactly |
| E3 | Mount record shows the clone layout (R6); content scrub SCRUB-1 with positive control + forbidden-path refusal at provision | Operator: provision runs SCRUB-1 (`--scrub-config`, custody; tool pinned by sha) and refuses on exit != 0; writes `op/<name>_mount.json`; the probe prints the learner-view mount. 14 Dec check: the real SCRUB-1 (PR #480 head) on an unstripped rehearsal clone refused (exit 1, positive control found traces). FINDING: the learner clone is on tmpfs in both views (the gate supervisor mounts `<root>/learner` as tmpfs), so R6 needs a gate-lane layout change, and dev_run's run_start has no mount key (an edv0 change). OPEN |
| E3b | CF 14 Dec: the trace covers every mount EXCEPT the learner's tmpfs clone (same tmpfs layout in the trace and the counted run satisfies R6's 'same'); clone content is verified by SCRUB-1 + forbidden list + KH hash scan + tree shas (scrubbed source = learner copy at provision; copy unchanged at run start; recorded after the run). Needs the PI's/KH's written acceptance; a layout change instead would be a protected gate change (KH + CF) | operator writes `op/<name>_trees.json`; `run --counted` refuses a skipped scrub. OPEN: written acceptance; pin the merged SCRUB-1 (#480, d5784c2e) sha in the counted config |
| E4 | Post-admission stages reviewed (unreviewed in f4r/f4c; the new-protocol run needs admissions) | OPEN |
| E5 | Gate scope (gain only on frozen-case ids; roadmap B2) | the trace is diagnostic until the gate-scope card is decided |

## F. Arms parity (R7)

| # | Item | Notes |
|---|---|---|
| F1 | `plan_compare` supplied (13) + withheld (5) + `check_setup --system-order`, only_system = only_arm = 0 | as v7, at the final head |
| F2 | All arms get the same STRUCT-0 record and stripped tree; check_setup asserts both by sha | OPEN |
| F3 | The synthesis operator is not in the arms; the shim's `bound()` Run must not pick it up by accident (lesson of 9 Dec: levers reach the arms only through `bound()`) | plan_compare with the entrant's flags ON shows the arms' lists unchanged |

## G. Run protocol and sign-offs

- Prereg (Lee-signed by card), cap ledger entry, salt and draw (KH), gate G1-G3 texts.
- Any gate ERROR voids the run (SYSTEM and all arms). One blind run, nothing tuned after it.
- Disk and load rule (at least 4 GB free per cell, load stated, run-once ledger).
- Custody: builders never read sealed folders; name checks (KH via PI, CF token scan) on exact file shas before any repo landing.
- CF stamp on the v8 record (shas recomputed, closure, parity line, trace).

## Pending additions (CF notes 14 Dec 17:26Z; carried into the repo copy with the next PR so #483's reviewed head stays fixed)
- The counted freeze record states that `--dev-no-scrub` is not allowed; the CF checks the counted command line has no such flag (`run --counted` refuses it anyway).
- `tree_sha` ignores empty directories (stated).
- `after_equals_start: false` is expected only when `admitted_in_run` lists admissions; false with no admission = the run is VOID.
- SCRUB-1 merged in #480 (d5784c2e): pin that file's sha256 in the counted scrub config.
- R6 decision (PI ACCEPT, 14 Dec 17:27Z; KH written acceptance pending): the freeze record says verbatim "trace covers every mount except the learner's tmpfs clone; clone content verified by scrub + tree shas". A stated limit, not a pass on the clone. The gate-layout opt-in is dropped.
- KH 17:27Z: written acceptance of E3b (CF wording). Notes: the counted config must always pass `--counted` (refuse a run without it); tree_sha is content identity (files + symlinks), not a full tree identity (no empty dirs, no modes); the KH reads op/<name>_trees.json in his after-run scan.
- E3b FINAL WORDING (KH 17:29Z, supersedes the shorter line above; PI and CF accepted the limit): "trace covers every mount except the learner's tmpfs clone; clone content verified by scrub + forbidden list + tree shas + KH hash scan". KH conditions: (1) that exact wording; (2) every control recorded as PASSED for the run: SCRUB-1 with positive control pinned to merged #480 sha, forbidden-list refusal, tree shas (source = copy at provision, copy unchanged at start, after_equals_start), KH hash scan of F's holdout payloads at freeze and after the run (any hit = VOID); (3) the record says reads inside the clone are NOT traced and a learner clone read is not evidence either way; (4) a skipped or failed control = this acceptance does not cover that run; (5) covers v8 and families scrubbed under these controls only, not other layouts.
