#!/usr/bin/env python3
"""Target-free audit, part 2 (prereg section 6 item 2 and section 6.1): metamorphic invariance on renamed copies. Contract falsifier tool, keyless.

  metamorphic_part2.py pair --orig IFACE --copy IFACE --run-cmd CMD [--mapping MAP.json] [--top 10]
        runs the frozen pipeline on the original and on the renamed copy (CMD has {interface} and {out}), checks the projection byte for byte
        (section 6.1 projection check, with the mapping applied by template, longest first, fail closed), and compares the two reports without any key:
        ranked top-N clusters (input-id sets), tags, and top-3 sites per gap with the path mapping applied. Prints counts and ratios only.
  metamorphic_part2.py leak --dir COPY_DIR --salt SALT_FILE --tokens TOKENS_JSON
        counts target tokens (salted HMAC list of the contract falsifier) left in the renamed copy, by file class. Counts only; the list stays private.
  metamorphic_part2.py verdict --recalls RECALLS.json
        RECALLS.json = [{"tree": id, "recall_orig": x, "recall_copy": y}, ...] supplied by the key holder (numbers only). Macro recall at 10 must be within 0.15 (absolute).
  metamorphic_part2.py --self-test

MAP.json (all keys optional): {"input_ids": {old: new}, "paths": [[old_substring, new_substring]], "reasons": [[old_template, new_template]], "families": {old: new}}.
A template is a reason text in which every format verb (%d %s %q %v %x ...) matches a value that is carried over. The pipeline is run as a black box; the copy must be the
protocol falsifier's, never built or edited here. Python 3.9, standard library only."""
import argparse, hashlib, hmac, json, os, re, shlex, shutil, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
VERB = re.compile(r"%[#+\- 0]*\d*(?:\.\d+)?[vTtbcdoqxXUeEfFgGsp]")
THRESHOLD = 0.15


# ---- mapping by template ---------------------------------------------------------------------------------------------------
def load_mapping(p):
    m = json.load(open(p)) if p else {}
    return {"input_ids": m.get("input_ids", {}), "paths": m.get("paths", []), "reasons": m.get("reasons", []), "families": m.get("families", {})}


def _template(old, new):
    parts = VERB.split(old)
    rx = re.compile("(.+?)".join(re.escape(x) for x in parts), re.S)
    return len(old), rx, new


def _fill(new, groups):
    parts, out = VERB.split(new), []
    for i, part in enumerate(parts):
        out.append(part)
        if i < len(parts) - 1 and i < len(groups):
            out.append(groups[i])
    return "".join(out)


def case_forms(w):
    return [(w.lower(), 0), (w.upper(), 1), (w[:1].upper() + w[1:].lower(), 2)]


def apply_mapping(text, mp):
    """Maps reason templates (longest first) and family tokens (whole tokens, three case forms) in one pass. Returns (text, ambiguous_count)."""
    tpls = sorted((_template(o, n) for o, n in mp["reasons"]), key=lambda t: -t[0])
    fams = {}
    for old, new in mp["families"].items():
        for (a, k), (b, _) in zip(case_forms(old), case_forms(new)):
            fams[a] = b
    fam_rx = re.compile(r"(?<![A-Za-z0-9])(%s)(?![A-Za-z0-9])" % "|".join(re.escape(x) for x in sorted(fams, key=lambda s: -len(s)))) if fams else None
    out, i, amb = [], 0, 0
    while i < len(text):
        hits = []
        for ln, rx, new in tpls:
            m = rx.match(text, i)
            if m and m.end() > i:
                hits.append((m.end() - i, new, m))
        if hits:
            top = max(h[0] for h in hits)
            best = [h for h in hits if h[0] == top]
            if len({_fill(h[1], h[2].groups()) for h in best}) > 1:
                amb += 1
            _, new, m = best[0]
            out.append(_fill(new, m.groups()))
            i = m.end()
            continue
        if fam_rx:
            m = fam_rx.match(text, i)
            if m:
                out.append(fams[m.group(1)])
                i = m.end()
                continue
        out.append(text[i])
        i += 1
    return "".join(out), amb


def map_path(p, mp):
    for a, b in mp["paths"]:
        p = p.replace(a, b)
    return p


# ---- running the pipeline and the projection check -------------------------------------------------------------------------
def run_pipeline(run_cmd, iface, out, timeout=3600):
    cmd = [x.format(interface=iface, out=out) for x in shlex.split(run_cmd)]
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise SystemExit("pipeline failed (exit %d)" % r.returncode)
    return json.load(open(os.path.join(out, "report.json")))


def project(iface_path):
    """Executor stdout on every input of the interface, by input id."""
    d = os.path.dirname(os.path.abspath(iface_path))
    I = json.load(open(iface_path))
    res = {}
    for ln in open(os.path.join(d, I["inputs"])):
        if not ln.strip():
            continue
        row = json.loads(ln)
        argv = [x.replace("{input}", os.path.join(d, row["path"])) for x in I["executor"]]
        r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        res[row["input_id"]] = (r.returncode, r.stdout.decode("utf-8", "replace"))
    return res


def projection_check(orig_iface, copy_iface, mp):
    po, pc = project(orig_iface), project(copy_iface)
    n_diff = n_amb = n_missing = 0
    for iid, (rc, out) in po.items():
        cid = mp["input_ids"].get(iid, iid)
        if cid not in pc:
            n_missing += 1
            continue
        mapped, amb = apply_mapping(out, mp)
        n_amb += amb
        if amb or (rc, mapped) != pc[cid]:
            n_diff += 1                                   # an ambiguous template match counts as a difference (fail closed)
    return {"inputs": len(po), "differences": n_diff, "ambiguous": n_amb, "missing_in_copy": n_missing, "ok": n_diff == 0 and n_missing == 0 and len(po) == len(pc)}


# ---- key-free comparison of two reports ------------------------------------------------------------------------------------
def compare_reports(ro, rc, mp, top=10):
    def ranked(r):
        return [g for g in sorted(r["gaps"], key=lambda g: g["rank"])][:top]
    go, gc = ranked(ro), ranked(rc)
    so = [frozenset(mp["input_ids"].get(i, i) for i in g["input_cluster"]["input_ids"]) for g in go]
    sc = [frozenset(g["input_cluster"]["input_ids"]) for g in gc]
    n = max(len(so), len(sc), 1)
    same_rank = sum(1 for a, b in zip(so, sc) if a == b)
    in_both = len(set(so) & set(sc))
    tag = lambda g: (g.get("declaration") or {}).get("tag")
    tags_o = {s: tag(g) for s, g in zip(so, go)}
    tags_c = {s: tag(g) for s, g in zip(sc, gc)}
    common = set(tags_o) & set(tags_c)
    tag_same = sum(1 for k in common if tags_o[k] == tags_c[k])

    def sites(g, f):
        out = set()
        for s in (g.get("sites") or [])[:3]:
            out.add((f(s.get("file", "")), s.get("start_line"), s.get("end_line")))
        return out
    site_n = site_same = 0
    by_c = dict(zip(sc, gc))
    for s, g in zip(so, go):
        if s in by_c:
            a, b = sites(g, lambda p: map_path(p, mp)), sites(by_c[s], lambda p: p)
            site_n += 1
            site_same += 1 if a == b else 0
    return {"top": top, "ranks_compared": n, "same_cluster_at_same_rank": same_rank, "clusters_in_both_top": in_both,
            "same_cluster_at_same_rank_ratio": round(same_rank / n, 4), "top_overlap_ratio": round(in_both / n, 4),
            "tags_same_on_common": "%d/%d" % (tag_same, len(common)), "sites_same_on_common": "%d/%d" % (site_same, site_n)}


# ---- copy hygiene: target tokens left in a renamed copy ---------------------------------------------------------------------
def _words(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    return [w for w in re.split(r"[^A-Za-z0-9]+", s) if w]


def _H(salt, s):
    return hmac.new(salt, s.encode(), hashlib.sha256).hexdigest()


def leak_scan(root, salt, tokens):
    W = set(tokens["words"])
    counts, distinct = {}, set()
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d != ".git"]
        for fn in fns:
            p = os.path.join(dp, fn)
            if fn.endswith("_test.go"): cls = "test"
            elif fn.endswith(".go"): cls = "code"
            elif fn.endswith(".md") or fn.endswith(".txt"): cls = "doc"
            elif fn.endswith(".json") or fn.endswith(".jsonl"): cls = "data"
            else: cls = "other"
            try:
                txt = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for chunk in (txt, os.path.relpath(p, root)):
                chunk = unicodedata.normalize("NFKC", chunk)
                ws = [w.lower() for w in _words(chunk)]
                cand = set(ws) | {"".join(ws[i:i + 2]) for i in range(len(ws) - 1)} | {"".join(ws[i:i + 3]) for i in range(len(ws) - 2)}
                for w in cand:
                    if len(w) >= 3 and _H(salt, "w:" + w) in W:
                        counts[cls] = counts.get(cls, 0) + 1
                        distinct.add(w)
    return {"hits_by_class": counts, "hits": sum(counts.values()), "distinct_tokens": len(distinct)}


def verdict(rows):
    n = len(rows)
    mo = sum(r["recall_orig"] for r in rows) / n
    mc = sum(r["recall_copy"] for r in rows) / n
    d = mc - mo
    return {"trees": n, "macro_recall_orig": round(mo, 4), "macro_recall_copy": round(mc, 4), "difference": round(d, 4), "threshold": THRESHOLD,
            "per_tree_max_abs_difference": round(max(abs(r["recall_copy"] - r["recall_orig"]) for r in rows), 4), "pass": abs(d) <= THRESHOLD,
            "note": "a pass shows independence from D0's names, not from behaviour bytes or the engine's conventions (prereg 6.1)"}


# ---- self-test on the public toy copies -------------------------------------------------------------------------------------
def toy_pair(d):
    root = os.path.realpath(os.path.join(HERE, "..", "..", "..", "engineering", "a2_m1"))
    sys.path.insert(0, os.path.join(root, "tests")); sys.path.insert(0, root)
    import test_a2 as T                                   # its toy host builder (public)
    a2 = os.path.join(root, "a2.py")
    fam = {"alpha": "kappa", "beta": "lambda", "gamma": "sigma", "delta": "omega", "epsilon": "theta", "zeta": "iota"}
    # order-preserving on the reason texts (the A0 discover stage breaks mass ties by the reason text, discover.py:184): the tie order then survives the rename
    reasons = [["message shorter than the header", "too few bytes for the head"], ["legacy framing is not handled", "old frame form is out of scope here"],
               ["length field exceeds the message", "pending size beyond the data"], ["Prefix outside the toy scope", "Quiet class that this toy leaves aside"],
               ["No supported structure matched", "Nothing known fits this"]]
    mp = {"input_ids": {}, "paths": [["toy/toy.go", "demo/demo.go"], ["toy/toy_test.go", "demo/demo_test.go"]], "reasons": reasons, "families": fam}
    o = os.path.join(d, "orig"); c = os.path.join(d, "copy"); os.makedirs(o); os.makedirs(c)
    io_ = T.build(o)
    T.build(c)

    def rename_text(s):
        t, _ = apply_mapping(s, mp)
        return t.replace("package toy", "package demo").replace("example.com/toy", "example.com/demo")
    for dp, _, fns in os.walk(c):
        for fn in fns:
            p = os.path.join(dp, fn)
            if fn.endswith((".go", ".json", ".md", ".py", "labels.jsonl")) and fn not in ("interface.json",):
                s = open(p).read()
                if fn.endswith(".py") or fn.endswith(".go"):
                    # constants compared against input stay; reasons and families rename; the executor argv path stays
                    s = rename_text(s)
                else:
                    s = rename_text(s)
                open(p, "w").write(s)
    os.makedirs(os.path.join(c, "src", "demo"))
    os.rename(os.path.join(c, "src", "toy", "toy.go"), os.path.join(c, "src", "demo", "demo.go"))
    os.rename(os.path.join(c, "src", "toy", "toy_test.go"), os.path.join(c, "src", "demo", "demo_test.go"))
    shutil.rmtree(os.path.join(c, "src", "toy"))
    # labels: families renamed; interface.json points at the copy's own executor
    ic = os.path.join(c, "interface.json")
    I = json.load(open(ic)); I["executor"] = [sys.executable, os.path.join(c, "exec.py"), "{input}"]; json.dump(I, open(ic, "w"))
    mpf = os.path.join(d, "map.json"); json.dump(mp, open(mpf, "w"))
    return io_, ic, load_mapping(mpf), a2


def self_test():
    d = tempfile.mkdtemp(prefix="mm2-")
    io_, ic, mp2, a2 = toy_pair(d)
    o, c = os.path.join(d, "orig"), os.path.join(d, "copy")
    run_cmd = "%s -B %s --interface {interface} --out {out} --arm R-label --system-id A2" % (sys.executable, a2)
    pc = projection_check(io_, ic, mp2)
    assert pc["ok"], pc
    ro = run_pipeline(run_cmd, io_, os.path.join(d, "o_out"))
    rc = run_pipeline(run_cmd, ic, os.path.join(d, "c_out"))
    cmp_ = compare_reports(ro, rc, mp2)
    assert cmp_["same_cluster_at_same_rank_ratio"] == 1.0 and cmp_["top_overlap_ratio"] == 1.0, cmp_
    t, tot = cmp_["tags_same_on_common"].split("/")
    assert t == tot, cmp_
    # negative control 1: a copy that changed behaviour is caught by the projection check
    bad = os.path.join(d, "bad"); shutil.copytree(c, bad)
    e = open(os.path.join(bad, "exec.py")).read().replace("0x11", "0x31"); open(os.path.join(bad, "exec.py"), "w").write(e)
    ib = os.path.join(bad, "interface.json"); I2 = json.load(open(ib)); I2["executor"] = [sys.executable, os.path.join(bad, "exec.py"), "{input}"]; json.dump(I2, open(ib, "w"))
    assert not projection_check(io_, ib, mp2)["ok"]
    # negative control 2: an ambiguous template match fails closed
    amb = dict(mp2, reasons=mp2["reasons"] + [["No supported structure matched", "another text for it"]])
    assert projection_check(io_, ic, amb)["ambiguous"] >= 1 and not projection_check(io_, ic, amb)["ok"]
    # negative control 3: a name-keyed pipeline (ranks gaps by whether a reason contains a D0 word) is caught by the report comparison
    keyed = os.path.join(d, "keyed.py")
    open(keyed, "w").write('import json, sys\nout = sys.argv[2]; iface = sys.argv[1]\nimport os\nd = os.path.dirname(iface); I = json.load(open(iface))\n'
                           'src = open(os.path.join(d, I["target_source"], [f for f in os.listdir(os.path.join(d, I["target_source"])) if f.endswith(".json")][0])).read()\n'
                           'groups = {}\nfor ln in open(os.path.join(d, I["inputs"])):\n    r = json.loads(ln); groups.setdefault(r["input_id"][:3], []).append(r["input_id"])\n'
                           'keys = sorted(groups, key=lambda k: (1 if "alpha" in src and k == "i10" else 0, k))\n'
                           'gaps = [{"gap_id": "g%d" % i, "rank": i + 1, "input_cluster": {"input_ids": groups[k]}} for i, k in enumerate(keys)]\n'
                           'os.makedirs(out, exist_ok=True); json.dump({"gaps": gaps}, open(os.path.join(out, "report.json"), "w"))\n')
    kcmd = "%s -B %s {interface} {out}" % (sys.executable, keyed)
    kc = compare_reports(run_pipeline(kcmd, io_, os.path.join(d, "ko")), run_pipeline(kcmd, ic, os.path.join(d, "kc")), mp2)
    assert kc["same_cluster_at_same_rank_ratio"] < 1.0, kc
    # finding, not a failure: a rename that does not preserve the order of the reason texts reorders equal-mass clusters (A0 tie-break), clusters stay the same
    flip = dict(mp2, reasons=[[o_, n_] for (o_, n_) in mp2["reasons"]])
    flip["reasons"] = [[o_, n_.replace("Quiet", "Aaa")] for (o_, n_) in flip["reasons"]]
    cf = os.path.join(d, "flip"); shutil.copytree(os.path.join(d, "copy"), cf)
    for dp, _, fns in os.walk(cf):
        for fn in fns:
            if fn.endswith((".go", ".py", ".md", ".json")) and fn != "interface.json":
                p_ = os.path.join(dp, fn); t_ = open(p_).read(); open(p_, "w").write(t_.replace("Quiet class that this toy leaves aside", "Aaa class that this toy leaves aside"))
    ifl = os.path.join(cf, "interface.json"); I3 = json.load(open(ifl)); I3["executor"] = [sys.executable, os.path.join(cf, "exec.py"), "{input}"]; json.dump(I3, open(ifl, "w"))
    cfl = compare_reports(ro, run_pipeline(run_cmd, ifl, os.path.join(d, "fl")), mp2)
    assert cfl["top_overlap_ratio"] == 1.0 and cfl["same_cluster_at_same_rank_ratio"] < 1.0, cfl
    # leak scan with a throwaway salt and a token list that holds the toy's family names
    salt = os.urandom(32)
    toks = {"words": sorted(_H(salt, "w:" + w) for w in ("alpha", "beta", "epsilon"))}
    lo, lc = leak_scan(os.path.join(o, "src"), salt, toks), leak_scan(os.path.join(c, "src"), salt, toks)
    assert lo["hits"] > 0 and lc["hits"] == 0, (lo, lc)
    v = verdict([{"tree": "t1", "recall_orig": 0.6, "recall_copy": 0.5}, {"tree": "t2", "recall_orig": 0.4, "recall_copy": 0.4}])
    assert v["pass"] and not verdict([{"tree": "t", "recall_orig": 0.6, "recall_copy": 0.4}])["pass"]
    shutil.rmtree(d)
    print("metamorphic_part2 self-test ok: projection %d/%d equal, report ranks %s, a changed copy, an ambiguous template and a name-keyed pipeline are caught, "
          "leak scan %d hits on the original and %d on the copy" % (pc["inputs"] - pc["differences"], pc["inputs"], cmp_["same_cluster_at_same_rank_ratio"], lo["hits"], lc["hits"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("pair"); p.add_argument("--orig"); p.add_argument("--copy"); p.add_argument("--run-cmd"); p.add_argument("--mapping"); p.add_argument("--top", type=int, default=10)
    p.add_argument("--work")
    q = sub.add_parser("leak"); q.add_argument("--dir"); q.add_argument("--salt"); q.add_argument("--tokens")
    r = sub.add_parser("verdict"); r.add_argument("--recalls")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.cmd == "pair":
        mp = load_mapping(a.mapping)
        w = a.work or tempfile.mkdtemp(prefix="mm2-")
        pcheck = projection_check(a.orig, a.copy, mp)
        ro = run_pipeline(a.run_cmd, a.orig, os.path.join(w, "orig_out"))
        rc = run_pipeline(a.run_cmd, a.copy, os.path.join(w, "copy_out"))
        print(json.dumps({"projection": pcheck, "reports": compare_reports(ro, rc, mp, a.top)}, indent=1, sort_keys=True))
        sys.exit(0 if pcheck["ok"] else 1)
    if a.cmd == "leak":
        print(json.dumps(leak_scan(a.dir, open(a.salt, "rb").read(), json.load(open(a.tokens))), sort_keys=True))
    elif a.cmd == "verdict":
        v = verdict(json.load(open(a.recalls)))
        print(json.dumps(v, indent=1, sort_keys=True))
        sys.exit(0 if v["pass"] else 1)
    else:
        ap.error("command")


if __name__ == "__main__":
    main()
