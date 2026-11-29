#!/usr/bin/env python3
"""Deterministic M2 baseline (independently agent-authored, no LLM, stdlib only, Python 3.9).

For one gap of an m1-report/1 (its sites), enumerates single-edit candidates in the target source in a fixed
order and writes spaces/<gap_id>.json (m2-space/1, enumerated) plus candidates.jsonl and ordering.txt.
Edits (generic, no target knowledge): (1) replace an integer literal in a site line by another integer literal
found in the same file (a value_set from code); (2) flip a comparison operator on a site line.
  baseline_m2.py --report report.json --interface interface.json --out DIR --gap-id g01 [--max-candidates N]
  baseline_m2.py --self-test
"""
import argparse, difflib, hashlib, json, os, re, sys, tempfile

INT = re.compile(r"(?<![\w.])(0x[0-9a-fA-F]+|\d+)(?![\w.])")
CMP = [("==", "!="), ("!=", "=="), ("<=", "<"), (">=", ">"), ("<", "<="), (">", ">=")]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def udiff(rel, old, new):
    return "".join(difflib.unified_diff(old, new, "a/" + rel, "b/" + rel, n=2))


def candidates(src, sites, cap):
    out = []
    seen = set()
    for s in sites:
        p = os.path.join(src, s["file"])
        if not os.path.isfile(p):
            continue
        lines = open(p, encoding="utf-8", errors="replace").read().splitlines(True)
        vals = sorted({m.group(1) for l in lines for m in INT.finditer(l)}, key=lambda v: (int(v, 0), v))
        for i in range(s["start_line"] - 1, min(s["end_line"], len(lines))):
            line = lines[i]
            for m in INT.finditer(line):
                for v in vals:
                    if v != m.group(1):
                        new = line[:m.start(1)] + v + line[m.end(1):]
                        out.append((s["file"], lines, i, new, "value_set"))
            for a, b in CMP:
                k = line.find(" %s " % a)
                if k >= 0:
                    out.append((s["file"], lines, i, line[:k] + " %s " % b + line[k + len(a) + 2:], "edit_template"))
                    break
    res = []
    for f, lines, i, new, kind in out:
        if new == lines[i]:
            continue
        nl = list(lines); nl[i] = new
        d = udiff(f, lines, nl)
        if d in seen:
            continue
        seen.add(d)
        res.append((d, kind))
        if len(res) >= cap:
            break
    return res


def build(report, iface, outdir, gap_id, cap, iface_sha, pipeline_sha):
    gap = next(g for g in report["gaps"] if g["gap_id"] == gap_id)
    cands = candidates(iface["target_source"], gap["sites"], cap)
    if not cands:
        raise SystemExit("no candidates for %s" % gap_id)
    os.makedirs(os.path.join(outdir, "spaces"), exist_ok=True)
    cp = os.path.join(outdir, "candidates_%s.jsonl" % gap_id)
    op = os.path.join(outdir, "ordering_%s.txt" % gap_id)
    ids = ["c%05d" % k for k in range(len(cands))]
    with open(cp, "w") as f:
        for cid, (d, _) in zip(ids, cands):
            f.write(json.dumps({"candidate_id": cid, "diff": d}, sort_keys=True) + "\n")
    with open(op, "w") as f:
        f.write("\n".join(ids) + "\n")
    kinds = sorted({k for _, k in cands})
    rep_sha = sha(json.dumps(report, sort_keys=True).encode())
    rec = {
        "schema": "m2-space/1",
        "run": {"run_id": "baseline-m2-det", "system_id": "baseline-m2-deterministic", "reference_arm": report["run"]["reference_arm"],
                "seed": 0, "pipeline_sha256": pipeline_sha, "interface_manifest_sha256": iface_sha},
        "gap_ref": {"mode": "end_to_end", "m1_report_sha256": rep_sha, "gap_id": gap_id},
        "space": {"representation": "enumerated", "size": len(cands),
                  "candidates": {"path": os.path.basename(cp), "sha256": sha(open(cp, "rb").read())},
                  "ordering": {"path": os.path.basename(op), "sha256": sha(open(op, "rb").read())}},
        "components": [{"component_id": "site", "kind": "site", "source": "code"}] +
                      [{"component_id": k, "kind": k, "source": "code"} for k in kinds],
    }
    with open(os.path.join(outdir, "spaces", gap_id + ".json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--report"); ap.add_argument("--interface"); ap.add_argument("--out")
    ap.add_argument("--gap-id"); ap.add_argument("--max-candidates", type=int, default=2000)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    raw = open(a.interface, "rb").read()
    rec = build(json.load(open(a.report)), json.loads(raw), a.out, a.gap_id, a.max_candidates,
                sha(raw), sha(open(__file__, "rb").read()))
    print("space size", rec["space"]["size"])
    return 0


def self_test():
    d = tempfile.mkdtemp(); src = os.path.join(d, "src"); os.makedirs(src)
    open(os.path.join(src, "e.py"), "w").write("LIM = 4\nif n == 7:\n    r = 1\nelif n < 9:\n    r = 2\n")
    iface = {"target_source": src}
    report = {"run": {"reference_arm": "R-none"}, "gaps": [{"gap_id": "g01", "sites": [
        {"file": "e.py", "start_line": 2, "end_line": 4, "role": "other", "confidence": 0.1}]}]}
    r1 = build(report, iface, os.path.join(d, "o1"), "g01", 2000, "0" * 64, "1" * 64)
    r2 = build(report, iface, os.path.join(d, "o2"), "g01", 2000, "0" * 64, "1" * 64)
    assert r1 == r2 and r1["space"]["size"] > 5
    c = [json.loads(l) for l in open(os.path.join(d, "o1", "candidates_g01.jsonl"))]
    assert len({x["diff"] for x in c}) == len(c) == r1["space"]["size"]
    ords = open(os.path.join(d, "o1", "ordering_g01.txt")).read().split()
    assert sorted(ords) == sorted(x["candidate_id"] for x in c)
    sp = os.environ.get("M2_SCHEMA")
    if sp:
        import jsonschema
        jsonschema.validate(r1, json.load(open(sp))); print("schema ok")
    print("self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
