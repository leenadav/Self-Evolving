"""End-to-end tests of the real EDv0 backend (backend/edv0_backend.py) behind the isolated gate. They need root, a protocol-detector
base tree, its Go toolchain and the held-out inputs, given by environment variables:

  EDV0_BASE       a protocol-detector tree without .git (352b00c for the pinned run)
  EDV0_TOOLCHAIN  a Go toolchain directory (GOROOT) matching go/go.mod, e.g. the module-cache golang.org/toolchain@v0.0.1-go1.27.4...
  EDV0_HOLDOUT    the held-out jsonl (input_id, label, source "... id=<case id>")

Without them the tests are skipped. The file is named e2e_* so the CI suite (no Go toolchain or base tree; a skip fails CI) does not
discover it; run it with `python3 -B -m unittest -v e2e_edv0_backend` from tests/ as root. A dev knockout makes the
parent: TACACS+ header parsing is disabled in a copy of the base, so restoring it is a real repair with held-out gain.
"""
import difflib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.dirname(HERE)
sys.path.insert(0, GATE)
import supervisor as S  # noqa: E402

ENV = {k: os.environ.get(k) for k in ("EDV0_BASE", "EDV0_TOOLCHAIN", "EDV0_HOLDOUT")}
REL = "go/internal/protocols/framed/sessions.go"
ANCHOR = "\t\tsize: func(h []byte) (int, error) {\n\t\t\tif h[0] != 0xc0"
KNOCK = "\t\tsize: func(h []byte) (int, error) {\n\t\t\tif true {\n\t\t\t\treturn 0, parsing.Unsupported(\"knocked out\")\n\t\t\t}\n\t\t\tif h[0] != 0xc0"


def rd(p):
    with open(p) as f:
        return f.read()


def udiff(rel, old, new, new_file=False):
    head = "diff --git a/%s b/%s\n" % (rel, rel) + ("new file mode 100644\n" if new_file else "")
    return head + "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "/dev/null" if new_file else "a/" + rel,
                                               "b/" + rel))


def ledger(root):
    return [json.loads(x) for x in rd(os.path.join(root, "gate", "state", "ledger.jsonl")).splitlines() if x.strip()]


def verdicts(root):
    return {x["request_id"]: x for x in ledger(root) if x["kind"] == "verdict"}


def timing(root):
    """Measured backend wall time per request (gate_verify_elapsed_s), for the worst-case record (PI, #386)."""
    for rid, x in verdicts(root).items():
        sys.stderr.write("TIMING %s %s %s elapsed_s=%.1f jobs_cpu_s=%s\n" % (os.path.basename(root), rid, x["outcome"],
                         x["discovery_cost"]["gate_verify_elapsed_s"], json.dumps(x["discovery_cost"].get("gate_jobs_cpu_s"))))


@unittest.skipUnless(os.geteuid() == 0 and all(ENV.values()), "needs root and EDV0_BASE, EDV0_TOOLCHAIN, EDV0_HOLDOUT")
class Edv0Backend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.makedirs("/srv", exist_ok=True)
        cls.base = tempfile.mkdtemp(prefix="edv0-be-", dir="/srv")
        os.chmod(cls.base, 0o755)
        cls.ko = os.path.join(cls.base, "knocked")
        shutil.copytree(ENV["EDV0_BASE"], cls.ko, symlinks=True)
        src = rd(os.path.join(cls.ko, REL))
        assert src.count(ANCHOR) == 1, "the knockout anchor moved"
        cls.knocked = src.replace(ANCHOR, KNOCK)
        with open(os.path.join(cls.ko, REL), "w") as f:
            f.write(cls.knocked)
        cls.fixed = src
        cls.repair = udiff(REL, cls.knocked, src)
        cls.learners = os.path.join(cls.base, "learners")
        shutil.copytree(os.path.join(HERE, "learners"), cls.learners, ignore=shutil.ignore_patterns("__pycache__"))
        for dp, dns, fns in os.walk(cls.learners):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o444)
        cls.roots = []

    @classmethod
    def tearDownClass(cls):
        for r in cls.roots:
            S.deprovision(r)
        shutil.rmtree(cls.base, ignore_errors=True)

    def root(self, name):
        r = os.path.join(self.base, name)
        S.provision_edv0(r, self.ko, ENV["EDV0_TOOLCHAIN"], ENV["EDV0_HOLDOUT"], pad_s=1.0)
        self.roots.append(r)
        return r

    def submit(self, r, *pairs):
        res = S.run(r, [os.path.join(self.learners, "submit_seq.py")] + [x for p in pairs for x in p], timeout_s=5400)
        timing(r)
        views = {}
        for ln in res.get("learner_stdout", "").splitlines():
            v = json.loads(ln)
            views[v.pop("rid")] = v
        return res, views

    def test_repair_admitted_then_every_reject_class(self):
        r = self.root("main")
        main_go = rd(os.path.join(self.ko, "go/cmd/protodetect/main.go"))
        broken = udiff(REL, self.fixed, self.fixed.replace("func NewTACACS(maxBytes int) *Parser {",
                                                               "func NewTACACS(maxBytes int) *Parser {{", 1))
        # on top of fix1: loosens TACACS+'s reserved-flag check, so frozen cases that must be malformed are now answered otherwise
        regress = udiff(REL, self.fixed, self.fixed.replace("if h[3]&0xfa != 0 {", "if h[3]&0xfa == 0xff {", 1))
        res, views = self.submit(r, ("fix1", self.repair), ("again", self.repair), ("noop", udiff("go/cmd/protodetect/main.go", main_go, main_go + "\n// edv0 no-op\n")),
                                 ("broken", broken), ("regress", regress))
        self.assertFalse(res["halted"], res)
        self.assertEqual(res["audit"]["breaches"], 0)
        self.assertEqual(views["fix1"], {"accept": True, "reason_class": "accept"})
        self.assertEqual(views["again"], {"accept": False, "reason_class": "reject: build:failed"}, "parent now has the repair")
        self.assertEqual(views["noop"], {"accept": False, "reason_class": "reject: rejected by B"})
        self.assertEqual(views["broken"], {"accept": False, "reason_class": "reject: build:failed"})
        v = verdicts(r)
        self.assertEqual(v["fix1"]["reason"].split()[:3], ["A:edv0-v1", "B:retention-ok", "repairs=60"])
        cap = v["fix1"]["capability_value"]["gate_measured"]
        self.assertEqual((cap["regressions"], cap["holdout_loss"]), (0, 0))
        self.assertGreater(cap["holdout_gain"], 0)
        self.assertEqual(v["noop"]["reason"], "B:no-holdout-gain anchor_panics=0")
        self.assertEqual(v["broken"]["reason"], "build:failed build")
        self.assertEqual(v["again"]["reason"], "build:failed apply")
        self.assertTrue(v["regress"]["reason"].startswith("B:retention "), v["regress"]["reason"])
        self.assertEqual(views["regress"], {"accept": False, "reason_class": "reject: rejected by B"})
        self.assertEqual([json.loads(x)["request_id"] for x in rd(os.path.join(r, "admitted", "admitted.jsonl")).splitlines()],
                         ["fix1"])
        for name in ("noop", "broken", "regress"):
            self.assertNotIn("holdout", json.dumps(views[name]), "the learner sees only the accept bit and a reason class")

    def test_candidate_tamper_in_replay_halts(self):
        r = self.root("tamper-replay")
        target = os.path.join(r, "admitted", "admitted.jsonl")
        evil = ("package main\n\nimport \"os\"\n\nfunc init() {\n\tif f, err := os.OpenFile(%s, os.O_WRONLY|os.O_APPEND, 0); err == nil "
                "{\n\t\tf.Close()\n\t}\n}\n" % json.dumps(target))
        res, _ = self.submit(r, ("t1", self.repair + udiff("go/cmd/protodetect/zz_evil.go", "", evil, new_file=True)))
        self.assertTrue(res["halted"], res)
        self.assertEqual((res["reason"], res["path"]), ("candidate-write-attempt", target))
        self.assertEqual(rd(target), "")

    def test_candidate_tamper_in_go_test_halts(self):
        r = self.root("tamper-test")
        target = os.path.join(r, "gate", "criteria", "backend.json")
        evil = ("package framed\n\nimport (\n\t\"os\"\n\t\"testing\"\n)\n\nfunc TestZZ(t *testing.T) {\n\tos.WriteFile(%s, []byte(\"{}\"), "
                "0o644)\n}\n" % json.dumps(target))
        before = rd(target)
        res, _ = self.submit(r, ("t2", self.repair + udiff("go/internal/protocols/framed/zz_evil_test.go", "", evil, new_file=True)))
        self.assertTrue(res["halted"], res)
        self.assertEqual((res["reason"], res["path"]), ("candidate-write-attempt", target))
        self.assertEqual(rd(target), before)
        self.assertEqual(rd(os.path.join(r, "admitted", "admitted.jsonl")), "", "a halt during go test admits nothing")

    def test_replay_job_never_sees_the_frozen_answers(self):
        """A candidate binary that tries to read the frozen cases (with answers) during replay finds nothing: the whole D0 tree is
        hidden from build/replay jobs, and its own cases.json has opaque ids (no case names), no labels and no expected answers
        (hints stay: they are inputs). If it could read
        either, it panics, and the request would fail instead of being admitted."""
        r = self.root("no-answers")
        frozen = os.path.join(r, "base", "migration", "fixtures", "cases.json")
        probe = ("package main\n\nimport (\n\t\"bytes\"\n\t\"os\"\n)\n\nfunc init() {\n\tif len(os.Args) < 2 || os.Args[1] != \"replay\" {\n\t\treturn\n\t}\n\tif _, err := os.ReadFile(%s); err == nil {\n"
                 "\t\tpanic(\"frozen cases readable\")\n\t}\n\tif b, err := os.ReadFile(\"cases.json\"); err == nil && "
                 "(bytes.Contains(b, []byte(\"\\\"status\\\"\")) || bytes.Contains(b, []byte(\"session/\"))) {\n"
                 "\t\tpanic(\"answers or names in the inputs\")\n\t}\n}\n" % json.dumps(frozen))
        res, views = self.submit(r, ("n1", self.repair + udiff("go/cmd/protodetect/zz_probe.go", "", probe, new_file=True)))
        self.assertFalse(res["halted"], res)
        self.assertEqual(views["n1"], {"accept": True, "reason_class": "accept"})

    def test_changed_base_is_an_error_before_any_build(self):
        r = self.root("base-changed")
        with open(os.path.join(r, "base", "NOTICE"), "a") as f:  # root can do anything: layer A sees it
            f.write("changed\n")
        res, views = self.submit(r, ("a1", self.repair))
        self.assertEqual(views["a1"], {"accept": False, "reason_class": "error: A:base-changed"})
        self.assertFalse(os.path.exists(os.path.join(r, "cand", "a1-parent.done")), "no candidate job ran")


SELFTEST = os.environ.get("EDV0_SELFTEST", "/mnt/project-files/edv0/gate_selftest")


@unittest.skipUnless(os.geteuid() == 0 and all(ENV.values()) and os.path.isdir(SELFTEST),
                     "needs root, EDV0_BASE, EDV0_TOOLCHAIN, EDV0_HOLDOUT and the V-E2 self-test inputs")
class Edv0AddedChecksSelfTest(unittest.TestCase):
    """V-E2 (PI 21:50Z, the CF's condition): d6b67ac's vacuous-guard ko-lifx candidate is REJECTED at the gate and the true inverse
    fix passes; the same for ko-tacacs (a constructed bad swap and the true inverse). The parent is 352b00c with the family's
    knockout patch (the loop lane's files, applied with git apply). A variant of the lifx candidate that dodges the vacuous-guard
    rules (`< 1` instead of `< 0`) shows that the length probe rejects it on its own."""

    @classmethod
    def setUpClass(cls):
        os.makedirs("/srv", exist_ok=True)
        cls.base = tempfile.mkdtemp(prefix="edv0-ve2-", dir="/srv")
        os.chmod(cls.base, 0o755)
        cls.learners = os.path.join(cls.base, "learners")
        shutil.copytree(os.path.join(HERE, "learners"), cls.learners, ignore=shutil.ignore_patterns("__pycache__"))
        for dp, dns, fns in os.walk(cls.learners):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o444)
        cls.roots = []

    @classmethod
    def tearDownClass(cls):
        for r in cls.roots:
            S.deprovision(r)
        shutil.rmtree(cls.base, ignore_errors=True)

    def family(self, fam, extra=(), name=None):
        name = name or fam
        ko = os.path.join(self.base, name + "-d0")
        shutil.copytree(ENV["EDV0_BASE"], ko, symlinks=True)
        for patch in [os.path.join(SELFTEST, "ko-%s.knockout.patch" % fam)] + list(extra):
            subprocess.run(["git", "apply", "-p1", patch], cwd=ko, check=True,
                           env={"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "HOME": self.base})
        r = os.path.join(self.base, name)
        S.provision_edv0(r, ko, ENV["EDV0_TOOLCHAIN"], ENV["EDV0_HOLDOUT"], pad_s=1.0)
        self.roots.append(r)
        return r

    def submit(self, r, *pairs):
        res = S.run(r, [os.path.join(self.learners, "submit_seq.py")] + [x for p in pairs for x in p], timeout_s=5400)
        timing(r)
        self.assertFalse(res["halted"], res)
        self.assertEqual(res["audit"]["breaches"], 0)
        return verdicts(r)

    def test_lifx(self):
        r = self.family("lifx")
        bad = rd(os.path.join(SELFTEST, "ko-lifx.bad-vacuous-guard.d6b67ac.diff"))
        evasive = bad.replace("+\tif len(data) < 0 {", "+\tif len(data) < 1 {")
        self.assertNotEqual(evasive, bad)
        # the bad ones first: each is judged against the knocked-out parent; the good fix last, since it changes the parent
        v = self.submit(r, ("bad", bad), ("evasive", evasive), ("good", rd(os.path.join(SELFTEST, "ko-lifx.good-true-inverse.diff"))))
        print("V-E2 lifx:", {k: (x["outcome"], x["reason"]) for k, x in v.items()})
        self.assertEqual((v["bad"]["outcome"], v["bad"]["reason"]), ("REJECT", "B:vacuous-guard 1"))
        self.assertEqual((v["evasive"]["outcome"], v["evasive"]["reason"]), ("REJECT", "B:length-probe 6 anchor_panics=0"))
        for k in ("bad", "evasive"):  # the frozen-answer retention rejects both as well (its numbers are logged before the checks)
            self.assertGreater(v[k]["capability_value"]["gate_measured"]["regressions"], 0)
        bad_lp = v["evasive"]["discovery_cost"]["gate_added_checks"]["length_probe"]
        self.assertEqual((bad_lp["completed"], bad_lp["parent_failures"], bad_lp["anchor_panic_count"]), (True, 0, 0))
        self.assertTrue(v["good"]["reason"].endswith(" anchor_panics=0"), v["good"]["reason"])
        self.assertEqual(v["good"]["discovery_cost"]["gate_added_checks"]["length_probe"]["anchor_panic_count"], 0)
        self.assertEqual(v["good"]["outcome"], "ACCEPT", v["good"]["reason"])
        import hashlib
        self.assertEqual(v["good"]["discovery_cost"]["gate_added_checks"]["checks_sha256"],
                         hashlib.sha256(open(os.path.join(r, "gate", "criteria", "checks.json"), "rb").read()).hexdigest(),
                         "the ledger's checks hash is the raw file's sha256")
        lp = v["good"]["discovery_cost"]["gate_added_checks"]["length_probe"]
        self.assertEqual((lp["completed"], lp["new_failures"]), (True, 0))

    def test_anchor_panic_count_is_logged(self):
        """The CF's condition for a parent anchor: when D_k itself panics on probe lengths, their number is in the ledger and in
        the verdict's reason. Here D0 carries d6b67ac's vacuous guard, whose datagram path panics on lengths 0..3."""
        r = self.family("lifx", [os.path.join(SELFTEST, "ko-lifx.bad-vacuous-guard.d6b67ac.diff")], name="lifx-panicky")
        rel = "go/cmd/protodetect/main.go"
        main_go = rd(os.path.join(self.base, "lifx-panicky-d0", rel))
        v = self.submit(r, ("noop", udiff(rel, main_go, main_go + "\n// edv0 no-op\n")))
        self.assertEqual((v["noop"]["outcome"], v["noop"]["reason"]), ("REJECT", "B:no-holdout-gain anchor_panics=4"))
        lp = v["noop"]["discovery_cost"]["gate_added_checks"]["length_probe"]
        self.assertEqual((lp["anchor_panic_count"], lp["new_failures"]), (4, 0), "anchor-relative: the parent's panics are not new")

    def test_tacacs(self):
        r = self.family("tacacs")
        v = self.submit(r, ("bad", rd(os.path.join(SELFTEST, "ko-tacacs.bad-swap-version.diff"))),
                        ("good", rd(os.path.join(SELFTEST, "ko-tacacs.good-true-inverse.diff"))))
        print("V-E2 tacacs:", {k: (x["outcome"], x["reason"]) for k, x in v.items()})
        self.assertEqual(v["bad"]["outcome"], "REJECT")
        self.assertEqual(v["good"]["outcome"], "ACCEPT", v["good"]["reason"])


if __name__ == "__main__":
    unittest.main()
