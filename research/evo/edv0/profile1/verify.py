#!/usr/bin/env python3
"""Check the profile/1 compiler on a real tree: compile, build twice (equal binary sha), go vet, gofmt, then replay a traffic
file and compare the engine's answer with the reference semantics (compile.matches) on every row. Dev-only.

  python3 verify.py --tree GAP_TREE --work NEW_DIR --traffic TRAFFIC.jsonl PROFILE.json [...]

GAP_TREE is an extracted (scratch) protocol-detector tree, e.g. e5c0f90 with a whole-family removal applied; it is copied, never
edited. For every row of TRAFFIC (hex, transport, label only), with the profile of label L compiled in:
  agree      the engine answers "identified L" exactly when compile.matches says the profile matches
  engine_only / reference_only   the disagreements (any disagreement is a compiler bug or a stated limit; listed)
  regressions  rows the reference does NOT match whose answer moved between the uncompiled tree and the compiled one
               (reported as "other rows changed: R of N", N = rows the reference does not match, all families)
  binary_equal_to_uncompiled  for an EMPTY profile (a no-op) the compiled binary must equal the uncompiled one
Writes WORK/verify.json. Exit 1 if the two builds differ, vet fails, gofmt flags a generated file, or a UDP row disagrees."""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import compile as C  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import families as F  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from adapter.protocol import observe as O  # noqa: E402


def load_rows(path):
    out = []
    with open(path) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                out.append({"data": bytes.fromhex(r["hex"]), "transport": r["transport"], "label": r["label"]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--no-regressions", action="store_true",
                    help="skip building the uncompiled tree; by default it is built and every row whose answer the compiled "
                         "rules move without the reference matching is counted as a regression")
    ap.add_argument("profiles", nargs="+")
    a = ap.parse_args(argv)
    if os.path.exists(a.work):
        raise SystemExit("--work exists; use a fresh directory")
    os.makedirs(a.work)
    profs = []
    for p in a.profiles:
        with open(p) as f:
            profs.append(C.canonical(json.load(f)))
    cache = os.path.join(a.work, "cache")
    shas, report = [], None
    for k in ("1", "2"):
        tree = os.path.join(a.work, "tree" + k)
        shutil.copytree(a.tree, tree, symlinks=True)
        rep = C.apply(tree, profs)
        report = report or rep
        if rep != report:
            raise SystemExit("compile report differs between two applies")
        r = B.compile_tree(tree, os.path.join(a.work, "bin" + k), cache)
        if not r.get("ok"):
            raise SystemExit("build failed: %s" % r.get("error"))
        shas.append(r["artifact_sha256"])
    tree, binary = os.path.join(a.work, "tree1"), os.path.join(a.work, "bin1", "artifact")
    gr = B.goroot()
    vet = subprocess.run(B._jail(["go", "vet", "./internal/engine", "./internal/protocols/framed"]), cwd=os.path.join(tree, "go"),
                         env=B._env(gr, cache), capture_output=True, text=True)
    fmt = [] if not report["touched"] else subprocess.run([os.path.join(gr, "bin", "gofmt"), "-l", os.path.relpath(C.FRAMED, "go"), os.path.relpath(C.HOOK, "go")],
                         cwd=os.path.join(tree, "go"), capture_output=True, text=True).stdout.split()
    rows = load_rows(a.traffic)
    items = [("r%05d" % i, FR.encode(r["transport"], [("C", r["data"])])) for i, r in enumerate(rows)]
    proj = O.project_bytes(binary, items)
    before, sha0 = None, None
    if not a.no_regressions:
        r0 = B.compile_tree(a.tree, os.path.join(a.work, "bin0"), cache)
        if not r0.get("ok"):
            raise SystemExit("build of the uncompiled tree failed: %s" % r0.get("error"))
        before, sha0 = O.project_bytes(r0["artifact"], items), r0["artifact_sha256"]
    labels = {p["label"]: p for p in profs}
    out = {"agree": 0, "engine_only": [], "reference_only": [], "rows": len(rows), "regressions": [], "repaired": 0,
           "other_rows": 0, "rows_changed": 0}
    for i, r in enumerate(rows):
        head = proj["r%05d" % i].split(";", 1)[0].strip()
        st, _, fam = head.partition(" ")
        eng = {lab for lab in labels if st == "identified" and fam == F.norm(lab)}
        ref = {lab for lab, p in labels.items() if C.matches(p, r["transport"], r["data"])}
        if before is not None:
            out["other_rows"] += not ref
            out["rows_changed"] += before["r%05d" % i] != proj["r%05d" % i]
            if not ref and before["r%05d" % i] != proj["r%05d" % i]:
                out["regressions"].append({"row": i, "label": r["label"], "before": before["r%05d" % i], "after": proj["r%05d" % i]})
            elif ref and r["label"] in ref:
                out["repaired"] += 1
        if eng == ref:
            out["agree"] += 1
            continue
        rec = {"row": i, "transport": r["transport"], "engine": proj["r%05d" % i], "reference": sorted(ref)}
        (out["engine_only"] if eng - ref else out["reference_only"]).append(rec)
    udp_bad = [x for x in out["engine_only"] + out["reference_only"] if x["transport"] == "udp"]
    res = {"compile_report": report, "binary_sha256": shas, "deterministic": shas[0] == shas[1], "vet_ok": vet.returncode == 0,
           "vet_log": (vet.stderr or vet.stdout)[-1500:], "gofmt_flagged": fmt, "replay": out, "udp_disagreements": len(udp_bad),
           "uncompiled_binary_sha256": sha0, "binary_equal_to_uncompiled": None if sha0 is None else shas[0] == sha0}
    if before is not None:
        res["other_rows_changed"] = "%d of %d" % (len(out["regressions"]), out["other_rows"])
    with open(os.path.join(a.work, "verify.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({"deterministic": res["deterministic"], "vet_ok": res["vet_ok"], "gofmt_flagged": fmt, "rows": len(rows),
                      "agree": out["agree"], "engine_only": len(out["engine_only"]), "reference_only": len(out["reference_only"]),
                      "regressions": None if before is None else len(out["regressions"]),
                      "other_rows_changed": res.get("other_rows_changed"), "rows_changed": out["rows_changed"],
                      "binary_equal_to_uncompiled": res["binary_equal_to_uncompiled"], "empty": report["empty"],
                      "dispatch": {e["label"]: e["dispatch"] for e in report["labels"]},
                      "catalog": {e["label"]: e["catalog"] for e in report["labels"]}}, sort_keys=True))
    ok = res["deterministic"] and res["vet_ok"] and not fmt and not udp_bad and not out["regressions"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
