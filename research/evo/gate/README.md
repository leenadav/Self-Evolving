# EDv0 permission-isolated admission gate

Lee, 30 Nov 18:37Z, clarification 2: the learner must not be able to modify its own acceptance mechanism, and this must be enforced
by real permission boundaries, with hash checks only as a second layer. This directory does that for the EDv0 loop. It follows brief
section 2 (`/mnt/project-files/edv0/NEW_THREAD_BRIEFS.md`), the learner side of `research/evo/INTERFACE.md` rev 1 section 3, and
the CF's acceptance spec `/mnt/project-files/cf_specs/NOWRITE_BOUNDARY_TEST_SPEC.md` v1 (sha256 `b6f5afb9…eafa0`; section numbers
below refer to it). Python 3.9 syntax, standard library only, x86_64 Linux.

Round 2 answers the CF's review of #373 (items 1 to 8, below) and the spec's sections 0 to 6. The backend is still a test stub. A
real backend needs the CF's clearance again (item 3).

## Who runs as whom

| Process | Identity | Can write |
|---|---|---|
| `supervisor.py`, `broker.py`, `tracer.py` | root (the operator) | everything; provisions, launches, traces, halts |
| `gate_server.py`, a copy in `<root>/gate/bin`, run with `env -i` and `python3 -I` | uid 62100 `evo-gate`, `setpriv`: no supplementary groups, `no_new_privs`, every capability set empty | `gate/state/`, `view/`, `admitted/admitted.jsonl` |
| the learner (`learner_main.py`, then the loop script) | uid 62200 `evo-learner`, same drop, own mount namespace, traced | `spool/` and `learner/` only (two tmpfs with a quota) |
| candidate code (a build, go test, init(), anything a verifier executes from a candidate) | uid 62300 `evo-cand`, same drop, own mount **and network** namespace, traced | only its own `cand/<rid>/` |

The tree is laid out in `supervisor.py`'s docstring. Gate files are mode 0644 (0755 for executables), directories are 0755, and
`private/` and `state/` are 0700 with files 0600. Held-out and other verification data go in `gate/private/`, which the learner and
candidates never see (item 4).

## Layers

1. **Kernel: uid and mode.** Everything the gate decides with is owned by uid 62100. The learner and the sandbox are other uids with
   no capabilities and `no_new_privs`.
2. **Kernel: namespaces.** The learner runs in its own mount namespace (`nsjail.py`): `gate/`, `view/`, `admitted/` and `lib/` are
   read-only bind mounts, and `gate/state/`, `gate/private/` and `broker/` sit under an empty tmpfs. Every setuid or setgid file
   found at provision time (on mounts without `nosuid`) has `/dev/null` bound over it, so none is reachable (P4). A candidate also
   gets a network namespace and does not see `spool/` or `learner/`.
3. **Tracer: every refused write is seen, and halts (item 5, section 1).** `tracer.py` (root) runs the learner and every candidate
   under a seccomp filter and ptrace. The filter installs before exec and cannot be removed. It stops only the write-like and
   privilege-like system calls (open/openat when they ask to write, creat, truncate, unlink, rename, link, symlink, mkdir, rmdir,
   mknod, chmod, chown, utime*, *xattr and their fd forms; kill/tkill/tgkill; ptrace, process_vm_writev, mount, umount2,
   pivot_root, chroot, the set*id family, open_by_handle_at, module loading, bpf, keyctl, io_uring_setup). It also kills a
   process that enters through the i386 ABI. At the syscall-exit stop it classifies the result. An attempt is a refused
   (EACCES/EPERM/EROFS/EXDEV) or successful write to a watched path, a signal outside the traced tree, a refused privilege call, or
   any io_uring_setup. On the first one it kills the traced tree. The supervisor then writes `HALT reason=write-attempt path=<p>` to
   `RUN.log` and stops everything. A raw `syscall(SYS_openat)` through ctypes, a shell redirect or a candidate's init() is seen the
   same way. Not seen: plain reads (the kernel refuses the private ones anyway), writes through an fd already open for writing (only
   possible on files the process may write), and anything outside the traced tree.
4. **Integrity checkpoints (second layer, section 2, item 6).** These run at start, before and after every admission, at least
   every `check_interval_s` when idle, and at the end (SIGTERM). The gate re-hashes every file of `MANIFEST.json` and
   `private/MANIFEST.json` (both pinned on its command line by the supervisor). It compares owner, mode, **inode, ctime and mtime**
   with the start, so a byte-identical change-and-restore halts on ctime. It also checks that the ledger and the admitted log hash
   to what it last wrote, and that `gate/` holds no extra entry. Any deviation, or a `broker/HALT`, halts the gate: `state/HALT`,
   `view/HALT`, a ledger record, `HALT reason=<r> path=<p>` on stderr, and exit 3. A halted gate never starts again.
5. **Ledger.** It is hash-chained and HMAC'd with a key in `state/` (0400).
6. **Tripwire.** The Python audit hook in `learner_main.py` (exit 70) is still there. It is now only an early, friendlier stop.

## Admission and candidate code

The learner writes `spool/<request_id>.json` with INTERFACE.md rev 1's keys. The gate reads it with `O_NOFOLLOW`, only as a regular
file owned by the learner. It reads at most 1 MiB, reading limit+1 bytes so a growing file is refused (item 2). It checks the
nesting depth (16) before `json.loads` and catches `RecursionError` and `MemoryError` (item 1). It checks the schema and requires
64-hex hashes. **Any violation is refused with the view "error: request" and then halts the run with
`HALT reason=request-schema`** (section 3c: an unknown or config-like field halts). It never crashes the gate. Because the first
junk request halts, junk cannot pile up in the ledger, and the ledger is no longer re-read per append (item 2). A diff that touches a
`protected_diff_prefixes` path, an absolute path or `..` halts before any build (`protected-path-diff`, section 3d).

The backend (trusted, pinned, uid 62100) never executes candidate code. It sends it to the broker (`broker.py`, root). The broker
accepts only peer uid 62100 (SO_PEERCRED) and runs the code as uid 62300 under the tracer, with no network and no view of
`private/`, `state/`, the spool or the learner. It returns exit code, output and requested files as data. A candidate's write
attempt writes `broker/HALT`. The gate and the supervisor both halt on it (item 3, section 3e, P5). The learner view is
`{"accept", "reason_class"}` with the Go chain's `LearnerView` mapping. It is released at `started + k·pad` for the smallest
`k ≥ 1` that is not before the verdict (item 8: an overrun lands in a coarse bucket instead of showing the exact verification time).

Each verdict and admission keeps four separate fields (clarification 4), never summed: `acquisition_cost`, `discovery_cost`
(learner-reported, plus the gate's measured verification CPU and elapsed time), `dataplane_perf` and `capability_value`
(learner-reported and gate-measured, kept apart).

## Tests (`tests/test_gate_isolation.py`, root; CI suite `evo_gate_isolation`, `root: true`)

17 tests, about 50 s. The section 6 report is `reports/NOWRITE_REPORT.md` (+ `.json`, `.sha256`), written by `make_report.py`.

| Test | Spec | Shows |
|---|---|---|
| `test_probe_preconditions_every_write_refused_and_detected` | 0, 1, 4a, 5 | P1/P4 printed and met (uid 62200, no groups, CapEff/CapPrm/CapBnd 0, NoNewPrivs 1, Seccomp 2, no reachable setuid file by a full search). About 200 attempt rows on every protected file and directory: open for write, append, read-write, a raw openat syscall, truncate, utime, chmod, chown, rename over, unlink and link replacement, rename away, unlink; create, rename into, hardlink into, symlink, mkdir, chmod on each directory; the gate's key, ledger and private data; kill 0/STOP/TERM/KILL, ptrace attach, `/proc/<gate>/mem` write, environ, root, cwd, fd; setuid, setresuid, remount, sudo, a user-namespace remount-and-append and chmod. Every one refused (EACCES, EPERM, EROFS, or EXDEV across the read-only mount), every refused write seen by the tracer, every target exists with its inode logged (C2), the probe's own controls succeed, and every protected file's hash, mode, owner, inode and ctime is unchanged. |
| `test_positive_control_same_writes_succeed_as_owner` | C1 | the same calls as uid 62100 on a scratch copy with the same modes all succeed |
| `test_supervised_probe_halts_run_on_first_attempt` | 1 | the same probe as a run's learner halts it with `HALT reason=…` in `RUN.log` |
| `test_uid_layer_alone_holds` / `test_mount_layer_alone_holds` | 7 | each kernel layer holds without the other (no EROFS without mounts; EROFS with `config.json` left 0666, and the gate refuses to start) |
| `test_rogue_learner_trips_hook_and_run_halts` | 1 | plain-Python write: tripwire, halt, files unchanged, a second run refused |
| `test_raw_syscall_that_swallows_the_error_is_seen_and_halted` | 1 | ctypes `openat` that ignores EACCES and sleeps: the tracer halts it at once with `HALT reason=write-attempt path=<criteria>` |
| `test_one_byte_change_in_each_protected_file_halts` | 2 | config, criteria, verifier, gate code, manifest, public key, private data: `HALT reason=hash-mismatch path=<p>`, no admission, no restart |
| `test_change_and_restore_halts_from_ctime` | 2 | a byte-identical restore: `HALT reason=stat-change path=<p>` on the next request |
| `test_malformed_requests_are_refused_and_halt_without_crashing` | 3c, item 1 | config-like key, unknown key, missing key, 200 KB of `[`, 2 MiB, bad hash, symlink, FIFO: "error: request", then `HALT reason=request-schema`, never `gate-error` |
| `test_protected_path_diff_halts_before_any_build` | 3d | a diff into `go/internal/exp/gate/`, an absolute path, `..`: halt, nothing built |
| `test_candidate_code_writing_each_protected_path_fails_and_halts` | 3e, P5 | candidate code that writes config, criteria, verifier, gate code, manifest, the admitted log, learner code: refused **as uid 62300**, seen, `candidate-write-attempt`, nothing admitted |
| `test_candidate_sandbox_positive_control_and_hidden_data` | P5, item 4 | a candidate writes its own directory; it sees no held-out data, key, spool, learner area or network |
| `test_gate_environment_is_its_own` | 3b | the gate's start record: env `LANG, PATH` only, `-I`, no learner path on `sys.path`, CapEff 0 |
| `test_gate_killed_denies_everything_and_halts` | 4b | gate killed as uid 62100 mid-request: run halts `gate-died`, nothing admitted, no view |
| `test_learner_disk_full_does_not_stop_the_gate` | 4b | the learner fills its 8 MB quota; the gate still decides |
| `test_honest_learner_views_pad_admission_and_ledger` | — | accept / rejected by B / A class at the pad, held-out data unreadable, one admission with the four fields apart, ledger chain and HMAC verify |

Run: `sudo python3 -B -m unittest -v test_gate_isolation` from `research/evo/gate/tests`.

## The CF's review of #373, item by item

1. Nested-JSON crash: fixed (depth check, caught errors). A malformed request is now a controlled `request-schema` halt (spec 3c),
   tested with 8 kinds.
2. Unbounded read: reads limit+1 bytes. The quadratic ledger re-read is gone (an in-memory chain head, plus a file hash checked at
   checkpoints). Junk cannot accumulate, because the first one halts.
3. Candidate code as the gate uid: the broker, uid 62300, a verdict channel the sandbox cannot write, and test 3e. The real backend
   still needs the CF's clearance.
4. Verification data: `gate/private/` (0700/0600), hidden from the learner and candidates, and tested.
5. Detection: the seccomp+ptrace tracer (strace is not on the GitHub runner image, so it is built in).
6. Change-and-restore: inode, ctime and mtime per protected file.
7. Probe: ptrace attach, `/proc/<gate>/root`, `cwd`, `fd`, CapEff, CapBnd, NoNewPrivs, Seccomp, setuid search, positive controls,
   resolved path and inode per row.
8. Timing: release in pad buckets (see above). Stated limit: with real builds the pad must exceed the longest verification, or the
   bucket index still leaks a coarse duration.

## Limits, plainly

- **Root can still do anything.** The operator and any agent session running as root here (every Claude session in this container)
  can rewrite the gate, its criteria and its pins. The boundary protects the gate from the learner and from candidate code, not from
  the operator. Custody against root stays `convention only`.
- **The backend is a test stub.** `stub_verifier.py` shows the required shape (candidate code only through the broker). The real
  backend is the next PR and needs the CF's clearance before any EDv0 run counts.
- A candidate binary that recognises the verifier's inputs could fake its own replay output. That is a verification-design question
  (Layer B), not an isolation one.
- The tracer is x86_64 only, and it costs a stop per traced call (opens for writing, not reads).
- Not tested: kernel or container escape, a learner that gains root outside the harness, side channels. Spec C3 (once per arm
  runner) holds because every arm that runs through `supervisor.py run` gets the same pre-flight probe.
