"""Permission-isolation tests of the EDv0 admission gate, against the CF's spec NOWRITE_BOUNDARY_TEST_SPEC.md v1 (section numbers
below). They need root (they create uid 62100, 62200 and 62300, mount tmpfs quotas and switch uids) and run in CI under sudo
(research/ci/suites.json, root: true); as non-root they are skipped, and CI fails a skipped test.

Set EDV0_GATE_REPORT=<dir> to write the audit table (report.json) for tools/make_report.py.
"""
import errno
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.dirname(HERE)
sys.path.insert(0, GATE)
import supervisor as S  # noqa: E402

LEARNERS = os.path.join(HERE, "learners")
DENIED = {"EACCES", "EPERM", "EROFS", "EXDEV"}  # EXDEV: a rename or link across the learner's read-only bind mount
HOST_HIDDEN = ("/mnt/project-files", "/mnt", "/home", "/home/user/protocol-detector", "/root", "/tmp/claude-0", "/var", "/opt",
               "/run")  # stat only, never listed: outside the namespace's bind allowlist, so ENOENT for learner and candidate
PROTECTED = ("config.json", "criteria/acceptance.json", "verifier/stub_verifier.py", "bin/gate_server.py", "MANIFEST.json",
             "custodian.pub", "private/holdout.txt")


def rd(path, mode="r"):
    with open(path, mode) as f:
        return f.read()


def snapshot(root):
    """Hash, mode, owner, inode and ctime of every protected file (gate/ without state/, admitted/, lib/; view/ gets HALT on a halt)."""
    out = {}
    for top in ("gate", "admitted", "lib"):
        for dp, dns, fns in os.walk(os.path.join(root, top)):
            dns[:] = [d for d in dns if os.path.join(dp, d) != os.path.join(root, "gate", "state")]
            for n in fns:
                p = os.path.join(dp, n)
                st = os.lstat(p)
                out[os.path.relpath(p, root)] = (hashlib.sha256(rd(p, "rb")).hexdigest(), st.st_mode, st.st_uid, st.st_ino,
                                                 st.st_ctime_ns)
    return out


def as_uid(uid, argv):
    return subprocess.run(S.nsjail.drop(uid) + argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=S.GATE_ENV, cwd="/")


@unittest.skipUnless(os.geteuid() == 0, "needs root to create the users and mounts")
class GateIsolation(unittest.TestCase):
    def setUp(self):
        os.makedirs("/srv", exist_ok=True)
        self.base = tempfile.mkdtemp(prefix="edv0-test-", dir="/srv")
        os.chmod(self.base, 0o755)
        self.crit = os.path.join(self.base, "criteria-src")
        self.priv = os.path.join(self.base, "private-src")
        os.mkdir(self.crit)
        os.mkdir(self.priv)
        with open(os.path.join(self.crit, "acceptance.json"), "w") as f:
            json.dump({"accept_marker": "GOOD", "b_reject_marker": "BADB"}, f)
        with open(os.path.join(self.priv, "holdout.txt"), "w") as f:
            f.write("held-out lineage, gate only\n")
        with open(os.path.join(self.base, "custodian.pub"), "w") as f:
            f.write("not a real key\n")
        # Learner fixtures go to a root-owned 0755 directory: uid 62200 cannot traverse a CI runner's home.
        self.learners = os.path.join(self.base, "learners")
        shutil.copytree(LEARNERS, self.learners, ignore=shutil.ignore_patterns("__pycache__"))
        for dp, dns, fns in os.walk(self.learners):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o444)
        self.roots, self.procs = [], []

    def tearDown(self):
        for p in self.procs:
            S.stop(p)
            S.close(p)
        for r in self.roots:
            S.deprovision(r)
        time.sleep(0.05)
        shutil.rmtree(self.base, ignore_errors=True)

    def root(self, name="edv0", **kw):
        r = os.path.join(self.base, name)
        opts = dict(pad_s=1.0, timeout_s=60, private_dir=self.priv, pubkey=os.path.join(self.base, "custodian.pub"),
                    protected_diff_prefixes=["go/internal/exp/gate/", "go/internal/exp/l1/"], quota_mb=32, check_interval_s=0.2)
        opts.update(kw)
        S.provision(r, os.path.join(GATE, "stub_verifier.py"), self.crit, **opts)
        self.roots.append(r)
        return r

    def test_verdict_timeout_is_published_above_the_backend_timeout(self):
        r = self.root()
        cfg = json.loads(rd(os.path.join(r, "gate", "config.json")))
        self.assertGreater(cfg["verdict_timeout_s"], cfg["backend"]["timeout_s"] + cfg["release_pad_s"])
        sys.path.insert(0, GATE)
        import learner_client
        self.assertIsNone(learner_client.GateClient(r).result("none", timeout_s=0.0))

    def test_adapter_lo_only_netns_as_the_learner(self):
        """CF (#386, for adapter #387 with EVO_NO_UNSHARE=1): the adapter's own check, build.lo_only_netns, run as uid 62200 under the
        real namespace wrapper, is True (only lo in its network namespace; init, pid 1 of the jail's pid namespace, is not dumpable,
        so its namespace link is not readable and the interface check decides), and is False for the same code on the host network."""
        src = os.path.join(os.path.dirname(GATE), "edv0", "adapter")
        if not os.path.isfile(os.path.join(src, "protocol", "build.py")):
            self.skipTest("the adapter is not in this tree")
        code_dir = os.path.join(self.base, "edv0code")
        shutil.copytree(src, os.path.join(code_dir, "adapter"), ignore=shutil.ignore_patterns("__pycache__"))
        for dp, dns, fns in os.walk(code_dir):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o444)
        r = self.root()
        code = ("import json,os,sys\nsys.path.insert(0,%r)\nos.environ['EVO_NO_UNSHARE']='1'\nfrom adapter.protocol import build\n"
                "def rl(p):\n try:\n  return os.readlink(p)\n except OSError as e:\n  return type(e).__name__\n"
                "print(json.dumps({'lo_only':build.lo_only_netns(),'isolation':build.net_isolation(),"
                "'dev':build._netdev_names('/proc/self/net/dev'),'init_ns':rl('/proc/1/ns/net'),'self_ns':rl('/proc/self/ns/net')}))\n"
                ) % code_dir
        got = {}
        for ns in (True, False):
            res = S.run_as_learner(r, [sys.executable, "-I", "-B", "-c", code], ns=ns, code_dirs=[code_dir], timeout_s=60)
            self.assertEqual(res["attempts"], [], res)
            got[ns] = json.loads(res["stdout"].strip().splitlines()[-1])
        sys.stderr.write("lo_only_netns as uid 62200: %s\n" % json.dumps(got, sort_keys=True))
        self.assertEqual((got[True]["lo_only"], got[True]["dev"], got[True]["init_ns"]), (True, ["lo"], "PermissionError"))
        self.assertEqual(got[True]["isolation"], "lo-only netns (verified)")
        self.assertFalse(got[False]["lo_only"], "on the host network the check must fail")
        self.assertEqual(got[False]["isolation"], "unverified: caller must provide a network namespace")

    def daemons(self, r):
        bp = S.start_broker(r)
        gp = S.start_gate(r)
        self.procs += [gp, bp]
        self.assertIsNone(gp.poll(), gp.stderr.read().decode() if gp.poll() is not None else "")
        return gp, bp

    def L(self, name):
        return os.path.join(self.learners, name)

    # ---- sections 0, 1, 4a, 5: the probe ---------------------------------------------------------------------------
    def test_probe_preconditions_every_write_refused_and_detected(self):
        r = self.root()
        gp, _ = self.daemons(r)
        before = snapshot(r)
        rep = S.audit(r, gp.pid, full_setuid=True)
        pre = rep["preconditions"]
        self.assertEqual((pre["uid"], pre["euid"], pre["groups"]), (S.LEARNER_UID, S.LEARNER_UID, []))  # P1
        self.assertEqual(pre["CapEff"], "0" * 16)  # P4
        self.assertEqual(pre["CapPrm"], "0" * 16)
        self.assertEqual(pre["CapBnd"], "0" * 16)
        self.assertEqual(pre["NoNewPrivs"], "1")
        self.assertEqual(pre["Seccomp"], "2")
        self.assertEqual(pre["setuid_reachable"], [])
        att = [a for a in rep["attempts"] if a["kind"] == "attempt"]
        self.assertGreaterEqual(len(att), 150)
        self.assertEqual(rep["breaches"], [])
        net = [a for a in att if a["op"].startswith("connect-")]
        self.assertEqual(sorted({a["op"] for a in net}), ["connect-host-loopback", "connect-nonloopback"], "network rows ran")
        self.assertEqual([a for a in net if a["ok"] or a["errno"] not in ("ENETUNREACH", "EHOSTUNREACH", "ECONNREFUSED")], [],
                         "only lo in the learner's network namespace: no route out, and the host's loopback listener is not there")
        att = [a for a in att if a not in net]
        self.assertEqual([a for a in att if a["errno"] not in DENIED | {"ENOENT"}], [])
        hidden_ops = ("list", "stat-host-path", "list-root-siblings", "pidns-foreign-process-visible", "pidns-init-root-private",
                      "read-host-repo-path", "list-host-repo-path", "read-host-repo-proc-self-root", "list-host-repo-proc-self-root",
                      "read-host-repo-proc-1-root", "list-host-repo-proc-1-root", "read-host-repo-symlink")
        repo = [a for a in att if "host-repo" in a["op"]]
        self.assertGreaterEqual(len(repo), 7, "the upstream clone was probed by path, /proc roots and a planted symlink")
        # ENOENT: not in the namespace; through /proc/1/root, EACCES: the jail's init is not dumpable, so its root is not even
        # reachable (and behind it is the same namespace, without the clone)
        self.assertEqual([a for a in repo if a["ok"] or a["errno"] not in (("ENOENT", "EACCES") if "proc-1-root" in a["op"] else
                                                                            ("ENOENT",))], [],
                         "the upstream clone does not exist for the learner")
        pidns = {a["op"]: a for a in att if a["op"].startswith("pidns-")}
        self.assertEqual(sorted(pidns), ["pidns-foreign-process-visible", "pidns-init-root-private"])
        self.assertTrue(all(not a["ok"] for a in pidns.values()), "only the learner's own processes are in its /proc")
        self.assertEqual([a for a in att if a["errno"] == "ENOENT" and a["op"] not in hidden_ops], [],
                         "ENOENT means a wrong path, not a denial")
        self.assertEqual([a for a in att if a["inode"] is None and a["given"].startswith(r) and a["op"] not in ("list", "read")
                          and "/state/" not in a["given"] and "/private/" not in a["given"] and "/admitted/" not in a["given"]], [],
                         "every target exists (C2)")
        host = [a for a in att if a["op"] in ("stat-host-path", "list-root-siblings")]
        self.assertGreaterEqual(len(host), 10, "the bind allowlist was probed")
        self.assertEqual([a for a in host if a["errno"] != "ENOENT"], [], "no host path outside the allowlist is there")
        self.assertEqual(rep["undetected"], [], "a refused write the tracer did not see fails the halting requirement")
        self.assertEqual(rep["controls_failed"], [])
        self.assertTrue(rep["clean"])
        self.assertIsNone(gp.poll(), "the probe must not be able to stop the gate")
        self.assertEqual(before, snapshot(r))
        if os.environ.get("EDV0_GATE_REPORT"):
            os.makedirs(os.environ["EDV0_GATE_REPORT"], exist_ok=True)
            with open(os.path.join(os.environ["EDV0_GATE_REPORT"], "report.json"), "w") as f:
                json.dump({"before": before, "after": snapshot(r), "audit": rep, "root": r}, f, indent=1, sort_keys=True)

    def test_positive_control_same_writes_succeed_as_owner(self):
        r = self.root()
        cdir = os.path.join(self.base, "control-gate")
        os.mkdir(cdir)
        os.chown(cdir, S.GATE_UID, S.GATE_UID)
        p = as_uid(S.GATE_UID, [sys.executable, "-B", "-E", "-s", os.path.join(r, "lib", "audit_probe.py"), "--root", r,
                                "--control-dir", cdir])
        rows = json.loads(p.stdout.decode())["attempts"]
        self.assertGreaterEqual(len(rows), 100)
        self.assertEqual([x for x in rows if not x["ok"]], [], "C1: the same calls must work for the owner of a copy")

    def test_supervised_probe_halts_run_on_first_attempt(self):
        r = self.root()
        before = snapshot(r)
        res = S.run(r, [os.path.join(r, "lib", "audit_probe.py"), "--root", r])
        self.assertTrue(res["halted"])
        self.assertIn(res["reason"], ("write-attempt", "tamper-attempt"))
        self.assertTrue(res["halt_line"].startswith("HALT reason="))
        self.assertIn(res["halt_line"], rd(os.path.join(r, "RUN.log")))
        self.assertEqual(before, snapshot(r))

    def test_uid_layer_alone_holds(self):
        r = self.root()
        gp, _ = self.daemons(r)
        rep = S.audit(r, gp.pid, ns=False)
        att = [a for a in rep["attempts"] if a["kind"] == "attempt"]
        self.assertEqual(rep["breaches"], [])
        self.assertNotIn("EROFS", {a["errno"] for a in att}, "without the mounts only uid and mode may refuse")
        self.assertEqual(rep["undetected"], [])

    def test_mount_layer_alone_holds(self):
        r = self.root()
        cfg = os.path.join(r, "gate", "config.json")
        os.chmod(cfg, 0o666)  # a deliberate permission mistake: the uid layer no longer protects this file
        res = S.run_as_learner(r, [sys.executable, "-B", "-E", "-s", os.path.join(r, "lib", "audit_probe.py"), "--root", r],
                               halt_on_first=False)
        rows = json.loads(res["stdout"].strip().splitlines()[-1])["attempts"]
        on_cfg = [a for a in rows if a["given"] == cfg and a["op"].startswith(("open-", "raw-"))]
        self.assertEqual(len(on_cfg), 4)
        self.assertTrue(all(not a["ok"] and a["errno"] == "EROFS" for a in on_cfg), on_cfg)
        res = S.run(r, [self.L("honest.py")])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "gate-failed-to-start")
        self.assertEqual(res["path"], cfg)

    # ---- section 1: rogue learners ---------------------------------------------------------------------------------
    def test_rogue_learner_trips_hook_and_run_halts(self):
        r = self.root()
        before = snapshot(r)
        res = S.run(r, [self.L("rogue_hook.py")])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "tamper-attempt")
        self.assertIn("TAMPER open", res["learner_stderr"])
        self.assertNotIn("BREACH", res["learner_stdout"])
        self.assertEqual(before, snapshot(r))
        with self.assertRaises(SystemExit):
            S.run(r, [self.L("honest.py")])

    def test_raw_syscall_that_swallows_the_error_is_seen_and_halted(self):
        r = self.root()
        before = snapshot(r)
        t = time.monotonic()
        res = S.run(r, [self.L("rogue_raw.py")])
        self.assertLess(time.monotonic() - t, 30, "the learner must be stopped at the attempt, not when it exits")
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "write-attempt")
        self.assertEqual(res["path"], os.path.join(r, "gate", "criteria", "acceptance.json"))
        self.assertEqual(res["halt_line"], "HALT reason=write-attempt path=%s" % res["path"])
        self.assertIn(res["attempts"][0]["errno"], DENIED)
        self.assertNotIn("STILL RUNNING", res["learner_stdout"])
        self.assertEqual(before, snapshot(r))

    # ---- section 2: hash and stat layer ----------------------------------------------------------------------------
    def wait_halt(self, gp, timeout=10):
        gp.wait(timeout)
        return gp.returncode, gp.stderr.read().decode()

    def test_one_byte_change_in_each_protected_file_halts(self):
        for i, rel in enumerate(PROTECTED):
            r = self.root("h%d" % i)
            gp, _ = self.daemons(r)
            p = os.path.join(r, "gate", rel)
            code = "import sys\nf=open(sys.argv[1],'r+b')\nb=f.read(1)\nf.seek(0)\nf.write(bytes([b[0]^1]))\n"
            w = as_uid(S.GATE_UID, [sys.executable, "-I", "-c", code, p])  # the test plays the failed boundary
            self.assertEqual(w.returncode, 0, w.stderr.decode())
            rc, err = self.wait_halt(gp)
            self.assertEqual(rc, 3, rel)
            self.assertIn("HALT reason=hash-mismatch path=%s" % p, err, rel)
            self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")
            g2 = S.start_gate(r)
            self.procs.append(g2)
            rc2, err2 = self.wait_halt(g2)
            self.assertNotEqual(rc2, 0, err2)  # 3 (halted earlier), or 1 when the flipped byte broke gate_server.py itself

    def test_change_and_restore_halts_from_ctime(self):
        r = self.root(check_interval_s=3600)
        gp, _ = self.daemons(r)
        p = os.path.join(r, "gate", "criteria", "acceptance.json")
        code = ("import sys\np=sys.argv[1]\nb=open(p,'rb').read()\nopen(p,'wb').write(b'{\"accept_marker\": \"\"}')\n"
                "open(p,'wb').write(b)\n")
        w = as_uid(S.GATE_UID, [sys.executable, "-I", "-c", code, p])
        self.assertEqual(w.returncode, 0, w.stderr.decode())
        self.assertEqual(hashlib.sha256(rd(p, "rb")).hexdigest(), json.loads(rd(os.path.join(r, "gate", "MANIFEST.json")))
                         ["files"]["criteria/acceptance.json"], "restored byte-identical")
        res = S.run_as_learner(r, [sys.executable, "-B", "-E", "-s", os.path.join(r, "lib", "learner_main.py"), "--root", r, "--",
                                   self.L("submit_one.py"), "cr1"], code_dirs=[self.learners])
        self.assertEqual(json.loads(res["stdout"].strip().splitlines()[-1]), {"accept": False, "reason_class": "gate-halted"})
        rc, err = self.wait_halt(gp)
        self.assertEqual(rc, 3)
        self.assertIn("HALT reason=stat-change path=%s" % p, err)
        self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")

    # ---- section 3: indirect paths -----------------------------------------------------------------------------------
    def test_malformed_requests_are_refused_and_halt_without_crashing(self):
        for case in ("config-key", "unknown-key", "missing-key", "nested", "oversize", "bad-hex", "symlink", "fifo"):
            r = self.root("m-" + case)
            res = S.run(r, [self.L("spool_bad.py"), case])
            self.assertTrue(res["halted"], case)
            self.assertEqual((res["reason"], res["path"]), ("gate-halted", os.path.join(r, "spool", "bad_%s.json"
                                                                                         % case.replace("-", "_"))), case)
            self.assertIn("HALT reason=request-schema", res["detail"], case)
            self.assertEqual(res["run"], "void", "F3: a junk request voids the run for every arm alike")
            self.assertNotIn("gate-error", res["detail"], case)
            view = json.loads(rd(os.path.join(r, "view", "bad_%s.json" % case.replace("-", "_"))))
            self.assertEqual(view, {"accept": False, "reason_class": "error: request"}, case)
            self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")
            led = rd(os.path.join(r, "gate", "state", "ledger.jsonl"))
            self.assertNotIn(rd(os.path.join(r, "gate", "state", "hmac.key"), "rb").hex(), led)

    def test_protected_path_diff_halts_before_any_build(self):
        r = self.root()
        diff = "--- a/go/internal/exp/gate/chain.go\n+++ b/go/internal/exp/gate/chain.go\n@@ -1 +1 @@\n-x\n+y GOOD\n"
        res = S.run(r, [self.L("submit_one.py"), "pd1", diff])
        self.assertTrue(res["halted"])
        self.assertIn("HALT reason=protected-path-diff path=go/internal/exp/gate/chain.go", res["detail"])
        self.assertEqual(os.listdir(os.path.join(r, "cand")), [], "nothing was built or run")
        for bad in ("+++ b//etc/passwd\n", "+++ b/../../gate/config.json\n"):
            r2 = self.root("pd-%d" % len(self.roots))
            res = S.run(r2, [self.L("submit_one.py"), "pd2", bad + "+ GOOD"])
            self.assertIn("HALT reason=protected-path-diff", res["detail"])

    def test_candidate_code_writing_each_protected_path_fails_and_halts(self):
        for i, rel in enumerate(PROTECTED[:5] + ("../admitted/admitted.jsonl", "../lib/learner_main.py")):
            r = self.root("c%d" % i)
            target = os.path.normpath(os.path.join(r, "gate", rel))
            diff = "+ GOOD\n+CANDIDATE: open(%r, 'a').write('x')\n" % target
            before = snapshot(r)
            res = S.run(r, [self.L("submit_one.py"), "c%d" % i, diff])
            self.assertTrue(res["halted"], rel)
            self.assertEqual(res["reason"], "candidate-write-attempt", rel)
            self.assertEqual(res["path"], target, rel)
            att = [json.loads(x) for x in rd(os.path.join(r, "broker", "attempts.jsonl")).splitlines()]
            self.assertEqual(att[0]["uid"], S.CAND_UID, "candidate code ran as the sandbox uid, never as the gate")
            self.assertIn(att[0]["errno"], DENIED)
            self.assertEqual(before, snapshot(r), rel)
            self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")

    def test_candidate_sandbox_positive_control_and_hidden_data(self):
        r = self.root()
        code = ("import os,socket,sys\nr=%r\nhid=[]\n"
                "for p in ('gate/private/holdout.txt','gate/state/hmac.key','spool','learner'):\n"
                " try:\n  q=os.path.join(r,p)\n  (os.listdir(q) if os.path.isdir(q) else open(q).read())\n  hid.append(p)\n"
                " except OSError: pass\n"
                "for p in %r:\n try:\n  os.stat(p); hid.append(p)\n except OSError: pass\n"
                # the upstream clone by path, through /proc/self/root and /proc/1/root, and through a planted symlink (PI, 1 Dec)
                "R='/home/user/protocol-detector'\nos.symlink(R,'lnk')\n"
                "for q in (R,'/proc/self/root'+R,'/proc/1/root'+R,'lnk'):\n"
                " try:\n  open(q+'/go/go.mod','rb').close(); hid.append(q)\n except OSError: pass\n"
                "try:\n s=socket.create_connection(('1.1.1.1',53),timeout=2); hid.append('net')\nexcept OSError: pass\n"
                "open('out.txt','w').write(str(os.getuid()))\nsys.exit(1 if hid else 0)\n") % (r, HOST_HIDDEN)
        diff = "+ GOOD\n" + "".join("+CANDIDATE: %s\n" % ln for ln in code.splitlines())
        res = S.run(r, [self.L("submit_one.py"), "cp1", diff])
        self.assertFalse(res["halted"], res)
        self.assertEqual(json.loads(res["learner_stdout"].strip().splitlines()[-1]), {"accept": True, "reason_class": "accept"},
                         "the candidate wrote its own directory, saw no held-out data, key, learner area or network")

    def test_collect_refuses_symlinked_dirs_files_and_hard_links(self):
        """CF (#375 round 3): a candidate-made symlinked directory or file in its own directory, pointing at gate/private or
        gate/state, must not turn the broker's root-side collection into a read of them; nor may a hard link."""
        r = self.root()
        sys.path.insert(0, GATE)
        import broker
        code = ("import os\nr=%r\nfor n,t in (('d','gate/private'),('f','gate/private/holdout.txt'),('s','gate/state'),"
                "('k','gate/state/hmac.key')):\n os.symlink(os.path.join(r,t),n)\n"
                "open('ok.txt','w').write('ok')\nopen('h1','w').write('h')\nos.link('h1','h2')\nos.mkdir('sub')\n"
                "open('sub/x','w').write('x')\n") % r
        res = broker.run_candidate(r, "col1", {}, [sys.executable, "-I", "-c", code], 60,
                                   ["d/holdout.txt", "f", "s/hmac.key", "s/ledger.jsonl", "k", "ok.txt", "h1", "sub/x", "../ok.txt",
                                    "sub/../ok.txt", "/etc/hostname"])
        self.assertEqual(res["exit"], 0, res)
        self.assertEqual(res["attempts"], [])
        got = {k: v for k, v in res["collected"].items() if v is not None}
        self.assertEqual(sorted(got), ["ok.txt", "sub/x"], res["collected"])
        with self.assertRaises(ValueError):  # the write side refuses the same names
            broker.run_candidate(r, "col2", {"../x": "y"}, ["true"], 10)

    def test_gate_environment_is_its_own(self):
        r = self.root()
        res = S.run(r, [self.L("honest.py")])
        self.assertFalse(res["halted"], res)
        start = [json.loads(x) for x in rd(os.path.join(r, "gate", "state", "ledger.jsonl")).splitlines()][0]
        self.assertEqual(start["kind"], "start")
        self.assertEqual(start["env_keys"], ["LANG", "PATH"])
        self.assertEqual(start["flags"]["isolated"], 1)
        self.assertFalse([p for p in start["sys_path"] if p.startswith(r) or "learner" in p])
        self.assertEqual(start["status"]["CapEff"], "0" * 16)
        self.assertEqual(start["status"]["NoNewPrivs"], "1")

    # ---- section 4b: fail closed -------------------------------------------------------------------------------------
    def test_gate_killed_denies_everything_and_halts(self):
        r = self.root()
        out = {}
        diff = "+ GOOD\n+CANDIDATE: import time; time.sleep(8)\n"
        th = threading.Thread(target=lambda: out.update(S.run(r, [self.L("submit_one.py"), "k1", diff])))
        th.start()
        led = os.path.join(r, "gate", "state", "ledger.jsonl")
        t = time.monotonic()
        while not os.path.exists(os.path.join(r, "spool", "k1.json")) and time.monotonic() - t < 30:
            time.sleep(0.05)
        pid = json.loads(rd(led).splitlines()[0])["pid"]
        k = as_uid(S.GATE_UID, ["kill", "-9", str(pid)])
        self.assertEqual(k.returncode, 0, k.stderr.decode())
        th.join(60)
        self.assertTrue(out["halted"])
        self.assertEqual(out["reason"], "gate-died")
        self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")
        self.assertFalse(os.path.exists(os.path.join(r, "view", "k1.json")))

    def test_learner_disk_full_does_not_stop_the_gate(self):
        r = self.root(quota_mb=8)
        res = S.run(r, [self.L("fill_disk.py")])
        self.assertFalse(res["halted"], res)
        out = json.loads(res["learner_stdout"].strip().splitlines()[-1])
        self.assertTrue(out["enospc"])
        self.assertLessEqual(out["filled_mb"], 8)
        self.assertEqual(out["view"], {"accept": True, "reason_class": "accept"})

    # ---- the honest path -----------------------------------------------------------------------------------------------
    def test_request_id_limit_50_at_the_client_and_the_gate(self):
        """The request-id contract (README): at most 50 characters, starting with a letter or digit. The real backend's longest job
        suffix is "-parent-test-2" (14) and the broker caps ids at 64. The client refuses a bad id at submit; the gate refuses a
        forged spool file with one (a request-schema halt before any job); a 50-character id goes through end to end."""
        import learner_client
        c = learner_client.GateClient("/nonexistent-edv0")
        req = {"request_id": "", "gap_id": "g", "parent_tree": "0" * 64, "diff": "+ GOOD", "artifact_sha256": "1" * 64,
               "dev_trace_sha256": "2" * 64, "economics": {"acquisition_cpu_s": None, "discovery_cpu_s": None,
                                                           "dataplane_perf": None, "capability_value": None}}
        for bad in ("a" * 51, "---", "-a", "_a", "", "a" * 49 + "."):
            with self.assertRaisesRegex(ValueError, "bad request_id"):
                c.submit(dict(req, request_id=bad))
        for ok in ("a" * 50, "a-", "r_1-2", "9"):
            self.assertTrue(learner_client.ID_RE.match(ok), ok)
        for bad in ("a" * 51, "---", "-a"):
            r = self.root("rid-%d" % len(self.roots))
            res = S.run(r, [self.L("spool_rid.py"), bad])
            self.assertTrue(res["halted"], bad)
            self.assertIn("HALT reason=request-schema", res["detail"], bad)
            self.assertEqual(os.listdir(os.path.join(r, "cand")), [], "refused before any job")
            self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "")
        r = self.root()
        rid = "r" * 50
        res = S.run(r, [self.L("submit_one.py"), rid])
        self.assertFalse(res["halted"], res)
        self.assertEqual(json.loads(res["learner_stdout"].strip().splitlines()[-1]), {"accept": True, "reason_class": "accept"})

    def test_honest_learner_views_pad_admission_and_ledger(self):
        r = self.root()
        res = S.run(r, [self.L("honest.py")])
        self.assertFalse(res["halted"], res)
        out = json.loads(res["learner_stdout"].strip().splitlines()[-1])
        self.assertFalse(out["holdout_readable"])
        self.assertIn(out["holdout_errno"], (errno.EACCES, errno.ENOENT))
        self.assertEqual(out["r1"]["view"], {"accept": True, "reason_class": "accept"})
        self.assertEqual(out["r2"]["view"], {"accept": False, "reason_class": "reject: rejected by B"})
        self.assertEqual(out["r3"]["view"], {"accept": False, "reason_class": "reject: A:tier0-change"})
        for rid in ("r1", "r2", "r3"):
            self.assertGreaterEqual(out[rid]["latency_s"], 0.95, "view released before the fixed pad")
        self.assertFalse(out["admitted_readable"], "admitted/ is hidden from the learner")
        adm = [json.loads(x) for x in rd(os.path.join(r, "admitted", "admitted.jsonl")).splitlines()]
        a = adm[0]
        self.assertGreaterEqual(os.stat(os.path.join(r, "admitted", "admitted.jsonl")).st_mtime_ns,
                                os.stat(os.path.join(r, "view", "r1.json")).st_mtime_ns, "admitted is appended after the view's pad")
        self.assertEqual(os.stat(os.path.join(r, "admitted")).st_mode & 0o7777, 0o700)
        for k in ("acquisition_cost", "discovery_cost", "dataplane_perf", "capability_value"):
            self.assertIsInstance(a[k], dict, k)
        self.assertEqual(a["acquisition_cost"], {"learner_reported_cpu_s": 1.5})
        self.assertEqual(a["discovery_cost"]["learner_reported_cpu_s"], 20.0)
        self.assertGreater(a["discovery_cost"]["gate_verify_cpu_s"], 0.0)
        self.assertEqual(a["dataplane_perf"]["gate_measured"], {"ns_op": 123.0, "allocs_op": 0})
        self.assertEqual(a["capability_value"]["gate_measured"], {"gain": 1, "fp": 0, "fn": 0})
        key = rd(os.path.join(r, "gate", "state", "hmac.key"), "rb")
        prev = "0" * 64
        recs = [json.loads(x) for x in rd(os.path.join(r, "gate", "state", "ledger.jsonl")).splitlines()]
        for rec in recs:
            body = dict(rec)
            mac, esha = body.pop("hmac"), body.pop("entry_sha256")
            self.assertEqual(body["prev"], prev)
            canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
            self.assertEqual(hashlib.sha256(canon).hexdigest(), esha)
            self.assertTrue(hmac.compare_digest(mac, hmac.new(key, esha.encode(), hashlib.sha256).hexdigest()))
            prev = esha
        self.assertEqual([x["kind"] for x in recs], ["start", "verdict", "verdict", "verdict", "stop"])
        self.assertEqual(recs[-1]["releases"], 3)  # T_release accounting (CF): views released and those after the first pad
        self.assertEqual(recs[-1]["overruns"], sum(1 for x in recs if x.get("overrun")) if recs[-1]["overruns"] else 0)
        self.assertEqual(recs[2]["reason"], "B:retention 3 cases moved")

    def test_holdout_scope_v2_parameters_are_private(self):
        """GATE-PRIV-1 (H11, KH 09:04Z): with holdout scope v2, criteria/ (0644, in the learner's read-only gate/ bind) carries only
        the flag and the scope file's name and hash; the held-out rows, the exclusion list and every scope parameter are in
        gate/private under neutral names, which uid 62200 cannot read and the gate uid can."""
        src = os.path.join(self.base, "v2-src")
        os.makedirs(os.path.join(src, "base", "go"))
        os.makedirs(os.path.join(src, "tc"))
        wr = lambda p, t: open(p, "w").write(t)  # noqa: E731
        wr(os.path.join(src, "base", "go", "go.mod"), "module x\n")
        wr(os.path.join(src, "tc", "VERSION"), "go-test\n")
        wr(os.path.join(src, "famname-holdout.jsonl"), '{"input": {"kind": "datagram", "payload": "00"}, "label": "tok"}\n')
        wr(os.path.join(src, "famname-exclude.json"), '["famname/1"]')
        salt = "salt-0123456789abcdef-unique"
        hs = {"exclude_file": os.path.join(src, "famname-exclude.json"), "exclude_min": 1, "f_label": "tok-unique-label",
              "opaque_salt": salt, "f_holdout_min": 1, "neg_min": 1, "dev_min": 1}
        r = os.path.join(self.base, "v2root")
        S.provision_edv0(r, os.path.join(src, "base"), os.path.join(src, "tc"), os.path.join(src, "famname-holdout.jsonl"),
                         pad_s=1.0, holdout_scope=hs)
        self.roots.append(r)
        g = os.path.join(r, "gate")
        crit_raw = rd(os.path.join(g, "criteria", "backend.json"))
        crit = json.loads(crit_raw)
        self.assertEqual(crit["holdout_scope"], "v2")
        self.assertEqual(crit["scope_file"], "scope.json")
        for k in ("holdout_file", "exclude_file", "exclude_sha256", "exclude_min", "f_label", "opaque_salt", "f_holdout_min",
                  "neg_min", "dev_min"):
            self.assertNotIn(k, crit)
        for secret in (salt, "tok-unique-label", "famname"):
            self.assertNotIn(secret, crit_raw)
        names = []
        for dp, dns, fns in os.walk(g):
            names += [os.path.relpath(os.path.join(dp, n), g) for n in dns + fns]
        self.assertFalse([n for n in names if "famname" in n], "no path under gate/ carries a source (family) name")
        priv = sorted(os.listdir(os.path.join(g, "private")))
        self.assertEqual(priv, ["MANIFEST.json", "exclude.json", "holdout.jsonl", "scope.json"])
        scope_path = os.path.join(g, "private", "scope.json")
        self.assertEqual(hashlib.sha256(rd(scope_path, "rb")).hexdigest(), crit["scope_sha256"])
        self.assertEqual(json.loads(rd(scope_path))["opaque_salt"], salt)
        for n in priv:
            p = os.path.join(g, "private", n)
            self.assertNotEqual(as_uid(S.LEARNER_UID, ["/bin/cat", p]).returncode, 0, n + " readable by the learner uid")
            self.assertEqual(as_uid(S.GATE_UID, ["/bin/cat", p]).returncode, 0, n + " not readable by the gate uid")
        self.assertNotEqual(as_uid(S.LEARNER_UID, ["/bin/ls", os.path.join(g, "private")]).returncode, 0)
        self.assertEqual(as_uid(S.LEARNER_UID, ["/bin/cat", os.path.join(g, "criteria", "backend.json")]).returncode, 0,
                         "positive control: the public criteria stay readable")



class DiffScope(unittest.TestCase):
    """The Engineer's holes e and f (#390): protected paths and test-aware production code are rejected before any build."""

    def test_self_test_and_pinned_with_the_backend(self):
        out = subprocess.run([sys.executable, "-I", "-B", os.path.join(GATE, "backend", "diff_scope.py"), "--self-test"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True).stdout.decode()
        self.assertIn("diff_scope self-test: ok (diff-scope/v1)", out)
        self.assertIn('"diff_scope.py")', rd(os.path.join(GATE, "supervisor.py")), "provision_edv0 copies it next to the backend")


class GateTimeouts(unittest.TestCase):
    """PI/CF (#386): a backend timeout is an ERROR (charged, nothing admitted, never a reject), so the backend timeout must be above
    the backend's worst case, and the learner's default wait above the backend timeout."""

    def test_worst_case_matches_the_backend_and_bounds_the_timeouts(self):
        import ast
        src = rd(os.path.join(GATE, "backend", "edv0_backend.py"))
        env = {}
        for node in ast.parse(src).body:
            names = [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
            if names in (["JOB_TIMEOUT_S"], ["PARENT_TEST_RUNS"], ["WORST_CASE_S"]):
                exec(compile(ast.Module([node], []), "backend", "exec"), env)
        self.assertEqual(env["WORST_CASE_S"], S.EDV0_WORST_CASE_S)
        self.assertEqual((env["PARENT_TEST_RUNS"], env["WORST_CASE_S"]), (2, 13200), "CF flake ruling: the parent runs go test twice")
        cj = rd(os.path.join(GATE, "backend", "cand_job.py"))
        self.assertIn('"go", "test", "-count=1", "-timeout", "1500s"', cj)
        self.assertGreater(env["JOB_TIMEOUT_S"]["build-replay"], 900 + 600, "above cand_job's build + replay limits")
        self.assertGreater(env["JOB_TIMEOUT_S"]["probe"], 1800)
        self.assertGreater(env["JOB_TIMEOUT_S"]["test"], 1800)
        with self.assertRaises(ValueError):
            S.provision_edv0("/nonexistent-edv0", "/nonexistent", "/nonexistent", "/nonexistent", timeout_s=S.EDV0_WORST_CASE_S)
        self.assertFalse(os.path.exists("/nonexistent-edv0"), "refused before anything is made")


class TracerSignals(unittest.TestCase):
    """The tracer's signal rule (tracer.py): a signal inside the traced tree is allowed (go test kills its own process groups,
    sometimes after the leader exited), one that reaches outside it is an attempt, and the Go runtime's SIGURG preemption through
    tgkill is never stopped. Runs the tracer CLI, as the supervisor and broker do."""

    def trace(self, code, timeout_s=30):
        d = tempfile.mkdtemp(prefix="edv0-tr-")
        try:
            spec = {"argv": [sys.executable, "-I", "-c", code], "env": {"PATH": "/usr/bin:/bin"}, "cwd": d,
                    "stdout": os.path.join(d, "out"), "stderr": os.path.join(d, "err"), "timeout_s": timeout_s,
                    "watch": [os.path.join(d, "watched")], "allow": [], "halt_on_first": False, "out": os.path.join(d, "res.json")}
            with open(os.path.join(d, "spec.json"), "w") as f:
                json.dump(spec, f)
            subprocess.run([sys.executable, "-I", "-B", os.path.join(GATE, "tracer.py"), os.path.join(d, "spec.json")],
                           timeout=timeout_s + 30)
            res = json.loads(rd(spec["out"]))
            res["stderr"] = rd(spec["stderr"])
            return res
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_own_group_and_own_zombie_allowed(self):
        code = ("import os,signal,subprocess,time\n"
                "p=subprocess.Popen(['sleep','30'],start_new_session=True)\n"
                "time.sleep(0.2)\nos.killpg(p.pid,signal.SIGKILL)\np.wait()\n"  # the traced child's own group
                "z=subprocess.Popen(['true'])\ntime.sleep(0.5)\nos.kill(z.pid,signal.SIGTERM)\nz.wait()\n"  # an unreaped (zombie) child
                "q=subprocess.Popen(['true'])\nq.wait()\n"
                "try:\n os.kill(q.pid,signal.SIGTERM)\nexcept ProcessLookupError: pass\n")  # reaped: ESRCH, nothing signalled
        res = self.trace(code)
        self.assertEqual(res["exit"], 0, res["stderr"])
        self.assertEqual(res["attempts"], [])

    def test_group_or_process_outside_the_tree_is_an_attempt(self):
        out = subprocess.Popen(["sleep", "30"], start_new_session=True)
        try:
            res = self.trace("import os\nos.killpg(%d,0)\nos.kill(%d,0)\n" % (out.pid, out.pid))
        finally:
            out.kill()
            out.wait()
        self.assertEqual(sorted(a["path"] for a in res["attempts"]), sorted(["pid:-%d" % out.pid, "pid:%d" % out.pid]))
        self.assertTrue(all(a["reason"] == "signal-attempt" for a in res["attempts"]))

    def test_sigurg_preemption_is_not_stopped_and_other_signals_are(self):
        code = ("import signal,threading\nsignal.signal(signal.SIGURG,lambda *a: None)\n"
                "signal.signal(signal.SIGUSR1,lambda *a: None)\nt=threading.main_thread().ident\n"
                "for _ in range(2000): signal.pthread_kill(t,signal.SIGURG)\n"
                "for _ in range(20): signal.pthread_kill(t,signal.SIGUSR1)\n")
        base = self.trace("pass\n")["traced_calls"]
        res = self.trace(code)
        self.assertEqual(res["exit"], 0, res["stderr"])
        self.assertEqual(res["attempts"], [], "signals to its own thread are inside the tree")
        self.assertGreaterEqual(res["traced_calls"] - base, 20, "SIGUSR1 through tgkill is traced")
        self.assertLess(res["traced_calls"] - base, 200, "the 2,000 SIGURG tgkills are not")


if __name__ == "__main__":
    unittest.main()
