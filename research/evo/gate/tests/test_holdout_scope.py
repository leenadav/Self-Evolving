"""Holdout scope v2 (backend/holdout_scope.py) and the flags-off identity of the EDv0 backend, with no root, Go or sandbox.

The backend runs as a script against a synthetic gate root: a tiny base tree (a stand-in parity comparator and frozen cases), a
D0 go/ tree with a content pack, and a stub broker_client that answers build-replay, probe and test jobs from a scenario file.
The stub sees exactly what a sandboxed job sees (the inputs-only cases.json under opaque ids), so it also records that file.

1. Flags-off identity: for each v1 scenario, the main-branch backend (fixtures/edv0_backend_v1.py, pinned by sha256 to main at
   51f140d) and this branch's backend print the same verdict line and write byte-identical metrics.
2. v2 behaviour: exclusion checks (ERROR on a wrong shape), own-input rows credited at label level, label-level retention, the
   empty-F-holdout reject, and that the job input carries neither labels, the F token nor real case ids.
3. The finding behind v2: under v1, a correct new profile on a family's frozen cases is REJECT B:retention.
The real-backend evidence (13 rows, isolation tests) is tests/e2e_edv0_backend.py and test_gate_isolation.py, unchanged.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(os.path.dirname(HERE), "backend")
V1 = os.path.join(HERE, "fixtures", "edv0_backend_v1.py")
V1_SHA = "727ef1249ddbed3a333f0e4147b140d33a04f1076027e81c077940624df862a8"  # main 51f140d..f1cafdd backend/edv0_backend.py
sys.path.insert(0, BACKEND)
import holdout_scope as hs  # noqa: E402

SALT = b"salt-1-0123456789abcdef"  # the opaque-id salt, held in gate/private only

COMPARE = '''import json
def load(p):
    with open(p) as f:
        return json.load(f)
def load_gaps(p):
    return {}
def family_of(label):
    return str(label).split("/", 1)[0]
def compare(cases_doc, results_doc, deltas, gaps=None):
    res = results_doc["results"]
    rep = {"mismatched": [], "unexpected_gaps": [], "missing": []}
    for c in cases_doc["cases"]:
        if c["id"] not in res:
            rep["missing"].append(c["id"])
        elif json.dumps(res[c["id"]], sort_keys=True) != json.dumps(c["expected"], sort_keys=True):
            rep["mismatched"].append({"id": c["id"]})
    return rep
'''

BROKER = '''import base64, json, os
def _b(x):
    return base64.b64encode(json.dumps(x).encode()).decode()
def call(broker, rid, files, argv, timeout_s=None, collect=None, view=None):
    sc = json.load(open(os.environ["HS_SCENARIO"]))
    mode = argv[argv.index("--mode") + 1]
    n_parent = int(argv[argv.index("--parent-diffs") + 1])
    side = "cand" if len(json.loads(files["diffs.json"])) > n_parent else "parent"
    out = {"attempts": [], "exit": 0, "cpu_s": 0.5, "collected": {"status.json": _b({"ok": True, "wall_s": {"replay": 1.0}})}}
    if mode == "build-replay":
        with open(os.environ["HS_SEEN"], "a") as f:
            f.write(files["cases.json"] + "\\n")
        doc = json.loads(files["cases.json"])
        res = {}
        for c in doc["cases"]:
            key = (c.get("chunks") or [c.get("payload")])[0]
            res[c["id"]] = sc["answers"][key][side]
        out["collected"]["replay.json"] = _b({"results": res})
    elif mode == "probe":
        env = json.loads(argv[argv.index("--probe-env") + 1])
        out["collected"]["probe.json"] = _b({"lmax": env["EDV0_PROBE_LMAX"], "seed": env["EDV0_PROBE_SEED"], "calls": 1,
                                             "failures": []})
    elif mode == "test":
        out["collected"]["tests.json"] = _b({"results": sc["tests"][side]})
    return out
'''

DIFF = ("diff --git a/go/internal/x/x.go b/go/internal/x/x.go\n--- a/go/internal/x/x.go\n+++ b/go/internal/x/x.go\n"
        "@@ -1,3 +1,3 @@\n package x\n-const Port = 1\n+const Port = 2\n")


def ans(lab, why="validated"):
    if lab is None:
        return {"final": {"status": "unknown", "application_protocol": None, "reason": "none"}}
    return {"final": {"status": "identified", "application_protocol": lab, "reason": why}}


def case(cid, lab, hexv, expected):
    return {"id": cid, "kind": "datagram", "label": lab, "payload": hexv, "config": {}, "hint": None, "expected": expected}


def wr(p, t, mode="w"):
    with open(p, mode) as f:
        f.write(t)


def rd(p, mode="r"):
    with open(p, mode) as f:
        return f.read()


def tree_sha(top):
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(top):
        dns.sort()
        for n in sorted(fns):
            p = os.path.join(dp, n)
            with open(p, "rb") as f:
                h.update(("F %s %s\n" % (os.path.relpath(p, top), hashlib.sha256(f.read()).hexdigest())).encode())
    return h.hexdigest()


# Frozen cases: alpha (2 cases, the knocked-out family A), beta (1), fam (2, the family F to be excluded in v2).
CASES = [case("d/a1", "alpha", "a1a1", ans("alpha")), case("d/a2", "alpha", "a2a2", ans("alpha")),
         case("d/b1", "beta", "b1b1", ans("beta")), case("d/f1", "fam/1", "f1f1", ans("fam/1", "F frame validated")),
         case("d/f2", "fam/2", "f2f2", ans("fam/2", "F frame validated"))]


class Gate:
    def __init__(self, td, backend, crit_extra=None, holdout=(), exclude=None, answers=None, tests=None, scope_extra=None):
        self.td = td
        root = os.path.join(td, "root")
        for d in ("base/migration/parity", "base/migration/fixtures", "d0/go/internal/content", "toolchain", "admitted",
                  "gate/criteria", "gate/private", "gate/bin", "gate/work/req"):
            os.makedirs(os.path.join(root, d), exist_ok=True)
        def w(p, t):
            wr(os.path.join(root, p), t)
        w("base/migration/parity/compare.py", COMPARE)
        w("base/migration/parity/deltas.json", "{}")
        w("base/migration/parity/gaps.json", "{}")
        w("base/migration/fixtures/cases.json", json.dumps({"schema": 1, "reference": "x", "cases": CASES}))
        w("d0/go/internal/content/pack.json", '{"pack": 1}')
        w("toolchain/VERSION", "go-test")
        w("admitted/admitted.jsonl", "")
        for n in ("cand_job.py", "lengthprobe_test.go", "vacuous_guard.py", "diff_scope.py", "holdout_scope.py"):
            shutil.copy(os.path.join(BACKEND, n), os.path.join(root, "gate/bin", n))
        w("gate/bin/broker_client.py", BROKER)
        shutil.copy(os.path.join(BACKEND, "checks.json"), os.path.join(root, "gate/criteria/checks.json"))
        crit = {"base_tree_sha256": tree_sha(os.path.join(root, "base")), "d0_tree_sha256": tree_sha(os.path.join(root, "d0")),
                "toolchain_tree_sha256": tree_sha(os.path.join(root, "toolchain")), "min_holdout_gain": 1, "go_test": True,
                "holdout_file": "holdout.jsonl"}
        if exclude is not None:  # v2 (GATE-PRIV-1): every scope parameter in private/scope.json, only flag + hash public
            raw = json.dumps(exclude).encode()
            wr(os.path.join(root, "gate/private/exclude.json"), raw, "wb")
            scope = {"holdout_file": "holdout.jsonl", "exclude_file": "exclude.json", "exclude_sha256": hashlib.sha256(raw).hexdigest(),
                     "exclude_min": 2, "f_label": "T7", "opaque_salt": SALT.decode(), "f_holdout_min": 2, "neg_min": 2, "dev_min": 1}
            scope.update(scope_extra or {})
            sraw = json.dumps(scope, sort_keys=True).encode()
            wr(os.path.join(root, "gate/private/scope.json"), sraw, "wb")
            del crit["holdout_file"]
            crit.update({"holdout_scope": "v2", "scope_file": "scope.json", "scope_sha256": hashlib.sha256(sraw).hexdigest()})
        crit.update(crit_extra or {})
        w("gate/criteria/backend.json", json.dumps(crit))
        w("gate/private/holdout.jsonl", "".join(json.dumps(x) + "\n" for x in holdout))
        w("gate/work/request.json", json.dumps({"request_id": "r1", "diff": DIFF}))
        self.scenario = os.path.join(td, "scenario.json")
        wr(self.scenario, json.dumps({"answers": answers,
                                      "tests": tests or {"parent": {"p/T": "pass"}, "cand": {"p/T": "pass"}}}))
        self.root, self.backend = root, backend

    def run(self):
        g = os.path.join(self.root, "gate")
        seen = os.path.join(self.td, "seen.jsonl")
        env = dict(os.environ, HS_SCENARIO=self.scenario, HS_SEEN=seen)
        p = subprocess.run([sys.executable, "-I", "-B", self.backend, "--request", os.path.join(g, "work/request.json"),
                            "--criteria", os.path.join(g, "criteria"), "--private", os.path.join(g, "private"),
                            "--metrics", os.path.join(g, "work/metrics.json"), "--broker", "none", "--bin",
                            os.path.join(g, "bin"), "--work", os.path.join(g, "work/req")],
                           env=env, capture_output=True, text=True, timeout=120)
        mp = os.path.join(g, "work/metrics.json")
        metrics = rd(mp, "rb") if os.path.exists(mp) else b""
        seen_docs = [json.loads(x) for x in rd(seen).splitlines()] if os.path.exists(seen) else []
        return p.stdout.splitlines()[0] if p.stdout else "STDERR " + p.stderr[-400:], p.returncode, metrics, seen_docs


def answers(**over):
    """parent knows beta and fam; alpha is knocked out on the parent (unknown). over: payload -> (parent, cand)."""
    a = {"a1a1": (ans(None), ans(None)), "a2a2": (ans(None), ans(None)), "b1b1": (ans("beta"), ans("beta")),
         "f1f1": (ans("fam/1", "F frame validated"),) * 2, "f2f2": (ans("fam/2", "F frame validated"),) * 2}
    a.update(over)
    return {k: {"parent": v[0], "cand": v[1]} for k, v in a.items()}


V1_HOLD = [{"input_id": "x", "label": "alpha", "source": "cases.json id=d/a1"}]
V1_SCENARIOS = {
    "accept-repair": dict(answers=answers(a1a1=(ans(None), ans("alpha")), a2a2=(ans(None), ans("alpha")))),
    "retention": dict(answers=answers(a1a1=(ans(None), ans("alpha")), b1b1=(ans("beta"), ans("gamma")))),
    "no-gain": dict(answers=answers()),
    "go-test": dict(answers=answers(a1a1=(ans(None), ans("alpha"))), tests={"parent": {"p/T": "pass"}, "cand": {"p/T": "fail"}}),
}


class FlagsOffIdentity(unittest.TestCase):
    def test_fixture_is_main(self):
        with open(V1, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), V1_SHA, "the v1 fixture must stay main's backend")

    def test_identical_verdicts_and_metrics(self):
        for name, kw in V1_SCENARIOS.items():
            outs = []
            for backend in (V1, os.path.join(BACKEND, "edv0_backend.py")):
                with tempfile.TemporaryDirectory() as td:
                    outs.append(Gate(td, backend, holdout=V1_HOLD, **kw).run())
            self.assertEqual(outs[0][:3], outs[1][:3], name)
            self.assertTrue(outs[0][2], name + ": metrics written")
            self.assertNotIn("STDERR", outs[0][0], name)

    def test_expected_v1_verdicts(self):
        want = {"accept-repair": "ACCEPT", "retention": "REJECT B:retention 1", "no-gain": "REJECT B:no-holdout-gain",
                "go-test": "REJECT B:go-test 1"}
        for name, kw in V1_SCENARIOS.items():
            with tempfile.TemporaryDirectory() as td:
                line = Gate(td, os.path.join(BACKEND, "edv0_backend.py"), holdout=V1_HOLD, **kw).run()[0]
            self.assertTrue(line.startswith(want[name]), (name, line))

    def test_unknown_scope_value_is_error(self):
        with tempfile.TemporaryDirectory() as td:
            line = Gate(td, os.path.join(BACKEND, "edv0_backend.py"), holdout=V1_HOLD, answers=answers(),
                        crit_extra={"holdout_scope": "v3"}).run()[0]
        self.assertEqual(line, "ERROR A:holdout-scope-unknown")


def own(payload, label, split="holdout"):
    return {"input": {"kind": "datagram", "payload": payload, "config": {}, "hint": None}, "label": label, "split": split}


# v2: family fam (d/f1, d/f2) is removed entirely and excluded; F's own rows carry token T7; negatives are beta-like decoys.
V2_HOLD = [own("e1e1", "T7"), own("e2e2", "T7"), own("e3e3", "beta"), own("e4e4", "!unknown"), own("e5e5", "T7", "dev")]


def v2_answers(**over):
    a = answers(f1f1=(ans(None), ans(None)), f2f2=(ans(None), ans(None)),
                e1e1=(ans(None), ans(None)), e2e2=(ans(None), ans(None)), e3e3=(ans("beta"), ans("beta")),
                e4e4=(ans(None), ans(None)), e5e5=(ans(None), ans(None)))
    a.update({k: {"parent": v[0], "cand": v[1]} for k, v in over.items()})
    return a


class ScopeV2(unittest.TestCase):
    B = os.path.join(BACKEND, "edv0_backend.py")

    def run_v2(self, exclude=("d/f1", "d/f2"), holdout=V2_HOLD, **over):
        with tempfile.TemporaryDirectory() as td:
            return Gate(td, self.B, holdout=holdout, exclude=list(exclude), answers=v2_answers(**over)).run()

    def test_new_family_credited(self):
        line, code, metrics, seen = self.run_v2(e1e1=(ans(None), ans("T7", "own")), e2e2=(ans(None), ans("T7", "own")),
                                                e5e5=(ans(None), ans("T7", "own")))
        self.assertTrue(line.startswith("ACCEPT"), line)
        m = json.loads(metrics)
        self.assertEqual(m["capability_value"]["holdout_gain"], 2)
        hsm = m["capability_value"]["holdout_scope"]
        self.assertEqual((hsm["f_tp"], hsm["f_fp"], hsm["f_holdout_rows"], hsm["neg_rows"], hsm["dev_rows"], hsm["excluded_cases"]),
                         (2, 0, 2, 2, 1, 2))
        blob = json.dumps(seen)
        for secret in ("T7", "d/f1", "d/a1", "beta", "alpha", SALT.decode()):
            self.assertNotIn(secret, blob, "the sandboxed job never sees labels, the token, real ids or the salt")
        self.assertNotIn("f1f1", blob, "excluded frozen cases leave the replay input")

    def test_false_f_label_on_negative_rejected(self):
        line = self.run_v2(e1e1=(ans(None), ans("T7")), e3e3=(ans("beta"), ans("T7")))[0]
        self.assertTrue(line.startswith("REJECT B:holdout-retention 1"), line)

    def test_dev_row_to_wrong_label_rejected(self):
        line = self.run_v2(e1e1=(ans(None), ans("T7")), e5e5=(ans(None), ans("gamma")))[0]
        self.assertTrue(line.startswith("REJECT B:holdout-retention 1"), line)

    def test_minimums_checked_before_gain(self):
        """KH R1: one F holdout row with gain 1 never passes; every minimum is checked before any replay."""
        one_f = [own("e1e1", "T7"), own("e3e3", "beta"), own("e4e4", "!unknown"), own("e5e5", "T7", "dev")]
        line, _, _, seen = self.run_v2(holdout=one_f, e1e1=(ans(None), ans("T7")))
        self.assertEqual(line, "ERROR A:holdout-f-below-min")
        self.assertEqual(seen, [], "no replay job ran")
        self.assertEqual(self.run_v2(holdout=V2_HOLD[:3] + V2_HOLD[4:])[0], "ERROR A:holdout-neg-below-min")
        self.assertEqual(self.run_v2(holdout=V2_HOLD[:4])[0], "ERROR A:holdout-dev-below-min")
        no_f = [own("e3e3", "beta"), own("e4e4", "!unknown"), own("e5e5", "T7", "dev")]
        self.assertEqual(self.run_v2(holdout=no_f)[0], "ERROR A:holdout-f-below-min")

    def test_retention_reason_carries_only_the_count(self):
        """KH R2: B:holdout-retention puts the count n, never a row key, in anything learner-visible."""
        line, _, metrics, _ = self.run_v2(e1e1=(ans(None), ans("T7")), e3e3=(ans("beta"), ans("T7")),
                                          e4e4=(ans(None), ans("T7")))
        self.assertRegex(line, r"^REJECT B:holdout-retention 2 anchor_panics=\d+$")
        self.assertNotRegex(line, r"h\d{6}")
        sys.path.insert(0, os.path.dirname(HERE))
        import gate_server
        view = gate_server.Gate.learner_view(*line.split(" ", 1))
        self.assertEqual(view, (False, "reject: rejected by B"))
        self.assertEqual(len(json.loads(metrics)["capability_value"]["holdout_scope"]["regressed"]), 2, "the row keys stay in the gate-side ledger")

    def test_no_gain_still_rejected(self):
        self.assertTrue(self.run_v2()[0].startswith("REJECT B:no-holdout-gain"))

    def test_exclusion_shapes_are_errors(self):
        self.assertEqual(self.run_v2(exclude=("d/f1",))[0], "ERROR A:exclude-incomplete")
        self.assertEqual(self.run_v2(exclude=("d/f1", "d/f2", "d/b1"))[0], "ERROR A:exclude-not-one-family")
        self.assertEqual(self.run_v2(exclude=("d/a1", "d/a2", "d/zz"))[0], "ERROR A:exclude-unknown-id")

    def test_retention_still_exact_on_other_families(self):
        line = self.run_v2(e1e1=(ans(None), ans("T7")), b1b1=(ans("beta"), ans("beta", "other words")))[0]
        self.assertTrue(line.startswith("REJECT B:retention 1"), line)


    def test_token_collision_and_token_in_parent_are_errors(self):
        """CF(1): F's token may not be a frozen label or share its family, and the parent must never emit it."""
        with tempfile.TemporaryDirectory() as td:
            line = Gate(td, self.B, holdout=V2_HOLD, exclude=["d/f1", "d/f2"], answers=v2_answers(),
                        scope_extra={"f_label": "beta"}).run()[0]
        self.assertEqual(line, "ERROR A:f-label-collides")
        self.assertEqual(self.run_v2(e4e4=(ans("T7"), ans("T7")))[0], "ERROR A:f-label-in-parent")

    def gate_line(self, **kw):
        with tempfile.TemporaryDirectory() as td:
            return Gate(td, self.B, holdout=V2_HOLD, exclude=["d/f1", "d/f2"], answers=v2_answers(), **kw).run()[0]

    def test_scope_parameters_only_from_private_and_hash_frozen(self):
        """GATE-PRIV-1 (H11, KH 09:04Z): criteria/ is learner-readable, so any scope parameter there is refused, and the private
        scope file must match the hash in the criteria and hold exactly the private keys."""
        for k, v in (("opaque_salt", SALT.decode()), ("f_label", "T7"), ("exclude_file", "exclude.json"), ("holdout_file", "x"),
                     ("neg_min", 2), ("exclude_min", 2), ("dev_min", 1), ("f_holdout_min", 2), ("exclude_sha256", "0" * 64)):
            self.assertEqual(self.gate_line(crit_extra={k: v}), "ERROR A:private-key-in-criteria", k)
        self.assertEqual(self.gate_line(crit_extra={"scope_sha256": "0" * 64}), "ERROR A:scope-changed")
        self.assertEqual(self.gate_line(crit_extra={"scope_file": "missing.json"}), "ERROR A:holdout-scope-config")
        self.assertEqual(self.gate_line(scope_extra={"opaque_salt": "short"}), "ERROR A:salt-too-short")
        self.assertEqual(self.gate_line(scope_extra={"extra": 1}), "ERROR A:scope-shape")
        good = {k: 1 for k in hs.PRIVATE_KEYS}
        for raw, code in ((b"not json", "scope-shape"), (json.dumps(dict(good, opaque_salt="x" * 16)).encode(), None)):
            if code is None:
                self.assertEqual(hs.load_private(raw, hashlib.sha256(raw).hexdigest(), {})["opaque_salt"], "x" * 16)
                continue
            with self.assertRaises(hs.ScopeError) as e:
                hs.load_private(raw, hashlib.sha256(raw).hexdigest(), {})
            self.assertEqual(e.exception.code, code)

    def test_supervisor_puts_no_scope_parameter_in_criteria(self):
        """provision_edv0 needs root (tests/test_gate_isolation.py runs it for real); this pins its source as well."""
        src = rd(os.path.join(os.path.dirname(HERE), "supervisor.py"))
        self.assertIn('scope_crit = {"holdout_scope": "v2", "scope_file": PRIV_SCOPE, "scope_sha256": hashlib.sha256(sraw).hexdigest()}',
                      src)
        self.assertIn("**pub_holdout,", src)
        self.assertIn("pub_holdout = {}", src)

    def test_row_keys_never_reach_a_learner_visible_path(self):
        """CF(4): the own-row keys live in the backend's metrics (state/work/<rid>, gate-private) and, through capability_value,
        in the gate-private ledger; the learner's view is only {accept, reason_class}."""
        line, _, metrics, _ = self.run_v2(e1e1=(ans(None), ans("T7")), e3e3=(ans("beta"), ans("T7")))
        keys = json.loads(metrics)["capability_value"]["holdout_scope"]["regressed"]
        self.assertTrue(keys)
        sys.path.insert(0, os.path.dirname(HERE))
        import gate_server
        accept, cls = gate_server.Gate.learner_view(*line.split(" ", 1))
        view = json.dumps({"accept": accept, "reason_class": cls})
        for k in keys:
            self.assertNotIn(k, view)
        src = rd(os.path.join(os.path.dirname(HERE), "gate_server.py"))
        # every view write is the {accept, reason_class} pair (or the HALT record): no metrics field reaches view/
        self.assertEqual(src.count("write_atomic(self.view"), 2)
        self.assertIn('self.release(started, fname, {"accept": accept, "reason_class": cls})', src)
        self.assertIn('write_atomic(self.view, "HALT", canon({"accept": False, "reason_class": "gate-halted"}), 0o444)', src)
        self.assertIn('metrics = os.path.join(work, "metrics.json")', src)
        self.assertIn('work = os.path.join(self.state, "work", rid)', src)


class V1Finding(unittest.TestCase):
    def test_v1_rejects_correct_new_profile_on_frozen_family(self):
        """Family fam knocked out entirely on the parent; the candidate labels its frozen cases right, with its own reason."""
        a = answers(f1f1=(ans(None), ans("fam/1", "own profile")), f2f2=(ans(None), ans("fam/2", "own profile")))
        hold = [{"input_id": "x", "label": "fam/1", "source": "id=d/f1"}]
        with tempfile.TemporaryDirectory() as td:
            line = Gate(td, os.path.join(BACKEND, "edv0_backend.py"), holdout=hold, answers=a).run()[0]
        self.assertTrue(line.startswith("REJECT B:retention 2"), line)


class Pure(unittest.TestCase):
    def test_module_self_test(self):
        hs.self_test()


if __name__ == "__main__":
    unittest.main()
