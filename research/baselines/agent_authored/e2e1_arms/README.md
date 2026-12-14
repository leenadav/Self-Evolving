# E2E-1 baseline arms (deterministic, no LLM)

Independently agent-authored, not human-authored. Implements `/mnt/project-files/e2e1_baselines/E2E1_BASELINES_SPEC.md`
v2.2 (the Baselines owner's spec, CF-reviewed, with the PI's section 10 from Codex Phase III and Hermes 7). The author
read the spec, the E2E-1 preregistration draft v4, `research/evo/INTERFACE.md` rev 1 and PR #369's core. It did not
read any sealed folder, the key holder's folders, any hidden-gap environment, the SYSTEM's store or results, or the
PR #6 history.

## Arms

| Arm | Ordering of the next check | Knowledge | Carried across items |
|---|---|---|---|
| FRESH-M2 (weak floor) | atoms edited ascending, then salted hash | none | nothing |
| SPEC-FRESH (ablation) | spec-backed constants first, then FRESH-M2; layout check before build | supplied set | nothing |
| **FRESH-STRONG** (strong fresh solver) | spec-backed first, then within-item P(fail \| kind, last observation), then FRESH-M2 | supplied set + learner view | nothing (table emptied at every item) |
| **CONVENTIONAL** (Codex-style conditional failure frequency) | lowest P(fail \| kind, last two observations) first, back-off to last one, then kind; then FRESH-M2 | frozen dev-log table T, updated online | T |
| CONVENTIONAL-0u (control) | as above with P(fail \| kind) only | frozen dev-log table | T |
| CONVENTIONAL-FLAT (control) | all-ones table: must equal FRESH-M2 order (tested) | none | nothing |
| **RECHECK-WITNESS** | rerun every development failure witness on the current detector first (charged); candidates at sites of still-failing witnesses first; then FRESH-STRONG | supplied set + dev witness store | nothing beyond the frozen store |
| **STATIC-SYSTEM-ORDER** (PI 05:23Z) | SYSTEM's own order (`run/edv0.py` Run.acquire): routed library_register first, vacuous last, family-site rank, then `OP.order_score` = conditional admit rate on a FROZEN development history x 1e6 + library frequency; ties by SYSTEM's list position | SYSTEM's own functions; history from dev search logs | nothing (history frozen, no witness recheck, no carry) |
| NULL | no change, no checks | none | nothing |

Move space (PI 05:23Z, 05:28Z): every arm gets SYSTEM's own `Run.localize` family sites in both label modes
(`--arm-localize both`, the default), because SYSTEM's round localizes in both (with labels withheld its family comes
from its own introspection of the detector, never from labels). `supplied` and `off` exist for the record. Arms and SYSTEM
then search the same move space and the comparison is about ordering. As in SYSTEM's round, the localized gap feeds acquire, candidates, the plan and the dev check.
SYSTEM's probe step is not given to the arms (declared). `plan_compare.py` reports `reachable_without_localize`.

Spec channel: the freeze-head adapter emits no `spec_constant` records. The SPEC arms read the supplied PROTOCOLS.md
sentences naming the gap's family (`documentation` records, provenance supplied) and take every integer literal in them,
as decimal and 0x-hex (`evo_shim.SPEC_NUM_RE`, fixed). The layout check stays "not available" (no supplied field
layouts), so SPEC-FRESH has no layout step.

Observations: o_0 is the item's M1 cluster kind; each failed candidate adds its outcome class (`layout_reject`,
`build_fail`, `dev:invalid`, `dev:unknown`, `gate:<reason class>`). Laplace alpha = 1, back-off threshold m = 3
(spec 9F, fixed, not tuned). Back-off: the first of (kind, last 2 obs), (kind, last obs), (kind, ()) with >= m tries;
if none has m tries, (kind, ()) is used anyway with Laplace, and an empty cell gives 1/2 (planted test). Ties always by
sha256(SALT + "\x00" + canonical edit), hex ascending (spec 9E; the separator is in the manifest text).

## Common frame (spec 0, 8, 9)

Every arm (except NULL) uses the same adapter as SYSTEM through `evo_shim.py` (INTERFACE.md rev 1: M2 candidates,
hermetic build, `dev_verify`, gate submission, learner view, admit). Per item: common triage (`research/evo/core/triage.py`,
injected, its hash in the manifest); a non-`missing_capability` label abstains with 0 checks; otherwise checks run in
the arm's order until the per-item cap. Check = layout check, build, dev verification, gate submission, or witness
rerun (spec 9C). UNKNOWN and INVALID dev verdicts never reach the gate. Abstention iff the cap (or the candidate set) is
exhausted without an accept (spec 9B).

## Accounting (spec 9C, 10L; prereg 5)

- Counts (checks, by type), process CPU seconds (self + children, so Go builds are included) and elapsed seconds are
  three separate fields; none is converted into another here (the tau conversion is the prereg's).
- Nothing is free: the CPU and elapsed time between two ledger events are charged to the later event, so candidate
  generation, ordering, failed proposals and bookkeeping are all charged (tested with a planted meter).
- Column A = per-item work. Column B = A + offline/acquisition (building T from development logs, the witness store).
- Readouts at 50/75/100% of the per-item cap by prefix replay (no in-flight credit). `run_full` also runs each level as
  its own capped run and reports where prefix replay is inexact (CONVENTIONAL's online T can learn from checks past the
  prefix; a later item may be searched on a detector the prefix would not have admitted).
- Replay-timeout budget (opt-in, dev only; arms parity for SYSTEM's `--replay-timeout-budget`, plan
  ARMS_PARITY_PLAN_RTB 98d14e61): `dev_run.py --replay-timeout-budget N` (`run_arm`/`run_full` `replay_timeout_budget=N`).
  After an item's N-th charged dev check whose replay timed out (the shared adapter's trace key `replay_timeout`, read by
  `EvoShim.dev_timed_out`), the runner writes `timeout_budget` (uncharged) and `abstain` reason `timeout_budget`, and the
  item stops. Off (the default) the ledger is byte-equal to before (tests/golden_rtb_off.json, recorded before the
  change). A stop leaves CONVENTIONAL's carried table without the item's later outcomes, so later items can be ordered
  differently: a lever effect. check_setup: absent everywhere = off; otherwise the same N in every run and, with
  `--counted`, in SYSTEM's run_start (`--system-run-start`). Not a counted setting.

## Freeze before any E2E-1 draw (spec 9I)

1. Run the arms on the key holder's DEVELOPMENT families only (never E2E-1 families); keep each arm's search log
   (`search_log` argument, the format `policies.table_from_dev_logs` reads) and the development failure witnesses.
2. Build T (depth 2 and 0) and the witness store from those logs; report the number of development gaps and the
   number of cells with >= m observations; if CONVENTIONAL orders like CONVENTIONAL-0u/FLAT on the E2E-1 candidate
   sets, report the floor as non-informative: `dev_table_report()` gives the search count, cells >= m and that flag.
   For RECHECK-WITNESS, `witness_disclosure()` gives the witness count and how many still fail on D0; the readout lists
   items whose cap was consumed by reruns alone.
3. `python3 -B arm_runner.py --manifest` gives the code hashes; add T's sha256, the witness store's, the SALT ledger
   entry, the gap order and the core triage hash (`load_core_triage`) and commit the manifest in a ledger entry. No
   code edit afterwards.

## Declared differences from SYSTEM (for the report)

(R) arm-favouring, kept apart from (D):
- SPEC arms: integer literals of the supplied PROTOCOLS.md sentences; SYSTEM gets the same documentation records but does
  not read numbers from them (OP.knowledge_values reads only payload "values").
- STATIC-SYSTEM-ORDER: a frozen history from the development searches of the three fresh arms (not SYSTEM's own rounds),
  so its cond_rate term can differ from SYSTEM's; SYSTEM's history starts empty and grows within its run.
- The shim tries each byte-identical repeated diff once; SYSTEM's list keeps the repeats (plan_compare lists them).
Other:
- The spec ablation cannot be tested on the development gaps: the adapter emits documentation records only for
  PROTOCOLS.md exclusion sentences that name the family, and there are none for lifx-lan, tplink-smarthome or tacacs, so
  SPEC-FRESH orders exactly like FRESH-M2 there. `\b\d+\b` also catches list numbers and the digits 0-9.
- SYSTEM's charged probe is not given to the arms. SYSTEM probes only when needs_probe holds on the localized sites AND
  the adapter has `probe()` (run/edv0.py Run.round, `hasattr(self.ad, "probe")`); the protocol adapter at 84cab5c has
  none, so SYSTEM never probes (f5.run.jsonl has no probe record) though needs_probe is true on 7 of 13 dev gaps.
  plan_compare records needs_probe, adapter_has_probe and system_probes per gap; `check_setup --plan-compare` fails if
  system_probes is not False on any gap, or needs_probe and adapter_has_probe (taken from the adapter object with
  hasattr, not a constant) are both true, or either is missing; then it goes to the CF. If a later freeze head gives the
  adapter a probe(), the check fails on every gap where needs_probe holds: intended (CF 08:35Z).
- Gap order (declared asymmetry, CF 06:09Z): SYSTEM takes the next gap by its contract ranking (rank_by_contract) and
  stops once two missing-capability gaps in a row are admitted (Run.run, need=2) or after 20 rounds; the arms take the
  M1 report order and search every gap. The per-gap cap is per gap, so with no admission the per-gap search does not
  depend on the order; but the order decides which gaps SYSTEM searches at all (it may stop before the last ones) and,
  after an admission, on which detector a later gap is searched. Its effect on dev is reported per gap (which gaps each
  side searched, on which tree; check_setup compares per gap on the pre-admission prefix and on equal detector trees).
- Unverified mapping (CF 06:09Z): STATIC-SYSTEM-ORDER's history is built from dev search logs (template = the kind of the
  last accepted, else last attempted, candidate; admitted = any accepted attempt). `check_setup --system-order` checks
  SYSTEM's order only on its first gap with an empty history; the mapping from dev logs to SYSTEM's own growing history
  is not checked, and it can make STATIC weaker or stronger than SYSTEM's real order.
- In-sample (CF 08:00Z): the dev numbers of STATIC-SYSTEM-ORDER, CONVENTIONAL, CONVENTIONAL-0u and RECHECK-WITNESS on the
  dev gaps whose logs built their state are IN-SAMPLE (reference only). The numbers that count for the strongest-baseline
  choice are out-of-sample: leave-one-gap-out (`dev_run.py --hold-out-gap G --only-gaps G`), the state built from the
  other dev gaps only. With three dev gaps that leaves two gaps of history per run; reported as is.
- The spec regex takes every integer in the supplied sentences, not only protocol constants: broad, arm-favouring (R).
- History template (PI 08:30Z, D): SYSTEM appends to its history the template of the last candidate it considered
  (`cur["candidate"]`, run/edv0.py), whether or not it was checked or admitted; the arm's history uses the last accepted
  attempt, else the last attempted one, from the dev search log. On an admitted gap both are the admitted candidate (both
  stop there); on an unadmitted gap they differ when SYSTEM chose a candidate that was never attempted in the log.
- Evidence-less gaps (CF 08:30Z B): the arms log SYSTEM's ev_kind as it is ("" when a gap has no evidence), so the
  frozen history key matches SYSTEM's; until 8f940bd5 the arms wrote "none". No dev gap is evidence-less (every dev log's
  cluster is `reference_disagreement`), so the fix changes nothing on dev.
- Check cap vs list cap (CF/PI 08:30Z C): SYSTEM orders a list truncated to the adapter's m2_max_candidates (200) plus its
  operator list; the arms' per-gap check cap is 40 (= SYSTEM's cand_cap, the registered checks per gap). The orders can
  match only while the check cap <= 200; each run record states `cap_vs_list_cap` and `check_setup --counted` asserts it.
- Provenance (CF/PI 08:30Z A): `check_setup --counted RUN... --state DEV_LOGS WITNESSES LEDGERS...` finds the state files
  by the shas the run records name (a file the run did not consume cannot stand in) and fails unless every item and every
  gap key in them is one of the run's dev gaps; a missing file or a hidden or sealed path name fails too. The dev gaps are
  the run's dev_set_gap_ids (every M1 gap of its traffic, recorded by dev_run from this change on), else its gap_ids when it
  searched the whole set, else (an --only-gaps run) the gap_ids of a whole-set run on the same traffic sha in the same
  check. The dev ledgers are found by the shas the run's own acquire event records; logs or witnesses without a
  ledger sha fail. An --only-gaps run must observe exactly its gaps, inside the whole-set run's gap_ids.

## Status

- Code, accounting, readouts, shim, freeze manifest and the checks of the CF and the PI: `tests/test_arms.py`
  (`python3 -B -m unittest tests.test_arms`, 90 tests).
- Dev runs (stub gate, not counted) on SYSTEM freeze head 84cab5c with the counted adapter setting are in
  `/mnt/project-files/e2e1_arms_dev/` (not in git: the witnesses carry raw traffic hex).

## Spec v2.2 (section 11) points

- 11N / prereg section 5: one arm-neutral per-gap cap for every arm. `arm_neutral_cap()` implements the CF's ruling
  (18:42Z): max over non-NULL arms of the nearest-rank p90 of dev checks to a verified accept, an unclosed dev gap at the
  dev hard cap, the max instead of p90 below 10 dev gaps, rounded up to a power of two, no multiple. The SALT is the key
  holder's (one for all arms, ledgered before D0). The CF checks both against the prereg text before any ledger entry.
- 11O: CONVENTIONAL orders candidates (not checks inside one) by highest estimated accept probability; the check
  sequence inside a candidate is fixed by the runner.
- 11P: `witness_disclosure()` gives the number of stored witnesses and how many still fail on D0 before any run; the
  readout also counts still-failing witnesses per item. Hashes are registered only after CF clearance.

## What the report must state (CF review of 5f7a9cff)

- Gate timeouts raise `GateTimeout`: the run is INCONCLUSIVE, never a rejection, and is not fed to any table.
- The gate runs in its own process: its CPU is in an arm's numbers only if the gate reports `gate_cpu_s` (in the result
  or its `economics`); the readout sums it apart and counts submissions without it. Check counts stay the unit.
- Column B charges the full development runs that produced CONVENTIONAL's table and RECHECK-WITNESS's witnesses
  (`dev_ledgers`: their CPU, elapsed and checks, with ledger shas), not only the table build.
- Triage is common and reads `spec_supports`, so FRESH-M2 receives spec information through triage; SPEC-FRESH vs
  FRESH-M2 isolates the spec only inside the search, not in triage.
- Every arm abstains with 0 checks when triage does not say `missing_capability`, so decoy handling is the common
  module's, and the arms' wrong admissions on decoys are 0 by construction. P2 and the second clause of P4 say nothing
  about the arms. If the adapter's evidence gives an over-strict validator or a dispatch collision a label other than
  `missing_capability`, no baseline ever searches those gaps: that is to be checked with the Engineer before the freeze.
- The three documented-exclusion decoys are labelled by `documented_exclusion` in the common triage, so they cost no
  discovery in any arm (0 checks). For a missing-family gap, `spec_supports` must come from the supplied reference set,
  not the detector's catalogue (CF, 18:51Z; with the loop owner for INTERFACE.md rev 2); the dev-knockout triage labels
  per gap type are ledgered before D0.
