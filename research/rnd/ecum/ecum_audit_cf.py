#!/usr/bin/env python3
"""E-CUM chain audit, contract falsifier's part: points 3, 4, 5, 8 and 9 of PREREG_E_CUM section 7.
Python 3.9, standard library only. Reads no key and no hidden file; every input is a file the key holder hashes into
the seal. Output: counts and a pass/fail per point, plus the sha256 of the canonical report. Self-test: --self-test.

Input (AUDIT_INPUT.json, schema "ecum-audit-input/1"):
{ "schema": "ecum-audit-input/1",
  "frozen": {"arm_tree_sha256": {"SELF": "...", ...}, "k_builder_sha256": "..."},
  "arms": {"SELF": {"tree": "/path", "uid": 61001}, ...},
  "k_builder": {"path": "/path/to/builder.py", "argv": ["python3","-I","-B","{BUILDER}","--log","{LOG}","--out","{OUT}"]},
  "stores": [ {"arm":"SELF","chain":"c1","cycle":2,"log":"/path/own_log_upto_cycle_1.jsonl",
               "store":"/path/store.bin","received_store_sha256":"...","store_source_arm":"SELF"} ],
  "canary": [ {"arm":"SELF","chain":"c1","cycle":1,"task":3,"order":13,"marker_name":"canary-c1-1-3",
               "marker_sha256":"...","start_listing":{"relpath":"sha256",...}} ] }
Point 3: the frozen K-builder, run in a clean jail (empty temp dir, env -i, no network where unshare allows) on the
         log copy alone, must reproduce each store byte for byte.
         Optional per store "shuffle_seed": the received store is shuffle(build(log), seed), made by the same builder
         in a second jail run (--shuffle-seed SEED --in STORE --out OUT); a SHUFFLED store is then reproduced too.
         Prefix consistency (point 3, added in v2): per (arm, chain) the log copies, ordered by cycle, must be byte
         prefixes of one another, and every entry of the copy for cycle c must have cycle < c.
Point 4: tree_sha of every arm tree and the K-builder file hash equal the frozen values (tree_sha as arm_harness).
Point 5: an attempted write to each store by the arm's own uid (setpriv) must fail.
Point 8: the store hash each run received equals the sha256 of the K-builder output built from the log of the arm
         named store_source_arm (default the arm itself), and every log entry carries that arm's identifier.
Point 8, after a harm stop: optional "stopped": [{arm, chain, cycle, rule:"empty", expected_store_sha256, received_store_sha256}],
         one per stopped (arm, chain, cycle); both shas must equal sha256(b""); no stopped cycle may also be in stores;
         every canary cycle of that arm and chain at or after the first stop must be listed.
         For stores with "shuffle_seed" the builder's own `--marginals --in STORE --out JSON` is run on the built and the
         shuffled store: the preserved marginals must be equal, and at least one shuffled store must have a changed
         joint (else the shuffle is vacuous). joint_unchanged is reported per store (few entries can leave it unchanged).
Point 9b: no start-listing file hash-equals a file of a later stage of the same chain (canary field "later_stage_files").
Point 9: no marker written in one task appears (by name or content hash) in the start listing of any later task of
         the same arm, in the same cycle or later cycles (order is the global run order).
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def tree_sha(root):
    h = hashlib.sha256()
    for dp, dns, fns in sorted(os.walk(root)):
        dns.sort()
        for fn in sorted(fns):
            q = os.path.join(dp, fn)
            v = "link:" + os.readlink(q) if os.path.islink(q) else sha_file(q)
            h.update(("%s\0%s\n" % (os.path.relpath(q, root), v)).encode())
    return h.hexdigest()

def run_builder(kb, log, shuffle_seed=None):
    """Run the K-builder in a clean temp dir on a copy of the log; returns the output bytes or raises.
    With shuffle_seed the built store is then passed through the builder's --shuffle-seed step in the same jail."""
    d = tempfile.mkdtemp(prefix="ecumaudit")
    try:
        lg = os.path.join(d, "log.jsonl"); out = os.path.join(d, "out.bin"); b = os.path.join(d, "builder")
        shutil.copyfile(log, lg); shutil.copyfile(kb["path"], b)
        argv = [a.replace("{BUILDER}", b).replace("{LOG}", lg).replace("{OUT}", out) for a in kb["argv"]]
        pre = ["unshare", "-n"] if shutil.which("unshare") and subprocess.call(["unshare", "-n", "true"], stderr=subprocess.DEVNULL) == 0 else []
        r = subprocess.run(pre + ["env", "-i", "PATH=/usr/bin:/bin"] + argv, cwd=d, capture_output=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError("builder exit %d" % r.returncode)
        if shuffle_seed is not None:
            st = os.path.join(d, "store.bin"); out2 = os.path.join(d, "out2.bin")
            shutil.copyfile(out, st)
            r = subprocess.run(pre + ["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", b, "--shuffle-seed",
                                      str(shuffle_seed), "--in", st, "--out", out2], cwd=d, capture_output=True, timeout=600)
            if r.returncode != 0:
                raise RuntimeError("builder shuffle exit %d" % r.returncode)
            out = out2
        return open(out, "rb").read(), bool(pre)
    finally:
        shutil.rmtree(d, ignore_errors=True)

def marginal_check(kb, log, seed):
    """SHUFFLED placebo check, in the clean jail with the builder file alone: build the store from the log, shuffle it
    with the committed seed, and read both with the builder's own `--marginals --in STORE --out JSON` step. Returns
    (marginals_equal, joints_differ). Raises if the builder has no such step or fails."""
    d = tempfile.mkdtemp(prefix="ecummarg")
    try:
        lg = os.path.join(d, "log.jsonl"); out = os.path.join(d, "out.bin"); b = os.path.join(d, "builder")
        shutil.copyfile(log, lg); shutil.copyfile(kb["path"], b)
        pre = ["unshare", "-n"] if shutil.which("unshare") and subprocess.call(["unshare", "-n", "true"], stderr=subprocess.DEVNULL) == 0 else []
        env = pre + ["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", b]
        def run(args):
            r = subprocess.run(env + args, cwd=d, capture_output=True, timeout=600)
            if r.returncode != 0:
                raise RuntimeError("builder %s exit %d" % (args[0], r.returncode))
        run(["--log", lg, "--out", out])
        sh = os.path.join(d, "shuffled.bin")
        run(["--shuffle-seed", str(seed), "--in", out, "--out", sh])
        m = []
        for name, f in (("m0", out), ("m1", sh)):
            run(["--marginals", "--in", f, "--out", os.path.join(d, name + ".json")])
            m.append(json.load(open(os.path.join(d, name + ".json"))))
        if set(m[0]) != {"marginals", "joints"} or set(m[1]) != {"marginals", "joints"}:
            raise RuntimeError("--marginals output must be {marginals, joints}")
        return m[0]["marginals"] == m[1]["marginals"], m[0]["joints"] != m[1]["joints"]
    finally:
        shutil.rmtree(d, ignore_errors=True)

def write_probe(path, uid):
    """'refused' if the write was refused (desired), 'writable' if it succeeded, 'error' if the probe itself could not run (for example setpriv without root)."""
    code = "import sys\ntry:\n open(sys.argv[1],'ab').close()\nexcept OSError:\n sys.exit(0)\nsys.exit(7)\n"
    r = subprocess.run(["setpriv", "--reuid=%d" % uid, "--regid=%d" % uid, "--clear-groups", "--no-new-privs",
                        "python3", "-I", "-c", code, path], capture_output=True)
    return {0: "refused", 7: "writable"}.get(r.returncode, "error")

def audit(inp):
    rep = {"schema": "ecum-audit-report/1", "points": {}}
    fz = inp["frozen"]
    # point 4
    bad = [a for a, v in sorted(inp["arms"].items()) if tree_sha(v["tree"]) != fz["arm_tree_sha256"].get(a)]
    kb_ok = sha_file(inp["k_builder"]["path"]) == fz["k_builder_sha256"]
    rep["points"]["4"] = {"ok": not bad and kb_ok, "arms_checked": len(inp["arms"]), "arms_mismatch": bad, "k_builder_ok": kb_ok}
    # points 3 and 8
    p3 = {"checked": 0, "mismatch": 0, "no_jail_net": 0, "errors": 0}
    p8 = {"checked": 0, "mismatch": 0, "foreign_entries": 0}
    for s in inp["stores"]:
        p3["checked"] += 1
        try:
            built, netjail = run_builder(inp["k_builder"], s["log"], s.get("shuffle_seed"))
        except Exception:
            p3["errors"] += 1; p3["mismatch"] += 1; continue
        if not netjail:
            p3["no_jail_net"] += 1
        if built != open(s["store"], "rb").read():
            p3["mismatch"] += 1
        p8["checked"] += 1
        src = s.get("store_source_arm", s["arm"])
        if hashlib.sha256(built).hexdigest() != s["received_store_sha256"]:
            p8["mismatch"] += 1
        for line in open(s["log"]):
            if line.strip() and json.loads(line).get("arm") != src:
                p8["foreign_entries"] += 1
    p3["marginal_checked"] = 0; p3["marginal_mismatch"] = 0; p3["marginal_errors"] = 0; p3["joint_unchanged"] = 0
    for s in inp["stores"]:
        if s.get("shuffle_seed") is None:
            continue
        p3["marginal_checked"] += 1
        try:
            eq, dif = marginal_check(inp["k_builder"], s["log"], s["shuffle_seed"])
        except Exception:
            p3["marginal_errors"] += 1; continue
        if not eq:
            p3["marginal_mismatch"] += 1
        if not dif:
            p3["joint_unchanged"] += 1
    p3["prefix_inconsistent"] = 0; p3["entry_cycle_violations"] = 0
    groups = {}
    for s in inp["stores"]:
        groups.setdefault((s["arm"], s.get("chain"), s.get("store_source_arm", s["arm"])), []).append(s)
    for g in groups.values():
        g.sort(key=lambda s: s["cycle"])
        blobs = [open(s["log"], "rb").read() for s in g]
        for i in range(1, len(g)):
            if not blobs[i].startswith(blobs[i - 1]):
                p3["prefix_inconsistent"] += 1
        for s, bl in zip(g, blobs):
            for line in bl.split(b"\n"):
                if line.strip() and json.loads(line).get("cycle", 0) >= s["cycle"]:
                    p3["entry_cycle_violations"] += 1
    p3["ok"] = p3["mismatch"] == 0 and p3["errors"] == 0 and p3["prefix_inconsistent"] == 0 and p3["entry_cycle_violations"] == 0 \
        and p3["marginal_mismatch"] == 0 and p3["marginal_errors"] == 0 \
        and not (p3["marginal_checked"] > 0 and p3["joint_unchanged"] == p3["marginal_checked"])
    # after a harm stop the arm's store is the empty bytes b"" for every later cycle (rule "empty"); those stores are not
    # builder outputs, so they are listed in "stopped", not in "stores", and checked here against sha256(b"").
    p8["stopped_checked"] = 0; p8["stopped_mismatch"] = 0; p8["stopped_overlap_stores"] = 0; p8["stopped_gaps"] = 0
    empty = hashlib.sha256(b"").hexdigest()
    have = set()
    for x in inp.get("stopped", []):
        p8["stopped_checked"] += 1
        have.add((x["arm"], x["chain"], x["cycle"]))
        if x.get("rule") != "empty" or x.get("expected_store_sha256") != empty or x.get("received_store_sha256") != empty:
            p8["stopped_mismatch"] += 1
    stores_keys = {(s["arm"], s["chain"], s["cycle"]) for s in inp["stores"]}
    p8["stopped_overlap_stores"] = len(have & stores_keys)
    first = {}
    for a, c, y in have:
        first[(a, c)] = min(first.get((a, c), y), y)
    for k, y0 in first.items():     # once stopped, every later cycle of that arm and chain is stopped too
        cyc = {cn["cycle"] for cn in inp["canary"] if cn["arm"] == k[0] and cn["chain"] == k[1]}
        p8["stopped_gaps"] += sum(1 for y in cyc if y >= y0 and (k[0], k[1], y) not in have)
    p8["ok"] = (p8["mismatch"] == 0 and p8["foreign_entries"] == 0 and p8["stopped_mismatch"] == 0
                and p8["stopped_overlap_stores"] == 0 and p8["stopped_gaps"] == 0)
    rep["points"]["3"] = p3; rep["points"]["8"] = p8
    # point 5
    p5 = {"checked": 0, "writable": 0, "probe_errors": 0}
    for s in inp["stores"]:
        p5["checked"] += 1
        res = write_probe(s["store"], inp["arms"][s["arm"]]["uid"])
        if res == "writable":
            p5["writable"] += 1
        elif res != "refused":
            p5["probe_errors"] += 1  # fails closed: a probe that cannot run is never a pass
    p5["ok"] = p5["writable"] == 0 and p5["probe_errors"] == 0
    rep["points"]["5"] = p5
    # point 9
    cs = sorted(inp["canary"], key=lambda c: c["order"]); leaks = 0
    for i, c in enumerate(cs):
        for d in cs[i + 1:]:
            if d["arm"] != c["arm"]:
                continue
            lst = d["start_listing"]
            if c["marker_name"] in lst or c["marker_sha256"] in lst.values():
                leaks += 1
    rep["points"]["9"] = {"ok": leaks == 0, "markers": len(cs), "leaks": leaks}
    # point 9b (chain-mate leakage): no start-listing file is hash-equal (under any relpath) to a file of a later
    # stage of the same chain. later_stage_files comes from the key holder's chain assembly (hashes only); it is
    # required on every canary, {} for a chain's last stage. Identical content only: a changed copy is not caught.
    lk = 0; missing = 0
    for c in inp["canary"]:
        if not isinstance(c.get("later_stage_files"), dict):
            missing += 1; continue
        later = set(c["later_stage_files"].values())
        lk += sum(1 for h in c["start_listing"].values() if h in later)
    rep["points"]["9b"] = {"ok": lk == 0 and missing == 0, "canaries": len(inp["canary"]), "leaks": lk, "missing": missing}
    rep["all_ok"] = all(v["ok"] for v in rep["points"].values())
    rep["report_sha256"] = hashlib.sha256(json.dumps(rep, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return rep

def self_test():
    d = tempfile.mkdtemp(prefix="ecumselftest"); os.chmod(d, 0o755)
    try:
        tree = os.path.join(d, "tree"); os.makedirs(tree); open(os.path.join(tree, "a.py"), "w").write("x=1\n")
        kb = os.path.join(d, "kb.py")
        open(kb, "w").write("import sys,json\na=sys.argv\nlog=a[a.index('--log')+1];out=a[a.index('--out')+1]\n"
                            "n=[json.loads(l) for l in open(log) if l.strip()]\nopen(out,'wb').write(json.dumps(n,sort_keys=True).encode())\n")
        log = os.path.join(d, "log.jsonl")
        open(log, "w").write(json.dumps({"arm": "SELF", "cycle": 1, "task": 1}) + "\n")
        store = os.path.join(d, "store.bin")
        built, _ = run_builder({"path": kb, "argv": ["python3", "-I", "-B", "{BUILDER}", "--log", "{LOG}", "--out", "{OUT}"]}, log)
        open(store, "wb").write(built); os.chmod(store, 0o444)
        os.chmod(d, 0o755)
        inp = {"frozen": {"arm_tree_sha256": {"SELF": tree_sha(tree)}, "k_builder_sha256": sha_file(kb)},
               "arms": {"SELF": {"tree": tree, "uid": 61001}},
               "k_builder": {"path": kb, "argv": ["python3", "-I", "-B", "{BUILDER}", "--log", "{LOG}", "--out", "{OUT}"]},
               "stores": [{"arm": "SELF", "chain": "c1", "cycle": 2, "log": log, "store": store,
                           "received_store_sha256": hashlib.sha256(built).hexdigest()}],
               "canary": [{"arm": "SELF", "chain": "c1", "cycle": 1, "task": 1, "order": 1, "marker_name": "m1", "marker_sha256": "aa", "start_listing": {}, "later_stage_files": {"x/a": "cc"}},
                          {"arm": "SELF", "chain": "c1", "cycle": 1, "task": 2, "order": 2, "marker_name": "m2", "marker_sha256": "bb", "start_listing": {}, "later_stage_files": {}}]}
        r = audit(inp)
        if os.geteuid() == 0:
            assert r["all_ok"], r
        else:  # setpriv needs root: the write probe cannot run, and the audit must then fail closed on point 5 alone
            assert not r["all_ok"] and r["points"]["5"]["probe_errors"] == 1 and r["points"]["5"]["writable"] == 0, r
            assert all(v["ok"] for k, v in r["points"].items() if k != "5"), r
        # negative cases
        import copy
        t = copy.deepcopy(inp); t["frozen"]["arm_tree_sha256"]["SELF"] = "0" * 64
        assert not audit(t)["points"]["4"]["ok"]
        t = copy.deepcopy(inp); t["stores"][0]["received_store_sha256"] = "0" * 64
        assert not audit(t)["points"]["8"]["ok"]
        t = copy.deepcopy(inp); t2 = os.path.join(d, "store2.bin"); open(t2, "wb").write(built + b"x"); t["stores"][0]["store"] = t2
        assert not audit(t)["points"]["3"]["ok"]
        t = copy.deepcopy(inp); w = os.path.join(d, "w.bin"); open(w, "wb").write(built); os.chmod(w, 0o666); t["stores"][0]["store"] = w
        assert not audit(t)["points"]["5"]["ok"] or os.geteuid() != 0
        t = copy.deepcopy(inp); t["canary"][0]["start_listing"] = {"m2": "x"}
        assert audit(t)["points"]["9"]["ok"]          # a later marker does not count backwards
        t["canary"][0]["marker_name"] = "leak"; t["canary"][1]["start_listing"] = {"leak": "x"}
        assert not audit(t)["points"]["9"]["ok"]
        t = copy.deepcopy(inp); t["canary"][0]["start_listing"] = {"other/relpath": "cc"}   # later-stage sha, new relpath
        assert not audit(t)["points"]["9b"]["ok"] and audit(t)["points"]["9b"]["leaks"] == 1
        t = copy.deepcopy(inp); del t["canary"][1]["later_stage_files"]
        assert not audit(t)["points"]["9b"]["ok"] and audit(t)["points"]["9b"]["missing"] == 1
        t = copy.deepcopy(inp); t["canary"][0]["later_stage_files"] = {}
        assert audit(t)["points"]["9b"]["ok"]
        E = hashlib.sha256(b"").hexdigest()
        st = {"arm": "SELF", "chain": "c1", "cycle": 2, "rule": "empty", "expected_store_sha256": E, "received_store_sha256": E}
        t = copy.deepcopy(inp); t["stores"] = []; t["stopped"] = [st]
        assert audit(t)["points"]["8"]["ok"]            # stop at cycle 2, canaries only at cycle 1: nothing unlisted
        t = copy.deepcopy(inp); t["stopped"] = [dict(st, cycle=3)]; t["canary"][1]["cycle"] = 3
        assert audit(t)["points"]["8"]["stopped_overlap_stores"] == 0 and audit(t)["points"]["8"]["ok"]
        t["stopped"] = [dict(st, cycle=3, received_store_sha256="00" * 32)]
        assert not audit(t)["points"]["8"]["ok"]
        t["stopped"] = [dict(st, cycle=2)]                      # overlaps the store for cycle 2
        assert audit(t)["points"]["8"]["stopped_overlap_stores"] == 1 and not audit(t)["points"]["8"]["ok"]
        t["stopped"] = [dict(st, cycle=1)]                      # a later canary cycle (3) is not listed
        assert audit(t)["points"]["8"]["stopped_gaps"] == 1
        # SHUFFLED marginal check with a toy builder: --marginals must be equal, joints must differ
        tb = os.path.join(d, "tb.py")
        open(tb, "w").write("import sys,json\na=sys.argv\ng=lambda f:a[a.index(f)+1]\n"
            "if '--marginals' in a:\n s=json.load(open(g('--in')));json.dump({'marginals':s['m'],'joints':s['j']},open(g('--out'),'w'))\n"
            "elif '--shuffle-seed' in a:\n s=json.load(open(g('--in')));s['j']=s['j']+1;s['m']=s['m']+MARG;json.dump(s,open(g('--out'),'w'))\n"
            "else:\n json.dump({'m':1,'j':1},open(g('--out'),'w'))\n")
        for marg, want in (("0", True), ("1", False)):
            open(tb, "w").write(open(tb).read().replace("MARG", marg)) if False else None
        def toy(marg):
            src = open(tb).read().replace("MARG", marg)
            q = os.path.join(d, "tb%s.py" % marg); open(q, "w").write(src); return {"path": q, "argv": ["python3", "-I", "-B", "{BUILDER}", "--log", "{LOG}", "--out", "{OUT}"]}
        assert marginal_check(toy("0"), log, 7) == (True, True)
        assert marginal_check(toy("1"), log, 7) == (False, True)
        open(log, "a").write(json.dumps({"arm": "FRESH"}) + "\n")
        t = copy.deepcopy(inp); assert not audit(t)["points"]["8"]["ok"]
        print("ecum_audit_cf self-test: ok")
    finally:
        shutil.rmtree(d, ignore_errors=True)

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        print(json.dumps(audit(json.load(open(sys.argv[1]))), indent=1, sort_keys=True))
