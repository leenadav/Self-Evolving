#!/usr/bin/env python3
"""Deterministic and trivial M1 baselines (independently agent-authored, no LLM, stdlib only, Python 3.9).

Reads an interface/1 manifest (target_source, executor, inputs, budget), runs the executor on the inputs,
and writes report.json in the frozen m1-report/1 format. Domain-free: no protocol names, ports or constants.
The only target-independent assumption is the abstention pattern in the config (generic words).

  baseline_m1.py --mode trivial|deterministic --interface interface.json --out DIR [--config cfg.json]
  baseline_m1.py --self-test
"""
import argparse, collections, hashlib, json, math, os, re, subprocess, sys, tempfile, time

DEFAULT_CFG = {
    "abstain_regex": r"(?i)\b(unknown|abstain\w*|unclassified|undetermined|no[_ -]?match|none)\b|^\s*$",
    "per_input_timeout_s": 5,
    "site_context_lines": 3,
    "max_gaps": 50,
    "max_cluster_inputs": 100000,
    "seed": 0,
}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def run_inputs(iface, cfg, deadline):
    rows = []
    with open(iface["inputs"]) as f:
        entries = [json.loads(l) for l in f if l.strip()]
    base = os.path.dirname(os.path.abspath(iface["inputs"]))
    to = float(iface.get("budget", {}).get("executor_timeout_seconds", cfg["per_input_timeout_s"]))
    for e in entries:
        if time.time() > deadline:
            break
        p = e["path"] if os.path.isabs(e["path"]) else os.path.join(base, e["path"])
        argv = [os.path.abspath(p) if a == "{input}" else a for a in iface["executor"]]
        data = open(p, "rb").read()
        try:
            r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=to)
            out = r.stdout.decode("utf-8", "replace").strip()
            status = "ok" if r.returncode == 0 else "crash"
        except subprocess.TimeoutExpired:
            out, status = "", "budget"
        rows.append({"id": e["input_id"], "len": len(data), "first": data[:1].hex(), "out": out, "status": status})
    return rows


def find_sites(src_dir, token, ctx, limit=3):
    """Lines of the target source containing the token (generic grep), best first: fewest per file, then file order."""
    hits = []
    for root, _, files in sorted(os.walk(src_dir)):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            try:
                lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
            except OSError:
                continue
            for i, l in enumerate(lines, 1):
                if token and token in l:
                    hits.append((os.path.relpath(p, src_dir).replace(os.sep, "/"), i, len(lines)))
    out = []
    for f, i, n in hits[:limit]:
        out.append({"file": f, "start_line": max(1, i - ctx), "end_line": min(n, i + ctx),
                    "role": "rejecting_predicate", "confidence": 0.2})
    return out


def cluster(rows, cfg, mode):
    ab = re.compile(cfg["abstain_regex"])
    groups = collections.OrderedDict()
    for r in rows:
        if r["status"] != "ok":
            key = ("status", r["status"])
        elif ab.search(r["out"]):
            key = ("abstain", r["out"][:80])
        else:
            continue
        if mode == "deterministic":
            key = key + (int(math.log2(r["len"] + 1)), r["first"])
        groups.setdefault(key, []).append(r["id"])
    return groups


def build_report(iface, cfg, mode, iface_sha, pipeline_sha):
    t0 = time.time()
    budget = iface.get("budget", {})
    deadline = t0 + float(budget.get("wall_seconds", 3600)) * 0.8
    rows = run_inputs(iface, cfg, deadline)
    total = max(1, len(rows))
    groups = cluster(rows, cfg, mode)
    cap = max(1, int(total * 0.10))  # prereg rev 2: a cluster holds at most 10 % of the inputs
    split = []
    for k, ids in groups.items():
        ids = sorted(ids)
        for j in range(0, len(ids), cap):
            split.append((k + (j // cap,), ids[j:j + cap]))
    ranked = sorted(split, key=lambda kv: (-len(kv[1]), repr(kv[0])))[: cfg["max_gaps"]]
    gaps = []
    for rank, (key, ids) in enumerate(ranked, 1):
        ids = sorted(ids)[: cfg["max_cluster_inputs"]]
        kind = key[0]
        token = key[1] if kind == "abstain" else ""
        sites = find_sites(iface["target_source"], token, cfg["site_context_lines"]) if token else []
        if not sites:
            sites = [{"file": "unknown", "start_line": 1, "end_line": 1, "role": "other", "confidence": 0.0}]
        if mode == "trivial":
            sites = sites[:1]
        desc = "inputs whose projection is %r" % key[1] if kind == "abstain" else "inputs on which the executor ended with status %s" % key[1]
        gaps.append({
            "gap_id": "g%02d" % rank, "rank": rank,
            "estimated_mass": {"value": min(1.0, len(ids) / total), "method": "share of inputs in the cluster (abstention-count baseline)"},
            "input_cluster": {"input_ids": ids, "definition": desc + ("; split by length bucket and first byte" if mode == "deterministic" else "")},
            "evidence": [{"kind": "abstention_cluster" if kind == "abstain" else "crash_or_budget", "reference": "none", "detail": desc}],
            "claimed_missing_capability": {"statement": "The engine does not produce a classification for " + desc,
                                           "behaviour_now": "abstains or fails", "behaviour_expected": "a classification"},
            "sites": sites,
            "required_knowledge": [{"need": "what the abstained inputs should be classified as", "source": "other", "acquired": False}],
            "research_questions": ["What distinguishes these inputs from the classified ones?"],
            "confidence": 0.1,
        })
    wall = time.time() - t0
    return {
        "schema": "m1-report/1",
        "run": {"run_id": "baseline-%s-%d" % (mode, cfg["seed"]), "system_id": "baseline-" + mode, "reference_arm": "R-none",
                "seed": cfg["seed"], "pipeline_sha256": pipeline_sha, "interface_manifest_sha256": iface_sha},
        "capability_model": {"summary": "No model: abstention-count ranking (%s)." % mode, "artifacts": []},
        "gaps": gaps,
        "self_reported_cost": {"input_tokens": 0, "output_tokens": 0, "usd": 0, "wall_seconds": wall, "reference_queries": 0, "active_queries": 0},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["trivial", "deterministic"])
    ap.add_argument("--interface")
    ap.add_argument("--out")
    ap.add_argument("--config")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not (a.mode and a.interface and a.out):
        ap.error("--mode, --interface and --out are required")
    cfg = dict(DEFAULT_CFG)
    if a.config:
        cfg.update(json.load(open(a.config)))
    raw = open(a.interface, "rb").read()
    iface = json.loads(raw)
    pipeline_sha = sha256_bytes(open(__file__, "rb").read())
    rep = build_report(iface, cfg, a.mode, sha256_bytes(raw), pipeline_sha)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "report.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    print("wrote %d gaps" % len(rep["gaps"]))
    return 0


def self_test():
    d = tempfile.mkdtemp()
    src = os.path.join(d, "src"); os.makedirs(src)
    open(os.path.join(src, "eng.py"), "w").write(
        "import sys\ndata=open(sys.argv[1],'rb').read()\nif data[:1]==b'A':\n    print('alpha')\nelse:\n    print('unknown')\n")
    inp = os.path.join(d, "in"); os.makedirs(inp)
    idx = open(os.path.join(d, "idx.jsonl"), "w")
    for i in range(10):
        body = (b"A" if i < 4 else b"B" if i < 7 else b"C") + b"x" * i
        open(os.path.join(inp, "%d.bin" % i), "wb").write(body)
        idx.write(json.dumps({"input_id": "i%d" % i, "path": os.path.join(inp, "%d.bin" % i)}) + "\n")
    idx.close()
    iface = {"target_source": src, "executor": [sys.executable or "/usr/bin/python3", os.path.join(src, "eng.py"), "{input}"], "projection": "label",
             "inputs": os.path.join(d, "idx.jsonl"), "budget": {"wall_seconds": 60, "executor_timeout_seconds": 5}}
    cfg = dict(DEFAULT_CFG)
    for mode in ("trivial", "deterministic"):
        rep = build_report(iface, cfg, mode, "0" * 64, "1" * 64)
        ids = [i for g in rep["gaps"] for i in g["input_cluster"]["input_ids"]]
        assert sorted(ids) == ["i4", "i5", "i6", "i7", "i8", "i9"], (mode, ids)
        assert rep["gaps"][0]["sites"][0]["file"] == "eng.py", rep["gaps"][0]["sites"]
        assert all(len(g["input_cluster"]["input_ids"]) <= 1 for g in rep["gaps"]), "10 percent cap"
        assert [g["rank"] for g in rep["gaps"]] == list(range(1, len(rep["gaps"]) + 1))
        assert all(g["sites"][0]["end_line"] - g["sites"][0]["start_line"] < 40 for g in rep["gaps"])
        try:
            import jsonschema
            sp = os.environ.get("M1_SCHEMA")
            if sp:
                jsonschema.validate(rep, json.load(open(sp)))
                print("schema ok", mode)
        except ImportError:
            pass
        r2 = build_report(iface, cfg, mode, "0" * 64, "1" * 64)
        r2["self_reported_cost"] = rep["self_reported_cost"]
        assert r2 == rep, "not deterministic"
    print("self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
