# Gate defences against group testing (math lane, M05 Prop 5; M03 Thm 5): status of the frozen gate

ESTIMATED, empirical; no contract check applied. Custody: convention only. Review of PR #142 relay, 2026-11-29. No existing gate, floor or criterion is changed.

| Defence | State | How |
|---|---|---|
| (a) exactly one bit | Enforced for M2 by the operator wrapper | `verifier/gate_bit.py` prints one word (ACCEPT, REJECT, ERROR, CLOSED, CAP); reasons, counts and ratios go only to the private ledger. A fixed pad (`PAD_SECONDS`) hides run time. v5 and mode K themselves still print counts for my own use; they are not exposed to the protocol falsifier or any system. |
| (b) stop at the first accept per (gap, system) | Enforced | the ledger closes (set, gap, system) at the first ACCEPT, so one system accepting does not close the gap for another; later queries return CLOSED and are not charged |
| (c) cap per hidden set well below k | Enforced | at most 100 queries per set (hidden set holds at least 5,300 units), charged before the run so a crash counts; a set is never reused after the cap; prereg §5.3 allocates a set to at most 5 submitters |
| (d) disjointness companion vs constructor data, seeds fixed first | NOT YET IMPLEMENTED | to do when the mode-K companion is built: sha256 of every companion unit payload against the interface inputs, the spec corpus and any active-query trace, 0 overlaps required, recorded; the seed is created after the freeze and its hash committed before the run |

Positive control (`verifier/k_control/group_testing_control.py`): toy zero-failure gate, 4,096 points, 64 hidden. Uncapped adaptive splitting recovers 64 of 64
in 809 queries (ideal 384); with a cap of 100 it recovers 9 of 64, with a cap of 20 it recovers 1. The real gate's cap of 100 bits against a set of at least
5,300 units is far below k log2(M/k).

Residuals: the pad hides timing only if it exceeds the slowest honest run; ERROR is a fourth outcome and costs a query; a gate-operator mistake that prints a reason leaks bits (the wrapper makes this structural, not a promise). M4 (meta-gate in separate custody, edits frozen before the batch is drawn,
fresh batches, task-count floor of about 30 per tested edit) is for the M4 review.

## ERROR rule (math lane M03 Thm 5, prereg rev 5)
ERROR may come only from checks that never touch hidden data and run before any hidden evaluation: `gate_bit.py` first runs R, T and the candidate on a PUBLIC cases file
and answers ERROR if any of them fails or the candidate's output does not parse. After that, whatever happens on the hidden evaluation (crash, timeout, unparsable or incomplete
output, resource failure, even a verifier exception) is REJECT, so the answer before the first accept is one bit. CLOSED and CAP are functions of the ledger count only.
The approved, hashed scripts (`verify_k_binary.py`, `mode_k_compare.py`) are unchanged, so no new amendment is needed: the rule lives in the unhashed operator wrapper.
Control on the disposable TFTP knockout: restore ACCEPT; unchanged tree REJECT; crash only on hidden cases REJECT (it passes the public pre-check); garbage output on the public
cases ERROR; garbage output only on the hidden cases REJECT.

## Custody of the operator wrapper
`GATE_OPERATOR_V1.sha256` lists the hashes of `verifier/gate_bit.py`, this file, and the two approved scripts. It is a PROPOSAL for Lee's single approval before the first decisive M2 run.
It is revision 1 and is incomplete: defence (d), the disjointness check, is not yet written. Adding it is a new revision with a new sidecar and a new approval; nothing here is in force until approved.
