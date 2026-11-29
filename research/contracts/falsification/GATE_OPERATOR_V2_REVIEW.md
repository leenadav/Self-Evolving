# Gate operator rev 2 (M2, mode K): what it is and what Lee approves

ESTIMATED, empirical; no contract check applied. Custody: convention only (chat approval, as for A6' and mode K). Supersedes revision 1 and the defence table of `GATE_DEFENCES_M05.md` (its defence (d) line, "not yet implemented", is superseded by the table below; that file is not in the rev 2 list) (`GATE_OPERATOR_V1.sha256`, `verifier/gate_bit.py`), which stays in the repository unchanged and is not in force once rev 2 is approved.
No acceptance criterion, floor, verifier or amendment changes: `verify_k_binary.py`, `mode_k_compare.py` and `AMENDMENT_V5_K_MODE.sha256` are the approved files, byte for byte.

## What it does
`verifier/gate_submit.py --config GATE_CONFIG SYSTEM GAP DIFF` prints exactly one word, ACCEPT, REJECT, ERROR, CLOSED or CAP. Everything else (R, T, the hidden and the public cases, the sealed policy pre-check) comes from the operator's own config; the harness passes only SYSTEM, GAP and DIFF.

| Defence (M05 Prop 5) | How rev 2 enforces it |
|---|---|
| (a) one bit | one word on stdout; reasons, counts and ratios only in the private ledger; a crash or any unexpected failure is REJECT, never ERROR (a hidden-dependent crash must not show); the answer is released at the pad time |
| (b) stop at the first accept | the ledger closes (set, gap, system) at the first ACCEPT; later calls are CLOSED |
| (c) cap per hidden set | 100 hidden queries per set, charged before the hidden run; at most 20 submissions per (gap, system) pair, charged at the start; a set serves at most 5 systems; unknown gap ids (they come from the arm) are REJECT with no charge |
| (d) disjointness | before every call the set's hidden units (sha256 of the canonical input part of each case) are compared with a manifest of every unit the system could read (interface inputs, references, target-tree fixtures, spec corpus; built by `--readable-build`); any overlap taints the set and the answer is REJECT without evaluation; a missing manifest fails closed. After the run, `--post-run` repeats the check with the provenance read list and the active-query transcripts, and marks the set and run for audit. Limit: exact-unit overlap only; near-duplicates are the companion generator's job (private seed created after the freeze) |

Build and pre-check order, per prereg rev 6 and rev 7 (8.2): diff allowlist and apply check (the adapter's `apply_checked`) are REJECT; R and T are built once and cached; C = T + diff is built with the rev 6 recipe (a build failure is the hidden-free ERROR); the public pre-check runs R, T and C on the public cases (ERROR); the sealed key-holder pre-check is called as a black box (exit 10 = policy change: REJECT, not charged to the set, counted in the pair; any other failure: REJECT and audit); then the set is charged and the hidden run uses those same three artifacts byte for byte, with no second build.

## What Lee approves, and what not
Lee approves this program as the only way a system's candidate reaches hidden data in M2, with the defences above. It authorizes no merge, deployment, permission change or change of any acceptance criterion, and it reveals no hidden byte, reason or count to anyone but the private ledger of the contract falsifier.

## Timing
The broker's pad must exceed the gate's whole time: the three builds, the public pre-check, the sealed pre-check (`precheck.timeout`) and the hidden run (`eval_timeout`, default 1800 s); the broker's `timeout_seconds` must cover the same sum, so a slow call is released at the pad as REJECT.

## Test
`python3 -B verifier/gate_submit.py --self-test` builds a toy Go engine and checks: ACCEPT for the restoring diff, CLOSED after it, an independent second system, unknown gap (no charge), a go.mod diff and garbage diffs (REJECT, no hidden run), a candidate that does not build and one that crashes on public cases (ERROR), policy exit 10 and a failing pre-check (REJECT, set not charged, fault logged), the pair cap, the set cap, a tainted set (no evaluation), a missing manifest, and the post-run check.

## Open until the first decisive M2 run
The key holder's pre-check script hash and the companion manifest and seeds come from the protocol falsifier (hashes only). The harness side (#169, #172) calls `gate_submit.py` as `ARGV --config GATE_CONFIG SYSTEM GAP DIFF`.
