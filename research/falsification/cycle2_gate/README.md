# Cycle 2 falsifier gate (IKEv2 notify arm), frozen by hash

ESTIMATED, empirical; no contract check applied. Custody: convention only. Engine D0 = frozen v2 build 352b00c.

## Command (what the #104 broker's `check` verb runs)

    FGATE_HOME=<dir with gate_home contents> python3 falsifier_gate.py check CANDIDATE_FILE

Last stdout line is JSON `{"stage","pass","failure",...}`; exit 0 pass, 1 fail, 2 gate error. About 2 to 3 s per check.
`FGATE_GOBIN` points at the Go 1.27.4 toolchain (offline; `GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=vendor`).

## Disclosed deviation (PI ruling D-080)

1. The S4 pass bit is "advance": the candidate accepts the first notify D0 rejects on at least one S_learn first-failure
   datagram, computed by an independent Python oracle (`d0_notify_ok`, `first_rejected`, `arm_accepts` in `falsifier_gate.py`),
   because the engine reason string is identical at every notify. Both the pass bit and the oracle are frozen by the hash of
   `falsifier_gate.py` below.
2. It is the primary metric for the arm comparison only. It replaces no acceptance criterion; no candidate is called identifying
   or accepted on "advance"; the S7/D0 path is unchanged (S7 cap 0).
3. A one-arm space cannot identify strongSwan INIT (request needs 16430, 16431 and 16406; response needs 16430, 16431 and 16418),
   so Δ is empty for all 2,613 candidates. Cycle-2 arm results measure search efficiency toward the first failure, not repair.
4. S_learn is the 121 open strongSwan batch-2 sessions only (80 port-500 datagrams, all r280 first failures at type 16430). libreswan stays unseen.
5. The contract falsifier reviews the deviation before any arm runs.

## What the gate does

S0 exact space membership; S1 generator emits exactly one `case` line before `default:` into a copy of the D0 snapshot and builds;
S2 disjointness from existing arms by evaluation (type 0..65535, direction, data length 0..1100); S3 monotone differential on the
6,176-case corpus (anchor-case change fails) plus a converse check on 21 bases; S4 advance; S5 reason ledger (counts); S6 attestation (convention only).
Body semantics: none = data length 0; fixed:n = n; max:n = 0..n; list:w = a nonzero multiple of w.

## Finding for the report

Of the 39 type-16430 candidates exactly 5 pass: response side with body none, max:16, max:64, max:256, max:1024. Any request-side
or `both` 16430 candidate fails S3, because the public anchor `datagram/ikev2-10-init-notify-other/hint` (a request with a
16430 notify) would change (an anchor change needs a Lee-signed Δ). So 5 of 2,613 candidates pass; a uniformly random order without replacement needs (2,613+1)/(5+1), about 436 checks to the first pass in expectation, inside the 2,613 cap.

## Seeds

12 seeds, the same list for arms 0, K and P: `int(sha256("cycle2-ikev2-notify-seeds-v1/<i>")[:8], 16)`, i = 0..11:
1154526246, 4216554498, 4022639358, 3169416380, 2618692209, 4180210818, 2238203648, 3760461062, 3667925492, 1801975641, 2029231349, 4286350440.

## Pins

See `pins.json` (sha256 of the space, D0 binary, ikev2.go snapshot, corpora, D0 results, S_learn manifest). The data files are
derived from open data only and are provided to the operator by the falsifier; they are not committed.
