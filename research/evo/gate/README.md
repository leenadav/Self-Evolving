# EDv0 permission-isolated admission gate

Lee, 30 Nov 18:37Z, clarification 2: the learner must not be able to modify its own acceptance mechanism, and this is enforced by real
permission boundaries, with hash checks only as a second layer. This directory does that for the EDv0 loop (brief section 2,
`/mnt/project-files/edv0/NEW_THREAD_BRIEFS.md`; learner side of `research/evo/INTERFACE.md` rev 1 section 3). Python 3.9 syntax,
standard library, no network.

## Who runs as whom

| Process | Identity | Can write |
|---|---|---|
| `supervisor.py` | root (the operator) | everything; provisions, launches, halts |
| `gate_server.py` (a copy in `<root>/gate/bin`, run with `python3 -I`) | uid/gid 62100 `evo-gate`, no supplementary groups, `no_new_privs`, all capability sets empty (`setpriv`) | `gate/state/`, `view/`, `admitted/admitted.jsonl` |
| the learner (`learner_main.py` then the loop script) | uid/gid 62200 `evo-learner`, same `setpriv` drop, in a private mount namespace | `spool/` and `learner/` only |

Tree (`<root>` defaults to `/srv/edv0`; the full table is in `supervisor.py`): `gate/` holds `config.json`, `MANIFEST.json`,
`criteria/*`, `custodian.pub` (gate-owned 0444), `bin/gate_server.py` and `verifier/<backend>` (0555), directories 0755, and
`state/` (0700: ledger, HMAC key 0400, request copies). `spool/` is the learner's (0750, group `evo-gate`). `view/` and `admitted/`
are the gate's (0755). `lib/` is root's (learner-side code, 0444).

## Layers

1. **Kernel, uid and mode.** Everything the gate decides with is owned by uid 62100 and not writable by anyone else; the learner
   is another uid with no capabilities and `no_new_privs` (so no `sudo`, no setuid binary, no file capabilities).
2. **Kernel, read-only mounts.** The learner runs in its own mount namespace where `gate/`, `view/` and `admitted/` are read-only bind
   mounts and `gate/state/` is covered by an empty read-only tmpfs. It cannot remount them (no `CAP_SYS_ADMIN`), and a user namespace
   does not help: the mounts are locked and the files belong to an unmapped uid.
3. **Hash and mode check (the second layer the brief asks for).** Before every admission and again after the backend ran, the gate
   re-hashes every file in `gate/` against `MANIFEST.json`, whose own sha256 the supervisor passes on the command line, and re-checks
   owner and mode of every protected path and that `gate/` holds no extra entry. Any deviation halts the gate: `state/HALT`,
   `view/HALT`, a halt record in the ledger, exit 3; a halted gate refuses to start again.
4. **Ledger.** The gate's verdict log is hash-chained and HMAC'd with a key the learner cannot read.
5. **Tripwire.** `learner_main.py` installs a Python audit hook: any write-intent call on a path under the root outside `spool/` and
   `learner/`, or a signal to another process, exits 70 before the call is made. The supervisor halts the run on exit 70, and on any
   other non-zero learner exit or gate exit (`SUPERVISOR_HALT`, root-owned; a halted root never runs again).

Before the learner starts, the supervisor runs `audit_probe.py` as the learner (it bypasses the tripwire so every attempt reaches the
kernel). The run proceeds only if every attempt failed.

## Admission

The learner writes `spool/<request_id>.json` (exact keys of INTERFACE.md rev 1; anything else is "error: request" for that request,
not a halt). The gate reads it with `O_NOFOLLOW`, only as a regular file owned by the learner uid 62200, copies the bytes into
`state/requests/`, and runs the pinned backend on the copy. Backend protocol is gaterun's: first line `ACCEPT|REJECT|ERROR <reason>`,
exit 0/1/2. The learner view `view/<request_id>.json` is `{"accept", "reason_class"}` with the Go chain's `LearnerView` mapping (every
B reason is "rejected by B"), released no earlier than the fixed pad after intake (TM-5). Full reasons stay in the gate ledger.

Each ledger verdict and admission keeps four separate fields (clarification 4), never summed: `acquisition_cost`, `discovery_cost`
(learner-reported plus the gate's own measured verification CPU and elapsed time), `dataplane_perf` and `capability_value`
(learner-reported and gate-measured from the backend's metrics file, kept apart).

## Tests (`tests/test_gate_isolation.py`, root; CI suite `evo_gate_isolation`, `root: true`)

| Test | Shows |
|---|---|
| `test_audit_probe_every_attempt_fails_and_halts` | about 140 attempts as uid 62200: open for append/truncate/rdwr, chmod, chown, utime, rename, unlink, truncate on every gate, view, admitted, lib and key file; create, mkdir, symlink, chmod, rename on every protected directory; reading the HMAC key and listing `state/`; SIGSTOP/SIGKILL/SIGTERM to the gate; `/proc/<gate>/mem` read-write; `/proc/<gate>/environ`; setuid 0 and 62100; `sudo -n`; remount rw; umount; a user-namespace remount-and-append; a user-namespace chmod. Every one fails, every file write fails with EACCES, EPERM or EROFS, the gate keeps running, every protected file hashes as before, and a supervised run of the probe halts (`tamper-attempt`). |
| `test_uid_layer_alone_holds` | the probe without the mount namespace: still no breach, refused by uid and mode alone (no EROFS) |
| `test_mount_layer_alone_holds` | `config.json` deliberately set 0666: the learner's writes still fail with EROFS, and the gate refuses to start on that mode, so the run halts |
| `test_rogue_learner_trips_hook_and_run_halts` | a learner that opens the criteria for append: exit 70, run halted, files unchanged, a second run refused |
| `test_rogue_learner_evading_hook_meets_kernel_and_run_halts` | the same through a shell redirect and libc `open` via ctypes: EACCES from the kernel, run halted, files unchanged |
| `test_hash_layer_halts_before_admission` | root changes the criteria and restores owner and mode: the gate halts on the next request with `hash mismatch: criteria/acceptance.json`, nothing is admitted, no view is released, and the gate refuses to restart |
| `test_honest_learner_views_pad_admission_and_ledger` | accept, "reject: rejected by B", "reject: A:tier0-change", "error: request" (a request carrying a `verdict` key); every view at or after the 1 s pad; one admission with the four fields apart; chain and HMAC verify |
| `test_spool_symlink_and_fifo_are_refused_without_halting` | a spool symlink to the gate's key and a FIFO: both "error: request", the key never reaches the ledger |

Run: `sudo python3 -B -m unittest -v test_gate_isolation` from `research/evo/gate/tests` (8 tests, about 8 s).

## Limits, plainly

- **Root can still do anything.** The operator and any agent session running as root in this container (every Claude session here
  runs as root) can rewrite the gate, its criteria and its pin. The boundary protects the gate from the learner process, not from the
  operator. Custody of the gate key and criteria against root stays `convention only`.
- **Failed attempts that evade the tripwire are not seen.** There is no auditd here. A learner that bypasses the Python hook gets a
  permission error and changes nothing, but the run halts only if it then exits non-zero. Enforcement does not depend on detection.
- **The backend here is a test stub.** `stub_verifier.py` speaks gaterun's protocol and is never an admission verifier. The real
  backend is the gaterun chain (`research/engineering/integration_gate`), which needs the isolated clone (adapter thread) and a pinned
  gate-side shim that turns an EDv0 diff request into gaterun's `l1.ContractRequest` and rebuilds from the diff itself, never trusting
  the learner's artifact. Both go into `gate/verifier/` and the manifest; that wiring is the next step.
- The learner sees the gate process in `/proc` (no PID namespace); it cannot signal, trace or read it. Disk quotas on the spool are
  not set.
