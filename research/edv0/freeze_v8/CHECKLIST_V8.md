# v8 freeze checklist (SYSTEM + arms) for the new-protocol run

Status: DRAFT for CF review, 14 Dec 2026. Record only; it decides nothing. Written for the week goal (the engine adds a
protocol family it does not know). No family names, constants or traffic in this file.

The last stamped freeze is 3cf192db (arms v7 rev 3). A v8 freeze names ONE final head, after the synthesis path (SYNTH-0/1)
has merged, and every item below is re-done at that head. Results at an earlier head are rehearsals only.

Tools (this directory's PR): `research/edv0/tools/freeze_record.py` (closure rows, tree ids, flag inventory) and
`research/edv0/tools/determinism_pair.py` (ledger identity through `dev_gaps/ledger_norm.py`).

## A. Code identity

| # | Item | How | Owner | Rehearsal on main 8eb413c (14 Dec) |
|---|---|---|---|---|
| A1 | Final head named; tree ids of edv0, arms, engineering (M1/M2), gate | `freeze_record.py trees --rev HEAD` | Engineer/this lane | edv0 464fc47b (was 5d121f2e), arms 7b3851bf (was 3d29e48f), engineering b95b2a3f (= 3cf192d), gate ee223398 (= 3cf192d) |
| A2 | Import closure of `run/dev_run.py` + subprocess scripts + data, sha256 of `git show` | `freeze_record.py closure --rev HEAD --prev freeze_3cf192d_shas.txt` | this lane, CF recomputes | 35 rows: 7 CHANGED, 4 NEW modules; 13 tree modules NOT LOADED by import (flag-gated). Check: at 3cf192db the tool gives the 29 recorded rows exactly, plus M1/M2 (addendum rows there) |
| A3 | Modules of the synthesis path | It must load on import or be given with `--extra`; a lazily imported module on a counted path is a missing row | this lane | synthesis path not merged yet |
| A4 | Arms `system_closure` (end of run) recomputed by the CF on the final head | `check_setup` / `dev_run` end closure | CF | old closures a362fcaa / 9c1e746d / 4079ef91 are void |
| A5 | Toolchain tree hash (go1.27.4), D0 tree ids (learner clone, gate d0/go, gate base) | trace addendum, as f4 | this lane | to do at the trace run |

## B. Behaviour at default flags

| # | Item | How | Rehearsal |
|---|---|---|---|
| B1 | Every option added since 3cf192d is opt-in (off by default) | `freeze_record.py flags --rev HEAD --prev 3cf192db` (exit 1 lists any that is not) | 18 new options. 16 opt-in. 2 flagged and reviewed: `--need` default 2 equals the old hard-coded `run(need=2)`; `--threshold-timeout` 60 only applies under `--threshold-search` and equals the old fixed 60 |
| B2 | Flag-off output equals the previous freeze on the dev sets (ledger identity after `ledger_norm`) | REGRESS-1/2 method, redone at the final head | REGRESS-1/2 passed on main 6b803b79 only; must be redone |
| B3 | The synthesis flag(s) ON: the counted configuration, written out in full (every flag value) | in the prereg and the run_start check | open |

## C. Counted adapter setting

| # | Item | Notes |
|---|---|---|
| C1 | SYSTEM builds its adapter with `go_only=True, local_go_test="off"`, supplied PROTOCOLS.md | FINDING: `run/dev_run.py` (SYSTEM's driver) has no option for this and always builds `ProtocolAdapter` with the defaults. The recorded dk3, dk4 and f4c ledgers show `go_only: false`. The arms' `dev_run.py` has `--e2e1-protocols-md`. A counted SYSTEM run needs a reviewed change (an opt-in `--e2e1-protocols-md` on SYSTEM's driver, B2-identical when off) or a CF ruling |
| C2 | The supplied PROTOCOLS.md for the new-protocol run | The current file (sha cf282324...) describes every family, including any family the KH draws. For an "unfamiliar" claim, the CF/leak lane must rule whether the drawn family's text is removed (a new sha, new hash in every record) or kept and disclosed |
| C3 | The learner clone holds the frozen fixtures (`migration/fixtures/`) and PROTOCOLS.md of every family | With `go_only=False` the adapter reads `migration/`. Even with `go_only=True` the files are present in the clone. Same ruling as C2 (remove from D0 and the clone, or disclose) |

## D. Determinism

| # | Item | How |
|---|---|---|
| D1 | Same head, same flags, same seed, two processes: ledgers identical | `determinism_pair.py RUN_A:WORK_A RUN_B:WORK_B` exit 0 |
| D2 | Same, with a different PYTHONHASHSEED | same tool; a third run |
| D3 | Both with the synthesis flag ON on the VS-1 dev family, and both at default flags on dev set 1 | four runs at least |
| D4 | The normaliser drops only listed timing keys: `unlisted_timing_like` and `wall_seconds_not_configured` empty | printed per run |

Tool check: the B6 pair of the 3cf192d freeze (b6a, b6b) gives identical (146 records each, same normalised sha) with
today's normaliser.

## E. Isolated-gate trace (diagnostic, not counted)

| # | Item | Notes |
|---|---|---|
| E1 | A dev run with the synthesis flag ON through `--gate isolated` on the real backend, fanotify-traced from before provisioning | operator generalised from the dk3 operator (base, knockout patches, traffic, extra run options and code dirs as inputs) |
| E2 | Read diff against the v8 closure + addendum | `read_diff.py`: new learner paths 0, forbidden learner opens 0, uid -1 rows attributed |
| E3 | Known blind spots, stated or closed | (a) reads inside the learner's tmpfs (its clone copy, /tmp) are NOT traced. This matters for C2/C3, because fixtures read from the clone would not show. Close it by removing the material from the clone, or by a watched non-tmpfs clone; (b) post-admission stages unreviewed in f4r/f4c: the new-protocol run needs admissions, so they must be reviewed this time |
| E4 | Gate scope | the gate counts gain only on frozen-case ids, so a new family can never show gain (roadmap blocker B2). The trace is diagnostic until the gate-scope card is decided |

## F. Arms parity

| # | Item | Notes |
|---|---|---|
| F1 | `plan_compare` supplied (13 gaps) and withheld (5 gaps) + `check_setup --system-order`, only_system = only_arm = 0, at the final head | as v7 |
| F2 | The synthesis path reaches the arms the same way | lesson from 9 Dec: a lever set with `getattr(self, flag)` or in `Run.acquire` does not reach the arms through `bound()`. The synthesised material must pass through `bound()` (or the arms get it as supplied input), and `plan_compare` runs with the flag ON |
| F3 | Which arms get synthesis | CF decides: an arm that does not get it is a different arm, not parity |

## G. Run protocol and sign-offs

- Prereg (Lee-signed by card), the cap ledger entry, salt and draw procedure (KH), gate G1-G3 texts.
- Any gate ERROR voids the run (SYSTEM and all arms). One blind run, nothing tuned after it.
- CF stamp on the v8 record (shas recomputed, closure, parity line, trace).
- Two-tier review: the freeze record, gate and parity items are the full-review tier (KH + CF).

## Open questions for the CF

1. C1: an opt-in counted-adapter option on SYSTEM's driver (preferred), or a ruling that the counted SYSTEM keeps the defaults?
2. C2/C3: remove the drawn family from the supplied PROTOCOLS.md and from the clone, or disclose?
3. E3(a): is a non-tmpfs, watched learner clone acceptable for the trace run (it changes the layout, not the code)?
4. F3: which arms receive the synthesis step?
