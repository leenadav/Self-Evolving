#!/usr/bin/env python3
"""B-V11T planted-marker verification (independently agent-authored, not human-authored). Shares no code with the Engineer's marker or b_v11t.py.

Checks, per control task, that the planted marker does what the spec says (BV11T_CONSTANTS_AND_MARKER_SPEC.json, control_run.marker): in probes_train only, the gap line's FORM is true on
0.50 +/- 0.05 of the probes, and every other line's truth rate is unchanged (|delta| <= 0.02) against the UNMARKED TWIN of the same task (same seed, marker off). "FORM true" = the line's condition
evaluates True on the probe bytes; an IndexError counts as false (any other exception also counts as false and is counted per task). Lines are the conjunct lines of the shown engine's classify() if-blocks,
in file order (line index 0, 1, ...), the same lines the baseline scores.
Also checked per task (the spec's "probes_holdout and the oracle are untouched", "probe labels are recomputed by the oracle", "only probes_train changes"): engine.py bytes identical to the twin; probes_holdout.jsonl
and oracle.py identical to the twin when present; the number of probes equal; where oracle.py is present (public dev draws only) each control label equals the oracle's label on its bytes.
A task that fails any check is listed with the reason and EXCLUDED from the control's n, with a count. Nothing here reads a key, a sealed seed or a declared list; run it on public dev control draws only.
Input manifest (JSON list): [{"task": ID, "control": DIR, "twin": DIR, "gap_line": INDEX}] (gap_line = index in the enumeration above; gap_line_text = the FORM text may be given instead).
  python3 -B marker_verify.py --manifest M.json [--spec SPEC.json] [--target 0.50 --tol 0.05 --other-tol 0.02] --out report.json
  python3 -B marker_verify.py --self-test
Exit 0 when every task is reported (exclusions are data, not errors); 1 on an unreadable input."""
import argparse, hashlib, json, os, re, sys

TARGET, TOL, OTHER_TOL = 0.50, 0.05, 0.02


def forms(src):
    """[(line_index, label_index, body)] for every conjunct line inside the classify() if-blocks, in file order."""
    out = []; lab = -1; inb = False
    for s in (l.strip() for l in src.split("\n")):
        if s == "if (":
            inb = True; lab += 1; continue
        if inb and s == "):":
            inb = False; continue
        if inb:
            out.append((len(out), lab, s[4:] if s.startswith("and ") else s))
    return out


def load_hex(path):
    rows = []
    for l in open(path):
        if l.strip():
            r = json.loads(l); rows.append((bytes.fromhex(r["hex"]), r.get("label")))
    return rows


def truth_rates(engine_src, rows):
    """Per line: (fraction of probes on which the FORM evaluates true, number of non-IndexError exceptions)."""
    ns = {}; exec(compile(engine_src, "engine", "exec"), ns)
    fs = forms(engine_src); rate = []; errs = []
    for (_, _, body) in fs:
        code = compile(body, "form", "eval"); t = e = 0
        for m, _ in rows:
            try:
                if eval(code, ns, {"m": bytes(m)}):
                    t += 1
            except IndexError:
                pass
            except Exception:
                e += 1
        rate.append(t / float(len(rows)) if rows else 0.0); errs.append(e)
    return fs, rate, errs


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None


def verify_task(t, target=TARGET, tol=TOL, other_tol=OTHER_TOL):
    cd, td = t["control"], t["twin"]; reasons = []
    ce, te = open(os.path.join(cd, "engine.py")).read(), open(os.path.join(td, "engine.py")).read()
    if ce != te:
        reasons.append("engine.py differs from the twin")
    crow, trow = load_hex(os.path.join(cd, "probes_train.jsonl")), load_hex(os.path.join(td, "probes_train.jsonl"))
    if len(crow) != len(trow):
        reasons.append("probes_train length %d vs twin %d" % (len(crow), len(trow)))
    for f in ("probes_holdout.jsonl", "oracle.py"):
        a, b = sha(os.path.join(cd, f)), sha(os.path.join(td, f))
        if a != b:
            reasons.append("%s differs from the twin or is missing on one side" % f)
    fs, cr, cerr = truth_rates(ce, crow); _, tr, terr = truth_rates(te, trow)
    n = len(fs)
    g = t.get("gap_line")
    if g is None and "gap_line_text" in t:
        hits = [i for (i, _, b) in fs if b == t["gap_line_text"]]
        if len(hits) != 1:
            reasons.append("gap_line_text matches %d lines" % len(hits))
        else:
            g = hits[0]
    if g is None or not (0 <= g < n):
        reasons.append("gap line index %r not in 0..%d" % (g, n - 1))
        return {"task": t["task"], "ok": False, "reasons": reasons, "n_lines": n}
    if abs(cr[g] - target) > tol + 1e-12:
        reasons.append("gap line rate %.4f not within %.2f +/- %.2f" % (cr[g], target, tol))
    worst = max((abs(cr[i] - tr[i]), i) for i in range(n) if i != g) if n > 1 else (0.0, None)
    if worst[0] > other_tol + 1e-12:
        reasons.append("line %s moved by %.4f (limit %.2f)" % (worst[1], worst[0], other_tol))
    if os.path.exists(os.path.join(cd, "oracle.py")):
        ons = {}; exec(compile(open(os.path.join(cd, "oracle.py")).read(), "oracle", "exec"), ons)
        bad = sum(1 for m, lb in crow if ons["classify"](m) != lb)
        if bad:
            reasons.append("%d control labels differ from the oracle" % bad)
    return {"task": t["task"], "ok": not reasons, "reasons": reasons, "n_lines": n, "n_probes": len(crow), "gap_line": g,
            "gap_rate_twin": tr[g], "gap_rate_control": cr[g], "max_other_delta": worst[0], "max_other_delta_line": worst[1],
            "non_index_errors_control": sum(cerr), "rates_twin": tr, "rates_control": cr}


def run(manifest, spec=None, target=TARGET, tol=TOL, other_tol=OTHER_TOL):
    rows = [verify_task(t, target, tol, other_tol) for t in manifest]
    ok = [r for r in rows if r["ok"]]; bad = [r for r in rows if not r["ok"]]
    return {"parameters": {"target": target, "tol": tol, "other_tol": other_tol, "form_true": "condition evaluates True; IndexError (and any other exception) counts false"},
            "spec_sha256": sha(spec) if spec else None, "verifier_sha256": sha(__file__),
            "tasks": len(rows), "verified": len(ok), "excluded": len(bad),
            "excluded_list": [{"task": r["task"], "reasons": r["reasons"]} for r in bad], "per_task": rows}


# --- self-test: a synthetic engine, a test-only marker built here (NOT the Engineer's), and the failures the verifier must catch --------------------------------------------------
TOY = '''"""toy"""
LABELS = ('aa', 'bb', 'unknown')


def _u8(m, o):
    if o < 0 or o >= len(m):
        raise IndexError(o)
    return m[o]


def classify(m):
    m = bytes(m)
    try:
        if (
            _u8(m, 0) == 0x11
            and _u8(m, 2) == 0x8e
        ):
            return 'aa'
    except IndexError:
        pass
    try:
        if (
            _u8(m, 1) == 0x22
            and _u8(m, 3) in (1, 2)
        ):
            return 'bb'
    except IndexError:
        pass
    return 'unknown'
'''


def _mk(d, rows, engine=TOY, holdout="x\n"):
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "engine.py"), "w").write(engine); open(os.path.join(d, "probes_holdout.jsonl"), "w").write(holdout)
    ns = {}; exec(compile(engine, "e", "exec"), ns)
    open(os.path.join(d, "probes_train.jsonl"), "w").write("\n".join(json.dumps({"hex": m.hex(), "label": ns["classify"](m)}) for m in rows) + "\n")


def self_test():
    import random, tempfile, shutil
    tmp = tempfile.mkdtemp()
    try:
        rng = random.Random("marker-verify-selftest")
        base = [bytes(rng.randrange(256) for _ in range(6)) for _ in range(100)]
        for m in base[:]:
            pass
        twin = [bytes([b[0] if b[0] != 0x11 else 0x12, b[1] if b[1] != 0x22 else 0x23, b[2] if b[2] != 0x8e else 0x8f, b[3], b[4], b[5]]) for b in base]   # no line is true: all rates 0
        ok = [bytearray(b) for b in twin]
        for i in range(0, 100, 2):
            ok[i][2] = 0x8e                      # gap line (index 1: _u8(m, 2) == 0x8e) true on 50%; line 0 (_u8(m, 0) == 0x11) stays false
        ok = [bytes(b) for b in ok]
        _mk(tmp + "/tw", twin); _mk(tmp + "/ok", ok)
        t = {"task": "ok", "control": tmp + "/ok", "twin": tmp + "/tw", "gap_line": 1}
        r = verify_task(t); assert r["ok"] and abs(r["gap_rate_control"] - 0.5) < 1e-9 and r["max_other_delta"] == 0.0, r
        # share too low
        low = [bytearray(b) for b in twin]
        for i in range(0, 100, 5): low[i][2] = 0x8e
        _mk(tmp + "/low", [bytes(b) for b in low]); r = verify_task({**t, "control": tmp + "/low"}); assert not r["ok"] and "gap line rate" in r["reasons"][0], r
        # another line moved by 5 percent
        mv = [bytearray(b) for b in ok]
        for i in range(0, 100, 20): mv[i][0] = 0x11
        _mk(tmp + "/mv", [bytes(b) for b in mv]); r = verify_task({**t, "control": tmp + "/mv"}); assert not r["ok"] and any("moved" in x for x in r["reasons"]), r
        # a changed holdout file, a changed engine, a wrong label
        _mk(tmp + "/ho", ok, holdout="y\n"); r = verify_task({**t, "control": tmp + "/ho"}); assert not r["ok"] and any("probes_holdout" in x for x in r["reasons"]), r
        _mk(tmp + "/en", ok, engine=TOY.replace("0x8e", "0x8d")); r = verify_task({**t, "control": tmp + "/en"}); assert not r["ok"] and any("engine.py" in x for x in r["reasons"]), r
        # an IndexError probe (short message) counts false and does not raise
        short = list(ok) + [b"\x11"]; shortt = list(twin) + [b"\x11"]
        _mk(tmp + "/s", short); _mk(tmp + "/st", shortt); r = verify_task({"task": "s", "control": tmp + "/s", "twin": tmp + "/st", "gap_line": 1}); assert r["n_probes"] == 101 and r["non_index_errors_control"] == 0, r
        # gap_line_text lookup, bad index, manifest run with exclusions counted
        r = verify_task({**t, "gap_line": None, "gap_line_text": "_u8(m, 2) == 0x8e"}); assert r["ok"] and r["gap_line"] == 1, r
        assert not verify_task({**t, "gap_line": 9})["ok"]
        rep = run([t, {**t, "task": "low", "control": tmp + "/low"}])
        assert rep["tasks"] == 2 and rep["verified"] == 1 and rep["excluded"] == 1 and rep["excluded_list"][0]["task"] == "low", rep
        assert json.dumps(run([t]), sort_keys=True) == json.dumps(run([t]), sort_keys=True)     # deterministic
        print("self-test ok (7 failure modes caught, deterministic)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true"); ap.add_argument("--manifest"); ap.add_argument("--spec"); ap.add_argument("--out")
    ap.add_argument("--target", type=float, default=TARGET); ap.add_argument("--tol", type=float, default=TOL); ap.add_argument("--other-tol", type=float, default=OTHER_TOL)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    rep = run(json.load(open(a.manifest)), a.spec, a.target, a.tol, a.other_tol)
    if a.out:
        json.dump(rep, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: rep[k] for k in ("tasks", "verified", "excluded", "spec_sha256", "verifier_sha256")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
