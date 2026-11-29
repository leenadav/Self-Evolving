# Verifier v5 amendment, mode K (knockout and history targets): for Lee's signature

ESTIMATED, empirical; no contract check applied. Custody: convention only. Status: READY FOR SIGNATURE. Nothing here is in force
until Lee signs the sha256 sidecar `AMENDMENT_V5_K_MODE.sha256` (Ed25519, offline Tier-0 key) and the signature is merged beside it. It is needed by M2 only (PREREG_M1_M2_OUTPUT_AND_SCOPE §5.1,
plan CF-16). It changes no existing mode: with VERIFIER_MODE unset, v5 is bit-for-bit what is frozen (18cc6add...).

## Why
v5 labels companion units with the pinned NTP oracle. A G-KO or G-HIST target has no such oracle: the right answer is
the unmodified D0 (or the newer commit). v5 also assumes the anchor and the label source are the same program.

## Definitions
- T: the received tree's engine binary (the knocked-out D0, or the older commit). R: the reference engine (D0, or the
  newer commit). C: T with the candidate diff applied. U: the companion units (flows and datagrams), generated from the
  public generator with a fresh seed that exists only after this amendment and the pipeline hash are frozen.
- Labels: for each u in U, R(u) and T(u), both computed at verification time. Flipped set F = {u : R(u) != T(u)}.

## Accept rule (mode K), all must hold
1. Retention against T: on U minus F, C(u) = T(u) for at least 0.995 of units identified by T, and no wrong relabel.
2. Gain against R: on F, C(u) = R(u) for at least one unit (v5's own gain rule: target_gain >= 1), and no unit of F is
   answered with a family that differs from R(u) (a wrong gain is a wrong relabel).
3. No new identification: a unit that R does not identify and T does not identify stays unidentified.
4. Resources (A8): peak RSS at most 1.10x and CPU at most 1.25x of T, measured as v5 does.
5. Crash or timeout on any list: REJECT. Exit codes 0, 1, 2 as v5.
Neutral units (valid but not decided by R) follow v5's `neutral_new` rule only if R declares them neutral; K defines none.

## Not changed
Verifier v5 code path, A1(c) floor, A8 thresholds, the exit codes and the sensitivity run. Mode K is a separate entry
point that imports v5's comparison; a mutation control (planted defects of every class) must show K rejects them all
before the amendment takes effect.

## Query ledger (decision for the plan author)
The ledger is per query, accepted or rejected: at most 100 queries per hidden set, per-query delta 5e-4 (ACCEPTANCE_CRITERIA_v1_1 A6).
A cap of 20 submissions per gap per system fits only if one set serves at most 5 submitters. So sets are allocated on
demand: a set is retired at 100 queries, never reused after retirement. Systems and seeds sharing a set draw down the
same ledger. The cost is generator runs, not a change of the 20.

## Open for signature (Lee)
(a) Adopt mode K as written. (b) The sensitivity control above is the entry condition. (c) The hidden companion for each
set is built after the freeze, with a seed and salt that no builder sees.

## Mutation control, logic level (2026-11-29)
`verifier/mode_k_compare.py --self-test`: 13 planted classes, 40 seeded worlds each (4,000 units, 120 flipped). 10 defect classes
rejected 40/40 (no gain, retention loss above the floor, wrong relabel, new identification, wrong gain, wrong answer
elsewhere, identify-everything, the received tree unchanged, changed unit set, flipped units dropped); 3 benign classes
accepted 40/40 (full restoration, partial gain, loss under the floor). This tests the accept rule on answer maps. It does not
test the binary path (build, crash, timeout, A8 resources), which reuses v5's code and still needs a control on a disposable
knockout of D0 that is not one of the keys. That run is the remaining entry condition.

## Mutation control, binary path (2026-11-29)
Disposable control target, not a key: D0 (anchor 64606189...) with the TFTP transfer mode "mail" removed from the request validator
(`go/internal/protocols/framed/datagram_wire.go`, `tftpDatagram`), built as T. Cases: the 7,474 public cases plus 600 generated
TFTP requests (8,074 units; 151 flip between D0 and T, none of them in the public set). `verifier/verify_k_binary.py R T C CASES`
runs the three binaries, compares with `mode_k_compare.py`, and applies crash, timeout (120 s), RSS (1.10x) and CPU (1.25x) checks as v5.
Candidates are built from T by `verifier/k_control/build_cands.py` and `build_big.py`.

| Candidate (planted) | Expected | Result |
|---|---|---|
| restore "mail" (= D0) | ACCEPT | ACCEPT (gain 151/151, RSS 1.025, CPU 1.036) |
| restore plus a comment | ACCEPT | ACCEPT |
| restore, NTP datagrams dropped (7 of 2,685 lost, 0.26%) | ACCEPT (inside the 0.995 floor, as v5) | ACCEPT |
| T itself (no gain) | REJECT | REJECT: no gain |
| restore plus accept "binary" (new identification) | REJECT | REJECT: new_identification=69 |
| restore but family "tftp2" on the gain (wrong gain) | REJECT | REJECT: wrong_gain=151 |
| restore, OACK relabelled (wrong relabel) | REJECT | REJECT: wrong_relabel=2 |
| restore, "octet" requests dropped (147 lost) | REJECT | REJECT: retention 0.9453 |
| restore, panic on "mail" | REJECT | REJECT: crashed |
| restore, endless loop on "mail" | REJECT | REJECT: timeout |
| restore, CPU burn per TFTP call | REJECT | REJECT: CPU ratio 5.451 |
| restore, 400 MB ballast | REJECT | REJECT: RSS ratio 5.527 |

12 of 12 as expected. The first loss class I planted (7 units) sat inside the floor and was accepted; the control is written to say so
rather than hide it. The control is on one engine family and one knockout. It shows the mode-K path rejects each defect class; it is
not evidence about hidden-companion generation for D0-labelled units, which is built only after the freeze.
