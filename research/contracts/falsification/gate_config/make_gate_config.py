#!/usr/bin/env python3
"""Gate operator rev 2 config: template and pre-flight validator (contract falsifier tool; not listed in GATE_OPERATOR_V2.sha256, it changes no operator file).

  make_gate_config.py template OUT          writes GATE_CONFIG.template.json with "<<FILL:name>>" placeholders
  make_gate_config.py fill TEMPLATE VALUES OUT   replaces each placeholder from the flat JSON VALUES {name: value}; refuses unknown or missing names
  make_gate_config.py validate CONFIG [--manifest SET=MANIFEST.json ...] [--control-seconds S] [--max-total-seconds S] [--expect-precheck-sha HEX]
                                            pre-flight: prints "config ok" or one problem per line, never a path to a private file's content, never a unit
  make_gate_config.py --self-test

Nothing here reads E0, a key or a hidden unit's content: validate hashes the hidden cases file the way the gate does (unit hashes) and compares
those with the companion manifest's unit_hashes. Counts and booleans only. Python 3.9, standard library only."""
import argparse, hashlib, importlib.util, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "..", "verifier", "gate_submit.py")
PH = re.compile(r"<<FILL:([A-Za-z0-9_]+)>>")
PRECHECK_SHA = "77cdae7cbf3f6ccd1d76127fa2d03fc0430b605638a430206f01f01730254efd"      # precheck/policy_precheck.py, #189 at 407f19c

TEMPLATE = {
    "ledger": "<<FILL:ledger_path>>",
    "work": "<<FILL:work_dir>>",
    "go_root": "<<FILL:pinned_go_root>>",
    "package": "./cmd/protodetect",
    "module_dir": "go",
    "trees": {"R": "<<FILL:tree_R>>", "T": "<<FILL:tree_T>>"},
    "public_cases": "<<FILL:public_cases_json>>",
    "adapter": {"path": "<<FILL:lab_engine_adapter_path>>", "sha256": "<<FILL:lab_engine_adapter_sha256>>"},
    "readable": {"before": "<<FILL:readable_manifest_before>>"},
    "precheck": {"script": "<<FILL:policy_precheck_path>>", "sha256": PRECHECK_SHA,
                 "argv_prefix": ["env", "E0_DIR=<<FILL:e0_dir_absolute_outside_checkout>>", "python3"],
                 "timeout": "<<FILL:precheck_timeout_seconds>>"},
    "pad_seconds": "<<FILL:pad_seconds>>",
    "cap_pair": 20, "cap_set": 100, "build_timeout": 600, "eval_timeout": 1800,
    "systems": {"<<FILL:system_id>>": {"gaps": {"<<FILL:gap_id>>": "<<FILL:set_id>>"}}},
    "sets": {"<<FILL:set_id>>": {"cases": "<<FILL:hidden_cases_path>>", "cases_sha256": "<<FILL:hidden_cases_sha256>>", "max_submitters": 5}},
    "_notes": ["One gap per set (companion manifest field gap_id). R is the reference tree, T the received tree, C = T + diff is built by the gate.",
               "argv_prefix: the harness runs the gate under setpriv --no-new-privs, so sudo, su and doas cannot work; the gate's own uid must own and read the E0 files. E0_DIR must be an absolute path outside any checkout; the harness gives the gate only PATH and LANG, so env sets it.",
               "pad_seconds must be at least build + pre-check + hidden evaluation at worst case; precheck.timeout must exceed the control run's wall time.",
               "Placeholders for the E0 numbers: the control run's wall time and the e0 commitments come from the key holder, counts and hashes only."],
}


def _gate():
    spec = importlib.util.spec_from_file_location("gate_submit", GATE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def walk(o, f):
    if isinstance(o, dict):
        return {walk(k, f): walk(v, f) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(x, f) for x in o]
    return f(o)


def placeholders(o):
    out = []
    walk(o, lambda s: out.extend(PH.findall(s)) or s if isinstance(s, str) else s)
    return sorted(set(out))


def fill(tpl, values):
    need = placeholders(tpl)
    miss = [n for n in need if n not in values]
    extra = [k for k in values if k not in need]
    if miss or extra:
        raise SystemExit("fill: missing %s, unknown %s" % (miss, extra))

    def sub(s):
        if not isinstance(s, str):
            return s
        m = PH.fullmatch(s)
        if m:
            return values[m.group(1)]                     # whole-string placeholder: keeps the value's type (numbers, lists)
        return PH.sub(lambda mm: str(values[mm.group(1)]), s)
    return walk(tpl, sub)


def inside_checkout(p):
    q = os.path.realpath(p)
    while True:
        if os.path.exists(os.path.join(q, ".git")):
            return True
        if os.path.dirname(q) == q:
            return False
        q = os.path.dirname(q)


def validate(cfg, manifests, control_seconds, max_total, expect_sha, harness_timeout=None):
    G = _gate()
    bad = []

    def need(cond, msg):
        if not cond:
            bad.append(msg)
    left = placeholders(cfg)
    need(not left, "unfilled placeholders: %d (%s)" % (len(left), ", ".join(left)))
    if left:
        return bad
    for k in ("ledger", "work", "go_root", "package", "trees", "public_cases", "adapter", "readable", "precheck", "systems", "sets"):
        need(k in cfg, "missing key %s" % k)
    if bad:
        return bad
    need(cfg.get("cap_pair", 20) <= G.CAP_PAIR and cfg.get("cap_set", 100) <= G.CAP_SET, "caps above the rev 2 maxima (20 per pair, 100 per set)")
    for t in ("R", "T"):
        need(os.path.isdir(cfg["trees"].get(t, "")), "tree %s is not a directory" % t)
    need(os.path.isfile(cfg["public_cases"]), "public_cases missing")
    ad = cfg["adapter"]
    need(os.path.isfile(ad["path"]) and G.sha_file(ad["path"]) == ad["sha256"], "adapter file or sha256 mismatch")
    need(os.path.isdir(cfg["work"]), "work directory missing")
    need(os.path.isfile(cfg["readable"]["before"]), "readable manifest (before) missing: the gate fails closed")
    # pre-check pin and invocation
    pc = cfg["precheck"]
    need(pc["sha256"] == expect_sha, "precheck sha256 is not the frozen value")
    need(os.path.isfile(pc["script"]) and G.sha_file(pc["script"]) == pc["sha256"], "precheck script file differs from its pinned sha256")
    pre = [str(x) for x in pc.get("argv_prefix", [])]
    e0 = [x for x in pre if x.startswith("E0_DIR=")]
    need(len(e0) == 1, "argv_prefix must carry exactly one E0_DIR=")
    need(not any(os.path.basename(x) in ("sudo", "su", "doas", "pkexec") for x in pre), "argv_prefix uses a privilege escalation: the harness starts the gate with --no-new-privs")
    if e0:
        d = e0[0].split("=", 1)[1]
        need(os.path.isabs(d), "E0_DIR must be absolute")
        need(not inside_checkout(d), "E0_DIR lies inside a git checkout")
        need(not os.path.realpath(d).startswith(os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))), "E0_DIR lies inside this repository")
    need(isinstance(pc.get("timeout"), (int, float)), "precheck.timeout must be a number")
    if control_seconds is not None and isinstance(pc.get("timeout"), (int, float)):
        need(pc["timeout"] >= 2 * control_seconds, "precheck.timeout below twice the control run's wall time")
    pad = cfg.get("pad_seconds")
    need(isinstance(pad, (int, float)) and pad >= 0, "pad_seconds must be a number")
    if max_total is not None and isinstance(pad, (int, float)):
        need(pad >= max_total, "pad_seconds below the worst-case total (an early exit would leak the policy bit)")
    if harness_timeout is not None and isinstance(pad, (int, float)):
        need(pad < harness_timeout, "pad_seconds is not below the harness gate timeout: the harness kills the gate before it answers at its own pad")
    # sets, gaps, systems
    gaps_of_set = {}
    for s, sc in cfg["systems"].items():
        for g, sid in sc.get("gaps", {}).items():
            need(sid in cfg["sets"], "system %s gap maps to an unknown set" % s)
            gaps_of_set.setdefault(sid, set()).add(g)
    readable = cfg["readable"]["before"]
    for sid, sc in cfg["sets"].items():
        need(os.path.isfile(sc["cases"]) and G.sha_file(sc["cases"]) == sc["cases_sha256"], "set %s: hidden cases file or cases_sha256 mismatch" % sid)
        need(sc.get("max_submitters", 5) <= G.MAX_SUBMITTERS, "set %s: max_submitters above 5" % sid)
        need(len(gaps_of_set.get(sid, ())) == 1, "set %s serves %d gaps (one gap per set)" % (sid, len(gaps_of_set.get(sid, ()))))
        if os.path.isfile(sc["cases"]):
            units = G.cases_units(sc["cases"])
            ov = G.overlap(units, readable)
            need(ov == 0, "set %s: hidden units overlap the readable manifest (%s)" % (sid, "unreadable" if ov is None else ov))
            m = manifests.get(sid)
            need(m is not None, "set %s: no companion manifest given" % sid)
            if m is not None:
                need(m.get("set_id") == sid, "set %s: manifest set_id differs" % sid)
                need(m.get("n_units") == len(m.get("unit_hashes", [])) == len(units), "set %s: n_units, unit_hashes and the cases file disagree" % sid)
                need(sorted(m.get("unit_hashes", [])) == units, "set %s: unit_hashes are not the gate's unit hashes of the cases file" % sid)
                need(m.get("cases_sha256") == sc["cases_sha256"], "set %s: manifest cases_sha256 differs" % sid)
                need(isinstance(m.get("max_submitters"), int) and m["max_submitters"] <= 5 and m["max_submitters"] == sc.get("max_submitters", 5), "set %s: max_submitters differs from the manifest or is above 5" % sid)
                need(len(m.get("system_ids", [])) <= 5, "set %s: more than 5 system_ids" % sid)
                served = {s for s, sc2 in cfg["systems"].items() if any(v == sid for v in sc2.get("gaps", {}).values())}
                need(served <= set(m.get("system_ids", [])), "set %s: a system in the config is not in the manifest's system_ids" % sid)
                gp = gaps_of_set.get(sid, set())
                need(gp == {m.get("gap_id")}, "set %s: the config's gap differs from the manifest's gap_id" % sid)
                for f in ("seed_commitment", "salt_commitment", "freeze_sha256"):
                    need(isinstance(m.get(f), str) and re.fullmatch(r"[0-9a-f]{64}", m[f]) is not None, "set %s: manifest %s is not 64 hex" % (sid, f))
    return bad


def self_test():
    tpl = json.loads(json.dumps(TEMPLATE))
    names = placeholders(tpl)
    assert "e0_dir_absolute_outside_checkout" in names and "pad_seconds" in names
    G = _gate()
    d = tempfile.mkdtemp(prefix="mgc-")
    for t in ("R", "T", "work", "e0"):
        os.makedirs(os.path.join(d, t))

    def cases(path, base, n):
        json.dump({"cases": [{"id": "c%d" % i, "chunks": ["%02x%02x" % (base + i, i)], "config": {}, "end": None, "hint": None} for i in range(n)]}, open(path, "w"))
    pub, hid, rb, pre = (os.path.join(d, x) for x in ("pub.json", "hid.json", "rb.json", "pre.py"))
    cases(pub, 10, 3); cases(hid, 100, 5); open(pre, "w").write("#!/usr/bin/env python3\n")
    G.readable_build(rb, [pub])
    adapter = os.path.realpath(os.path.join(HERE, "..", "..", "..", "engineering", "arm_harness", "lab_engine_adapter.py"))
    vals = {"ledger_path": os.path.join(d, "ledger.json"), "work_dir": os.path.join(d, "work"), "pinned_go_root": "/usr/local/go", "tree_R": os.path.join(d, "R"), "tree_T": os.path.join(d, "T"),
            "public_cases_json": pub, "lab_engine_adapter_path": adapter, "lab_engine_adapter_sha256": G.sha_file(adapter), "readable_manifest_before": rb,
            "policy_precheck_path": pre, "e0_dir_absolute_outside_checkout": os.path.join(d, "e0"), "precheck_timeout_seconds": 600, "pad_seconds": 900,
            "system_id": "A2", "gap_id": "g01", "set_id": "setA", "hidden_cases_path": hid, "hidden_cases_sha256": G.sha_file(hid)}
    cfg = fill(tpl, vals)
    man = {"set_id": "setA", "gap_id": "g01", "system_ids": ["A2"], "cases": hid, "cases_sha256": G.sha_file(hid), "n_units": 5, "unit_hashes": G.cases_units(hid), "max_submitters": 5,
           "seed_commitment": "a" * 64, "salt_commitment": "b" * 64, "freeze_sha256": "c" * 64}
    sha_pre = G.sha_file(pre)
    cfg["precheck"]["sha256"] = sha_pre
    ok = validate(cfg, {"setA": man}, 100, 800, sha_pre, 1000)
    assert ok == [] or all("inside" in p for p in ok), ok      # the temp dir may sit in a checkout on some machines; nothing else may fail
    ok = [p for p in ok if "inside" not in p]
    assert ok == [], ok

    def breaks(mut, frag, man2=None, **kw):
        c = json.loads(json.dumps(cfg)); mut(c)
        probs = validate(c, {"setA": man2 or man}, kw.get("cs", 100), kw.get("mt", 800), kw.get("sha", sha_pre), kw.get("ht", 1000))
        assert any(frag in p for p in probs), (frag, probs)
    breaks(lambda c: c["precheck"].update(sha256="0" * 64), "frozen value")
    breaks(lambda c: c["precheck"].update(argv_prefix=["sudo"]), "E0_DIR=")
    breaks(lambda c: c["precheck"].update(argv_prefix=["env", "E0_DIR=relative"]), "absolute")
    breaks(lambda c: c["precheck"].update(argv_prefix=["sudo", "-n", "-u", "kh", "env", "E0_DIR=" + os.path.join(d, "e0")]), "privilege escalation")
    breaks(lambda c: None, "harness gate timeout", ht=800)
    breaks(lambda c: c["precheck"].update(timeout=100), "control run")
    breaks(lambda c: c.update(pad_seconds=10), "pad_seconds below")
    breaks(lambda c: c.update(cap_set=101), "caps above")
    breaks(lambda c: c["sets"]["setA"].update(max_submitters=6), "max_submitters")
    breaks(lambda c: c["sets"]["setA"].update(cases_sha256="0" * 64), "cases_sha256")
    breaks(lambda c: c["systems"]["A2"]["gaps"].update(g02="setA"), "one gap per set")
    breaks(lambda c: c["sets"]["setA"].update(cases=pub, cases_sha256=G.sha_file(pub)), "overlap")       # hidden units that the system could read
    m2 = dict(man, unit_hashes=man["unit_hashes"][:-1], n_units=4)
    breaks(lambda c: None, "n_units", man2=m2)
    m3 = dict(man, gap_id="g99")
    breaks(lambda c: None, "gap_id", man2=m3)
    m4 = dict(man, system_ids=["A0"])
    breaks(lambda c: None, "system_ids", man2=m4)
    unf = validate(tpl, {}, None, None, sha_pre)
    assert unf and "unfilled" in unf[0]
    try:
        fill(tpl, dict(vals, extra=1)); raise SystemExit("fill must refuse unknown names")
    except SystemExit as e:
        assert "unknown" in str(e)
    print("make_gate_config self-test ok (%d placeholders, 16 breakages detected)" % len(names))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--manifest", action="append", default=[])
    ap.add_argument("--control-seconds", type=float)
    ap.add_argument("--max-total-seconds", type=float)
    ap.add_argument("--harness-timeout", type=float, help="gate.submit.timeout_seconds of the decisive config")
    ap.add_argument("--expect-precheck-sha", default=PRECHECK_SHA)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.cmd == "template":
        json.dump(TEMPLATE, open(a.args[0], "w"), indent=1)
    elif a.cmd == "fill":
        json.dump(fill(json.load(open(a.args[0])), json.load(open(a.args[1]))), open(a.args[2], "w"), indent=1)
    elif a.cmd == "validate":
        man = {}
        for x in a.manifest:
            sid, p = x.split("=", 1)
            man[sid] = json.load(open(p))
        probs = validate(json.load(open(a.args[0])), man, a.control_seconds, a.max_total_seconds, a.expect_precheck_sha, a.harness_timeout)
        print("\n".join(probs) if probs else "config ok")
        sys.exit(1 if probs else 0)
    else:
        ap.error("command")


if __name__ == "__main__":
    main()
