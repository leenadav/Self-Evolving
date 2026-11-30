#!/usr/bin/env python3
"""Derive the go/-closed test subset for a pinned base (the CF's design, 30 Nov): the top-level Go tests that pass, twice, on the
untouched go/ tree of the base with nothing else beside it (no migration/, RISKS.md, signatures-example.json). The learner-side
dev_verify then runs only these; the full suite runs at the gate.

    python3 -B adapter/protocol/derive_go_subset.py --base e5c0f90 --out adapter/protocol/go_subset_e5c0f90.json [--repo PD]

The file lists the tests ("<package> <Test>") and the sha256 of the sorted, newline-joined list (build.load_subset checks it), the
base commit, the git tree of its go/ directory, the Go version, and the counts of both runs (pass, fail, skip)."""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import clone as CL  # noqa: E402


def run_once(go_tree, cache, packages):
    cmd = B._jail(["go", "test", "-json", "-short", "-count=1"] + list(packages))
    r = subprocess.run(cmd, cwd=go_tree, env=B._env(B.goroot(), cache), capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL)
    return B.test_events(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo")
    ap.add_argument("--packages", default="./internal/...")
    a = ap.parse_args()
    base, _ = CL.resolve_base(a.base)
    repo = a.repo or CL.default_repo()
    go_tree_id = subprocess.run(["git", "-C", repo, "rev-parse", base + ":go"], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory(prefix="evo_subset_") as tmp:
        full = os.path.join(tmp, "full")
        CL.materialize(full, repo, base)
        only = os.path.join(tmp, "only")
        os.makedirs(only)
        os.rename(os.path.join(full, "go"), os.path.join(only, "go"))
        listing = sorted(os.listdir(only))
        runs = [run_once(os.path.join(only, "go"), os.path.join(tmp, "cache"), [a.packages]) for _ in range(2)]
    tests = sorted(t for t in runs[0] if runs[0][t] == "pass" and runs[1].get(t) == "pass")
    unstable = sorted(t for t in set(runs[0]) | set(runs[1]) if runs[0].get(t) != runs[1].get(t))
    doc = {"about": "go/-closed Go test subset: top-level tests passing twice on the untouched go/ tree alone (derive_go_subset.py)",
           "base_commit": base, "go_tree": go_tree_id, "go_version": CL.pins()["go_version"], "packages": [a.packages],
           "flags": "-short -count=1, hermetic (GOPROXY=off GOTOOLCHAIN=local -mod=vendor, unshare -rn with loopback)",
           "tree_listing": listing, "runs": [dict(collections.Counter(r.values())) for r in runs], "unstable": unstable,
           "excluded_fail": sorted(t for t in runs[0] if runs[0][t] == "fail"), "excluded_skip": sorted(t for t in runs[0] if runs[0][t] == "skip"),
           "tests": tests, "sha256": hashlib.sha256("\n".join(tests).encode()).hexdigest()}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: doc[k] for k in ("base_commit", "go_tree", "runs", "sha256")} | {"tests": len(tests), "unstable": len(unstable)}))


if __name__ == "__main__":
    main()
