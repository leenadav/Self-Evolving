#!/usr/bin/env python3
"""SYNTH-B Go-level dev check on one WHOLE-FAMILY-1 gap set. Dev-only, report-only; it never reads a holdout file.

  python3 devcheck.py --set DIR --work DIR [--traffic DEV.jsonl] [--pd /home/user/protocol-detector] [--base e5c0f90]
                      [--policy core] [--tolerance default|0] [--transforms all|no-autokey|id|none] [--profile PROFILE.json]

DIR is a WHOLE-FAMILY-1 set directory; only its spec.json (the family label) and removal.patch are read. The dev rows come from
--traffic, by default dev set 1 traffic (Day 4 rev 3+: builders read no other traffic). Steps:
  1. learn the family's profile from --traffic (hex, transport, label only), unless --profile is given;
  2. export the base, build BASE; apply removal.patch, build GAP; emit the profile into the gap tree, build SYNTH;
     go vet and gofmt on the emitted packages (the pinned Go, offline, -mod=vendor, adapter build jail);
  3. replay every dev row (the client payload of a neutral-port flow) through the three binaries (adapter observe);
  4. report: family rows answered as the family (BASE, GAP, SYNTH); rows of every OTHER label whose answer moved between
     BASE and SYNTH (collateral; must be 0) and between BASE and GAP (the gap's own collateral, for reference);
     dev false admissions (SYNTH answers the family where the supplied label is not the family).
Writes WORK/report.json, WORK/synth.patch (the emitted change as a diff against the gap tree) and WORK/manifest.json (every
input file this run read, with sha256: the exposure record Day 4 rule section 1b asks for)."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import emit_go  # noqa: E402
import learn  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import families as F  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from adapter.protocol import observe as O  # noqa: E402


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def export(pd, base, dest):
    os.makedirs(dest)
    a = subprocess.run(["git", "-C", pd, "archive", base], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", dest], input=a.stdout, check=True)


def compile_or_die(tree, out, cache):
    r = B.compile_tree(tree, out, cache)
    if not r.get("ok"):
        raise SystemExit("build failed in %s: %s" % (tree, r.get("error")))
    return r


def vet(tree, cache):
    gr = B.goroot()
    env = B._env(gr, cache)
    pk = ["./internal/engine", "./internal/protocols/framed"]
    v = subprocess.run(B._jail(["go", "vet"] + pk), cwd=os.path.join(tree, "go"), env=env, capture_output=True, text=True)
    f = subprocess.run([os.path.join(gr, "bin", "gofmt"), "-l", "internal/engine", "internal/protocols/framed"],
                       cwd=os.path.join(tree, "go"), capture_output=True, text=True)
    return {"vet_ok": v.returncode == 0, "vet_log": (v.stderr or v.stdout)[-1500:], "gofmt_unformatted": f.stdout.split()}


def project(binary, rows):
    items = [("r%05d" % i, FR.encode(r["transport"], [("C", r["data"])])) for i, r in enumerate(rows)]
    return O.project_bytes(binary, items)


def answer_family(projection):
    head = projection.split(";", 1)[0].strip()
    st, _, fam = head.partition(" ")
    return fam if st == "identified" else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--pd", default="/home/user/protocol-detector")
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--policy", default="core", choices=("full", "core", "minimal"))
    ap.add_argument("--profile")
    ap.add_argument("--traffic", default=next(iter(learn.ALLOWED_TRAFFIC)),
                    help="must be the allow-listed dev set 1 file with its pinned sha256 (learn.ALLOWED_TRAFFIC)")
    ap.add_argument("--tolerance", choices=("default", "0"), default="default")
    ap.add_argument("--transforms", choices=sorted(learn.TRANSFORM_SETS), default="all")
    ap.add_argument("--library", choices=("menu", "own"), default="menu")
    a = ap.parse_args(argv)
    learn.configure(a.tolerance, a.transforms, library=a.library)
    with open(os.path.join(a.set, "spec.json")) as f:
        spec = json.load(f)
    fam, dev = spec["family"], a.traffic
    learn.allowed(dev)  # dev set 1 path and pinned sha256, checked before anything is built
    rows = learn.load(dev)
    if a.profile:
        with open(a.profile) as f:
            prof = json.load(f)
    else:
        prof = learn.profile(rows, fam, a.policy)
    if os.path.exists(a.work):
        raise SystemExit("--work %s exists; use a fresh directory" % a.work)
    os.makedirs(a.work)
    with open(os.path.join(a.work, "profile.json"), "w") as f:
        json.dump(prof, f, indent=1, sort_keys=True)
    cache = os.path.join(a.work, "cache")
    trees = {k: os.path.join(a.work, "tree_" + k) for k in ("base", "gap", "synth")}
    export(a.pd, a.base, trees["base"])
    shutil.copytree(trees["base"], trees["gap"], symlinks=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", os.path.abspath(os.path.join(a.set, "removal.patch"))],
                   cwd=trees["gap"], check=True)
    shutil.copytree(trees["gap"], trees["synth"], symlinks=True)
    touched = emit_go.apply(trees["synth"], [prof])
    diff = subprocess.run(["diff", "-ruN", "tree_gap", "tree_synth"], cwd=a.work, capture_output=True, text=True).stdout
    with open(os.path.join(a.work, "synth.patch"), "w") as f:
        f.write(diff)
    bins = {k: compile_or_die(t, os.path.join(a.work, "bin_" + k), cache)["artifact"] for k, t in trees.items()}
    v = vet(trees["synth"], cache)
    proj = {k: project(b, rows) for k, b in bins.items()}
    ids = ["r%05d" % i for i in range(len(rows))]
    norm = F.norm(fam)
    fam_ids = [i for i, r in zip(ids, rows) if r["label"] == fam]
    other = [i for i, r in zip(ids, rows) if r["label"] != fam]
    rep = {"set": spec.get("set"), "family": fam, "base": a.base, "policy": prof["policy"], "rows": len(rows),
           "dev_sha256": sha(dev), "removal_patch_sha256": sha(os.path.join(a.set, "removal.patch")),
           "synth_patch_sha256": hashlib.sha256(diff.encode()).hexdigest(), "touched": touched,
           "profile_rules": len(prof["rules"]), "profile_predicates": sum(len(r["preds"]) for r in prof["rules"]),
           "supplied": prof.get("supplied", []), "go_check": v,
           "family_rows": len(fam_ids),
           "family_answered": {k: sum(1 for i in fam_ids if answer_family(proj[k][i]) == norm) for k in bins},
           "false_admissions": {k: sum(1 for i in other if answer_family(proj[k][i]) == norm) for k in bins},
           "moved_vs_base": {k: sum(1 for i in other if proj[k][i] != proj["base"][i]) for k in ("gap", "synth")},
           # a regression: a non-family row the removal left alone (GAP == BASE) whose answer SYNTH moves
           "regressions": sum(1 for i in other if proj["gap"][i] == proj["base"][i] != proj["synth"][i]),
           "collateral_examples": [{"label": rows[int(i[1:])]["label"], "base": proj["base"][i], "synth": proj["synth"][i]}
                                   for i in other if proj["gap"][i] == proj["base"][i] != proj["synth"][i]][:10]}
    rep["settings"] = prof.get("settings")
    with open(os.path.join(a.work, "report.json"), "w") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
    reads = [os.path.abspath(x) for x in [dev, os.path.join(a.set, "spec.json"), os.path.join(a.set, "removal.patch")]
             + ([a.profile] if a.profile else [])]
    with open(os.path.join(a.work, "manifest.json"), "w") as f:
        json.dump({"reads": [{"path": x, "sha256": sha(x)} for x in reads],
                   "also": "protocol-detector %s via git archive (source tree only)" % a.base}, f, indent=1, sort_keys=True)
    print(json.dumps({k: rep[k] for k in ("set", "family", "policy", "family_rows", "family_answered", "false_admissions",
                                          "regressions", "moved_vs_base", "profile_predicates")}, sort_keys=True))
    print("vet ok: %s, gofmt unformatted: %s" % (v["vet_ok"], v["gofmt_unformatted"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
