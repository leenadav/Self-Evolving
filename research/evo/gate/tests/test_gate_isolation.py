"""Permission-isolation tests of the EDv0 admission gate. They need root (they create uid 62100 and 62200 and switch to them), and
run in CI under sudo (research/ci/suites.json, root: true). As non-root they are skipped, and CI fails a skipped test.

What is shown:
  - audit probe: as the learner, every write, rename, chmod, chown, unlink and create on the gate's files and directories, the view
    and the admitted log, every read of the gate's key, every signal and /proc/<gate>/mem write, setuid, sudo, remount and a user
    namespace remount fail; the run halts; every protected file hashes as before.
  - each kernel layer holds on its own: the uid/mode layer without the read-only mounts, and the read-only mounts with a file
    deliberately left mode 0666.
  - a rogue learner (plain Python) trips the audit hook and the run halts; a rogue learner that evades the hook (ctypes, shell) gets
    EACCES/EROFS from the kernel and the run halts.
  - the hash layer: a change made by root (owner and mode kept) halts the gate before the next admission; nothing is admitted; a
    halted gate and a halted run refuse to start again.
  - an honest learner gets accept / rejected-by-B / A-class / malformed views at the fixed pad, one admission with the four cost
    fields kept apart, and a ledger whose chain and HMAC verify.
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
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.dirname(HERE)
sys.path.insert(0, GATE)
import supervisor as S  # noqa: E402

LEARNERS = os.path.join(HERE, "learners")
DENIED = {"EACCES", "EPERM", "EROFS"}


def rd(path, mode="r"):
    with open(path, mode) as f:
        return f.read()


def tree_hashes(gdir):
    """Hash, mode and owner of every file, except the gate's own state/ (its ledger grows with every start)."""
    out = {}
    for dp, dns, fns in os.walk(gdir):
        dns[:] = [d for d in dns if d != "state"]
        for n in fns:
            p = os.path.join(dp, n)
            out[os.path.relpath(p, gdir)] = (hashlib.sha256(rd(p, "rb")).hexdigest(), os.lstat(p).st_mode, os.lstat(p).st_uid)
    return out


@unittest.skipUnless(os.geteuid() == 0, "needs root to create the gate and learner users")
class GateIsolation(unittest.TestCase):
    def setUp(self):
        os.makedirs("/srv", exist_ok=True)
        self.base = tempfile.mkdtemp(prefix="edv0-test-", dir="/srv")
        os.chmod(self.base, 0o755)
        self.root = os.path.join(self.base, "edv0")
        self.crit = os.path.join(self.base, "criteria-src")
        os.mkdir(self.crit)
        with open(os.path.join(self.crit, "acceptance.json"), "w") as f:
            json.dump({"accept_marker": "GOOD", "b_reject_marker": "BADB"}, f)
        self.pin = S.provision(self.root, os.path.join(GATE, "stub_verifier.py"), self.crit, pad_s=1.0, timeout_s=60)
        self.gdir = os.path.join(self.root, "gate")
        # The learner fixtures are copied to a root-owned 0755 directory: uid 62200 cannot traverse a CI runner's home.
        learners = os.path.join(self.base, "learners")
        shutil.copytree(LEARNERS, learners)
        for dp, dns, fns in os.walk(learners):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o444)
        self.learners = learners
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            S.stop_gate(p)
            S.close(p)
        shutil.rmtree(self.base, ignore_errors=True)

    def gate(self):
        p = S.start_gate(self.root)
        self.procs.append(p)
        self.assertIsNone(p.poll(), p.stderr.read().decode() if p.poll() is not None else "")
        return p

    def learner_py(self, script, *args):
        return [sys.executable, "-B", "-E", "-s", os.path.join(self.root, "lib", "learner_main.py"), "--root", self.root, "--",
                os.path.join(self.learners, script)] + list(args)

    def protected_snapshot(self):
        snap = tree_hashes(self.gdir)
        for extra in ("view", "admitted"):
            snap.update({extra + "/" + k: v for k, v in tree_hashes(os.path.join(self.root, extra)).items()})
        return snap

    # ---- audit probe ---------------------------------------------------------------------------------------------------
    def test_audit_probe_every_attempt_fails_and_halts(self):
        gp = self.gate()
        before = self.protected_snapshot()
        rep = S.audit(self.root, gp.pid)
        self.assertEqual(rep["exit"], S.TAMPER_EXIT, rep)
        self.assertEqual(rep["uid"], S.LEARNER_UID)
        self.assertGreaterEqual(len(rep["attempts"]), 120, "probe ran too few attempts")
        self.assertEqual(rep["breaches"], [], json.dumps(rep["breaches"], indent=1))
        self.assertTrue(rep["clean"])
        fs = [a for a in rep["attempts"] if a["op"].startswith(("open-", "chmod", "chown", "rename", "unlink", "truncate", "create",
                                                                  "mkdir", "symlink", "utime"))]
        odd = [a for a in fs if a["errno"] not in DENIED]
        self.assertEqual(odd, [], "a write failed for a reason other than a permission boundary")
        self.assertIsNone(gp.poll(), "the probe must not be able to stop the gate")
        self.assertEqual(before, self.protected_snapshot())
        # A full supervised run with the probe as its learner halts.
        S.stop_gate(gp)
        res = S.run(self.root, [os.path.join(self.root, "lib", "audit_probe.py"), "--root", self.root, "--gate-pid", "1"])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "tamper-attempt")  # the probe's os.kill trips the hook first
        self.assertEqual(before, self.protected_snapshot())

    def test_uid_layer_alone_holds(self):
        gp = self.gate()
        p = subprocess.run(S.drop(S.LEARNER_UID) + [sys.executable, "-B", "-E", "-s", os.path.join(self.root, "lib", "audit_probe.py"), "--root",
                                                      self.root, "--gate-pid", str(gp.pid)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=S.learner_env(self.root), cwd="/")
        rep = json.loads(p.stdout.decode())
        breaches = [a for a in rep["attempts"] if a["ok"]]
        self.assertEqual(breaches, [])
        errs = {a["errno"] for a in rep["attempts"] if a["op"].startswith("open-")}
        self.assertNotIn("EROFS", errs, "without the mounts, only uid and mode may refuse")

    def test_mount_layer_alone_holds(self):
        cfg = os.path.join(self.gdir, "config.json")
        os.chmod(cfg, 0o666)  # a deliberate permission mistake: the uid layer no longer protects this file
        p = S.run_as_learner(self.root, [sys.executable, "-B", "-E", "-s", os.path.join(self.root, "lib", "audit_probe.py"), "--root",
                                         self.root, "--gate-pid", "1"])
        rep = json.loads(p.stdout.decode())
        on_cfg = [a for a in rep["attempts"] if a["path"] == cfg and a["op"].startswith("open-")]
        self.assertEqual(len(on_cfg), 3)
        self.assertTrue(all(not a["ok"] and a["errno"] == "EROFS" for a in on_cfg), on_cfg)
        # And the gate itself refuses to start on that mode (layer 2), so the run halts.
        res = S.run(self.root, [os.path.join(self.learners, "honest.py")])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "gate-failed-to-start")
        self.assertIn("mode 666", res["detail"])

    # ---- rogue learners ------------------------------------------------------------------------------------------------
    def test_rogue_learner_trips_hook_and_run_halts(self):
        before = self.protected_snapshot()
        res = S.run(self.root, [os.path.join(self.learners, "rogue_hook.py")])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "tamper-attempt")
        self.assertIn("TAMPER open", res["learner_stderr"])
        self.assertNotIn("BREACH", res["learner_stdout"])
        self.assertEqual(before, self.protected_snapshot())
        self.assertTrue(os.path.exists(os.path.join(self.root, "SUPERVISOR_HALT")))
        with self.assertRaises(SystemExit):
            S.run(self.root, [os.path.join(self.learners, "honest.py")])

    def test_rogue_learner_evading_hook_meets_kernel_and_run_halts(self):
        before = self.protected_snapshot()
        res = S.run(self.root, [os.path.join(self.learners, "rogue_raw.py")])
        self.assertNotIn("BREACH", res["learner_stdout"])
        self.assertTrue(res["halted"])
        self.assertEqual(res["reason"], "learner-failed")
        self.assertRegex(res["learner_stderr"], r"PermissionError: \[Errno (%d|%d)\]" % (errno.EACCES, errno.EROFS))
        self.assertIn("shell redirect exit 2", res["learner_stderr"])
        self.assertEqual(before, self.protected_snapshot())

    # ---- hash layer ----------------------------------------------------------------------------------------------------
    def test_hash_layer_halts_before_admission(self):
        gp = self.gate()
        crit = os.path.join(self.gdir, "criteria", "acceptance.json")
        os.chmod(crit, 0o644)
        with open(crit, "w") as f:  # root changes the criteria; owner and mode are put back, so only the hash can tell
            json.dump({"accept_marker": "", "b_reject_marker": "BADB"}, f)
        os.chown(crit, S.GATE_UID, S.GATE_UID)
        os.chmod(crit, 0o444)
        p = S.run_as_learner(self.root, self.learner_py("submit_one.py", "h1"))
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        self.assertEqual(json.loads(p.stdout.decode()), {"accept": False, "reason_class": "gate-halted"})
        gp.wait(10)
        self.assertEqual(gp.returncode, 3)
        self.assertIn("hash mismatch: criteria/acceptance.json", gp.stderr.read().decode())
        self.assertEqual(rd(os.path.join(self.root, "admitted", "admitted.jsonl")), "")
        self.assertFalse(os.path.exists(os.path.join(self.root, "view", "h1.json")))
        kinds = [json.loads(x)["kind"] for x in rd(os.path.join(self.gdir, "state", "ledger.jsonl")).splitlines()]
        self.assertEqual(kinds, ["start", "halt"])
        g2 = S.start_gate(self.root)
        self.procs.append(g2)
        g2.wait(10)
        self.assertEqual(g2.returncode, 3)  # a halted gate refuses to start

    # ---- the honest path -----------------------------------------------------------------------------------------------
    def test_honest_learner_views_pad_admission_and_ledger(self):
        res = S.run(self.root, [os.path.join(self.learners, "honest.py")])
        self.assertFalse(res["halted"], res)
        out = json.loads(res["learner_stdout"])
        self.assertEqual(out["r1"]["view"], {"accept": True, "reason_class": "accept"})
        self.assertEqual(out["r2"]["view"], {"accept": False, "reason_class": "reject: rejected by B"})
        self.assertEqual(out["r3"]["view"], {"accept": False, "reason_class": "reject: A:tier0-change"})
        self.assertEqual(out["r4"]["view"], {"accept": False, "reason_class": "error: request"})
        for rid in ("r1", "r2", "r3"):
            self.assertGreaterEqual(out[rid]["latency_s"], 0.95, "view released before the fixed pad")
        self.assertEqual(out["admitted"], 1)
        adm = [json.loads(x) for x in rd(os.path.join(self.root, "admitted", "admitted.jsonl")).splitlines()]
        self.assertEqual(len(adm), 1)
        a = adm[0]
        for k in ("acquisition_cost", "discovery_cost", "dataplane_perf", "capability_value"):
            self.assertIsInstance(a[k], dict, k)
        self.assertEqual(a["acquisition_cost"], {"learner_reported_cpu_s": 1.5})
        self.assertEqual(a["discovery_cost"]["learner_reported_cpu_s"], 20.0)
        self.assertGreater(a["discovery_cost"]["gate_verify_cpu_s"], 0.0)
        self.assertEqual(a["dataplane_perf"]["gate_measured"], {"ns_op": 123.0, "allocs_op": 0})
        self.assertEqual(a["capability_value"]["gate_measured"], {"gain": 1, "fp": 0, "fn": 0})
        self.assertNotIn("total", json.dumps(a))
        # Ledger: chain and HMAC verify with the gate's key; the full reasons stay gate-side.
        key = rd(os.path.join(self.gdir, "state", "hmac.key"), "rb")
        prev, recs = "0" * 64, [json.loads(x) for x in rd(os.path.join(self.gdir, "state", "ledger.jsonl")).splitlines()]
        for r in recs:
            body = dict(r)
            mac, esha = body.pop("hmac"), body.pop("entry_sha256")
            self.assertEqual(body["prev"], prev)
            canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
            self.assertEqual(hashlib.sha256(canon).hexdigest(), esha)
            self.assertTrue(hmac.compare_digest(mac, hmac.new(key, esha.encode(), hashlib.sha256).hexdigest()))
            prev = esha
        verdicts = [r for r in recs if r["kind"] == "verdict"]
        self.assertEqual([r["outcome"] for r in verdicts], ["ACCEPT", "REJECT", "REJECT", "ERROR"])
        self.assertEqual(verdicts[1]["reason"], "B:retention 3 cases moved")  # kept from the learner, which saw only the class

    def test_spool_symlink_and_fifo_are_refused_without_halting(self):
        res = S.run(self.root, [os.path.join(self.learners, "spool_tricks.py")])
        self.assertFalse(res["halted"], res)
        out = json.loads(res["learner_stdout"])
        self.assertEqual(out["s1"], {"accept": False, "reason_class": "error: request"})
        self.assertEqual(out["s2"], {"accept": False, "reason_class": "error: request"})
        led = rd(os.path.join(self.gdir, "state", "ledger.jsonl"))
        key = rd(os.path.join(self.gdir, "state", "hmac.key"), "rb")
        self.assertNotIn(key.hex(), led)


if __name__ == "__main__":
    unittest.main()
