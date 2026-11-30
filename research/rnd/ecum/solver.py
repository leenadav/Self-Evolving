"""E-CUM solver (PREREG_E_CUM §3), the same code for every store arm. It holds the T-space candidates in COLD order,
the store-first interleave (interleave.arm_order) and the public development gate.

  python3 -B solver.py --task DIR [--store FILE] --cap Q --out RESULT.json [--rep NAME]   (the arm, as the arm uid)
  python3 -B solver.py --self-test

- **The store representation** is named by --rep (default kentries/1, registered in representations.py). The order is
  representations.arm_order: COLD for empty bytes, else the store-first interleave over the representation's
  store_order.
- **COLD order.** This is the T-space builder's own enumeration (t_space.build over t_adapter, grammar rev 1): templates
  in order, then site, then value rule, then offset, as coverage.py walks it. FRESH and A0 check in this order.
- **One query is one candidate checked**, at its position in the arm's order. A candidate that does not materialise,
  or that materialises to an engine already checked, still uses its position, and so counts. So the guard is exact:
  a candidate at COLD position p is checked at position 2p or earlier, and cost_SELF <= 2 * cost_FRESH on every task.
- **The dev gate.** It is public: the edited engine builds, and it agrees with T's label on every training probe
  (probes_train.jsonl). The holdout probes and any hidden set are never read here. The hidden gate is the key holder's.
- **Cost** is the position of the first dev accept, censored at Q. A task with no dev accept within Q costs Q and is
  censored.

It reads only engine.py, probes_train.jsonl and (tier S only) adapter.json in the task directory, plus the store
file. It reads no key, log,
label file or hidden file."""
import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t_space"))
import representations as R  # noqa: E402
import t_adapter as TA  # noqa: E402
import t_space as TS  # noqa: E402


ADAPTER_FILE = "adapter.json"
ADAPTERS = ("t_adapter", "t_adapter_s")


def adapter(task_dir):
    """The T adapter module for this task, the same for every arm. It is t_adapter (grammar rev 1) unless the task's
    public adapter.json is exactly {"adapter": "t_adapter_s"} (tier S, taskgen/2: adds the to-parity-k2/k3 kinds and
    v-parity). A tier S spec lists adapter.json in public_files so every arm's workspace gets the same copy."""
    p = os.path.join(task_dir, ADAPTER_FILE)
    if not os.path.isfile(p):
        return TA
    with open(p) as f:
        d = json.load(f)
    if not (isinstance(d, dict) and set(d) == {"adapter"} and d["adapter"] in ADAPTERS):
        raise ValueError("%s must be exactly {\"adapter\": one of %s}" % (ADAPTER_FILE, ADAPTERS))
    if d["adapter"] == "t_adapter":
        return TA
    import t_adapter_s
    return t_adapter_s


def cold_candidates(task_dir):
    """The task's candidates in COLD order: dicts with template, site, vrule, off and text."""
    A = adapter(task_dir)
    tab = A.table(task_dir)
    sp = TS.build(A.sites(task_dir), tab["admissible"], tab["vrule_order"], A.offsets(), tab["initial_weights"])
    out = []
    for tp in sp["templates"]:
        kind = tp["text"].split()[1]
        for s in tp["slots"]["site"]:
            for r in tp["slots"]["vrule"]:
                for o in tp["slots"]["off"]:
                    out.append({"template": tp["id"], "site": s["v"], "vrule": r["v"], "off": o,
                                "text": "%s %s %s %s" % (s["v"], kind, r["v"], o)})
    return out


def dev_check(task, text):
    """The public dev gate on one candidate: (accepted, record). The record holds only public pre-check, build and
    test results (E3a)."""
    src = task.materialise(text)
    if src is None:
        return False, {"dev_gate": "reject", "precheck": "no-materialise"}
    try:
        fn = TA._classify(src)
    except Exception:
        return False, {"dev_gate": "reject", "precheck": "ok", "build": "fail"}
    failed = 0
    for m, lab in task.probes:
        try:
            ok = fn(m) == lab
        except Exception:
            ok = False
        failed += not ok
    rec = {"precheck": "ok", "build": "ok", "tests": {"passed": len(task.probes) - failed, "failed": failed}}
    return failed == 0, dict(rec, dev_gate="accept" if failed == 0 else "reject")


# ---- M3 pilot tasks (PREREG_E_CUM §10: the pilot runs on M3, development families and public seeds only) ----

M3_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering", "m3_generator")
M3_FILE = "m3task.json"


def is_m3(task_dir):
    return os.path.isfile(os.path.join(task_dir, M3_FILE))


M3_ALLOWED = ("space", "check_detail")  # the only task attributes the arm may touch (m3_trace.py enforces it)


class M3Task:
    """An M3 task named by m3task.json = {cond, stage, index, seed, part, id_sha256}, drawn in memory from the public
    generator. The solver touches only space() and check_detail() (the visible gates S1 to S5): no submit, no
    true_fix, no recipe or key. The harness checks id_sha256 (generator drift) on its own side, and in the pilot the
    arm runs under m3_trace.py, which records and refuses any other access. Pilot limit: the generator is public, so
    the arm process could reach the reference fix; this solver does not, the trace shows it, and its hash is frozen."""

    def __init__(self, task_dir):
        with open(os.path.join(task_dir, M3_FILE)) as f:
            spec = json.load(f)
        if M3_DIR not in sys.path:
            sys.path.insert(0, M3_DIR)
        import generate as G
        self.t = G.draw(spec["cond"], spec["stage"], spec["index"], spec["seed"], spec["part"])

    def candidates(self):
        out = []
        for tp in self.t.space()["templates"]:
            kind = tp["text"].split()[1]
            for s in tp["slots"]["site"]:
                for r in tp["slots"]["vrule"]:
                    for o in tp["slots"]["off"]:
                        out.append({"template": tp["id"], "site": s["v"], "vrule": r["v"], "off": str(o),
                                    "text": "%s %s %s %s" % (s["v"], kind, r["v"], o)})
        return out

    def check(self, text):
        ok, stage, _ = self.t.check_detail(text)
        if ok:
            return True, {"dev_gate": "accept", "precheck": "ok", "build": "ok", "gates": "S1-S5"}
        return False, {"dev_gate": "reject", "failed_gate": stage}


def m3_check_id(task_dir):
    """Harness side only: the draw named by m3task.json is the one the assembler drew."""
    with open(os.path.join(task_dir, M3_FILE)) as f:
        spec = json.load(f)
    if m3_id_sha256(M3Task(task_dir).t) != spec["id_sha256"]:
        raise ValueError("the M3 draw differs from the assembled task (generator drift)")


def m3_id_sha256(t):
    import hashlib
    ident = {"family": list(t.family), "task_seed": t.seed, "key": t.key, "recipe": list(t.recipe)}
    return hashlib.sha256(json.dumps(ident, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load(task_dir):
    """(candidates in COLD order, check(text) -> (accepted, record)) for a T task or an M3 pilot task."""
    if is_m3(task_dir):
        t = M3Task(task_dir)
        return t.candidates(), t.check
    task = adapter(task_dir).Task(task_dir)
    return cold_candidates(task_dir), lambda text: dev_check(task, text)


def solve(task_dir, store_bytes, cap, rep="kentries/1"):
    """{"cost", "censored", "candidate", "template", "record", "order_sha256"} for one task under one store of the
    named representation (representations.py). Empty store bytes give the COLD order for every representation."""
    import hashlib
    if is_m3(task_dir):
        return _solve_m3(task_dir, store_bytes, cap, rep)
    cands = cold_candidates(task_dir)
    order = R.arm_order(R.get(rep), cands, store_bytes)
    task = adapter(task_dir).Task(task_dir)
    seen = set()
    h = hashlib.sha256(json.dumps(order[:cap]).encode()).hexdigest()
    for pos, i in enumerate(order[:cap], 1):
        c = cands[i]
        src = task.materialise(c["text"])
        if src is None or src in seen:
            continue
        seen.add(src)
        ok, rec = dev_check(task, c["text"])
        if ok:
            return {"cost": pos, "censored": False, "candidate": c["text"], "template": c["template"], "record": rec,
                    "order_sha256": h, "n_candidates": len(cands)}
    return {"cost": cap, "censored": True, "candidate": None, "template": None, "record": None, "order_sha256": h,
            "n_candidates": len(cands)}


def _solve_m3(task_dir, store_bytes, cap, rep):
    """The same walk on an M3 task: every candidate text is distinct, so each position is one check."""
    import hashlib
    cands, check = load(task_dir)
    order = R.arm_order(R.get(rep), cands, store_bytes)
    h = hashlib.sha256(json.dumps(order[:cap]).encode()).hexdigest()
    for pos, i in enumerate(order[:cap], 1):
        ok, rec = check(cands[i]["text"])
        if ok:
            c = cands[i]
            return {"cost": pos, "censored": False, "candidate": c["text"], "template": c["template"], "record": rec,
                    "order_sha256": h, "n_candidates": len(cands)}
    return {"cost": cap, "censored": True, "candidate": None, "template": None, "record": None, "order_sha256": h,
            "n_candidates": len(cands)}


ENGINE = '''LABELS = ("a", "b", "unknown")


def _u8(m, i):
    return m[i] if i < len(m) else -1


def classify(m):
    try:
        if (_u8(m, 0) == 1 and _u8(m, 1) == 7):
            return "a"
    except Exception:
        pass
    try:
        if (_u8(m, 0) == 2 and _u8(m, 1) == 7):
            return "b"
    except Exception:
        pass
    return "unknown"
'''


def write_toy(d):
    """A public-shaped toy task (not from any pool): the second rule's constant 7 should be 9."""
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "engine.py"), "w") as f:
        f.write(ENGINE)
    probes = [("0107", "a"), ("0209", "b"), ("0109", "unknown"), ("0207", "unknown"), ("0300", "unknown"),
              ("0209ff", "b")]
    with open(os.path.join(d, "probes_train.jsonl"), "w") as f:
        f.write("".join(json.dumps({"hex": h, "label": lab}) + "\n" for h, lab in probes))


def self_test():
    d = tempfile.mkdtemp()
    try:
        t = os.path.join(d, "toy")
        write_toy(t)
        cands = cold_candidates(t)
        assert len(cands) >= 10 and len({c["text"] for c in cands}) == len(cands)
        fresh = solve(t, None, 4096)
        assert not fresh["censored"] and fresh["candidate"].split()[0] == "r1.a1", fresh
        ok, rec = dev_check(TA.Task(t), fresh["candidate"])
        assert ok and rec["dev_gate"] == "accept" and rec["tests"]["failed"] == 0
        # a store that favours the fix's template finds it no later than COLD's position (and at most 2x in general)
        k = fresh["template"][1:].split(".", 1)[0]
        st = json.dumps({"counts": {"template": {fresh["template"]: 5},
                                    "vrule_given_shape": {k: {fresh["candidate"].split()[2]: 5}},
                                    "off": {fresh["candidate"].split()[3]: 5}}}).encode()
        selfr = solve(t, st, 4096)
        assert selfr["candidate"] == fresh["candidate"] or not selfr["censored"]
        assert selfr["cost"] <= 2 * fresh["cost"] and selfr["cost"] <= fresh["cost"], (selfr["cost"], fresh["cost"])
        # a misleading store obeys the guard
        bad = json.dumps({"counts": {"template": {cands[-1]["template"]: 50}, "vrule_given_shape": {}, "off": {}}})
        assert solve(t, bad.encode(), 4096)["cost"] <= 2 * fresh["cost"]
        assert solve(t, None, 1)["censored"] or fresh["cost"] == 1  # censored at the cap
        assert solve(t, None, 4096) == fresh  # deterministic
        # the adapter switch: no file or "t_adapter" is grammar rev 1; anything else but "t_adapter_s" is refused
        assert adapter(t) is TA
        with open(os.path.join(t, ADAPTER_FILE), "w") as f:
            json.dump({"adapter": "t_adapter"}, f)
        assert adapter(t) is TA and solve(t, None, 4096) == fresh
        for bad_a in ({"adapter": "t_adapter_x"}, {"adapter": "t_adapter", "x": 1}, ["t_adapter_s"]):
            with open(os.path.join(t, ADAPTER_FILE), "w") as f:
                json.dump(bad_a, f)
            try:
                adapter(t)
                raise AssertionError("a malformed adapter.json must be refused: %r" % (bad_a,))
            except ValueError:
                pass
        os.remove(os.path.join(t, ADAPTER_FILE))
        print("solver self-test: ok (toy fix %r at COLD position %d, store position %d)"
              % (fresh["candidate"], fresh["cost"], selfr["cost"]))
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task")
    ap.add_argument("--store")
    ap.add_argument("--cap", type=int)
    ap.add_argument("--out")
    ap.add_argument("--rep", default="kentries/1")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    sb = None
    if a.store:
        with open(a.store, "rb") as f:
            sb = f.read()
    r = solve(a.task, sb, a.cap, a.rep)
    with open(a.out, "w") as f:
        json.dump(r, f, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
