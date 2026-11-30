#!/usr/bin/env python3
"""Derive the go/-closed test subset (the CF's design, 30 Nov): the top-level Go tests that pass, twice, on a go/ tree alone (no
migration/, RISKS.md, signatures-example.json). The learner-side dev_verify (local_go_test="subset") then runs only these; the full
suite runs at the gate.

CUSTODY (CF, 30 Nov): for E2E-1 the subset must be derived on the D0 learner tree itself, by the key holder or the driver in custody,
once, before the draw, and only its sha256 and counts are ledgered. A list derived from a public base must never ship to learners:
diffing it against an arm's own tree would reveal which tests were pruned. Never commit a derived list to this repository.

    python3 -B adapter/protocol/derive_go_subset.py --go-tree D0/go --out SUBSET.json          (the learner's go/ tree, in custody)
    python3 -B adapter/protocol/derive_go_subset.py --base e5c0f90 --out SUBSET.json [--repo PD]  (development only)

The file lists the tests ("<package> <Test>") and the sha256 of the sorted, newline-joined list (build.load_subset checks it), the
base commit, the git tree of its go/ directory, the Go version, and the counts of both runs (pass, fail, skip)."""
import argparse
import collections
import hashlib
import json
import os
import shutil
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
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--base", help="a pinned base (development only)")
    g.add_argument("--go-tree", help="a go/ directory, e.g. the D0 learner tree (custody)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo")
    ap.add_argument("--packages", default="./internal/...")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="evo_subset_") as tmp:
        only = os.path.join(tmp, "only")
        os.makedirs(only)
        if a.base:
            base, _ = CL.resolve_base(a.base)
            repo = a.repo or CL.default_repo()
            full = os.path.join(tmp, "full")
            CL.materialize(full, repo, base)
            os.rename(os.path.join(full, "go"), os.path.join(only, "go"))
        else:
            base = None
            shutil.copytree(a.go_tree, os.path.join(only, "go"), symlinks=True)
        go_tree_id = CL.tree_id(os.path.join(only, "go"))
        listing = sorted(os.listdir(only))
        runs = [run_once(os.path.join(only, "go"), os.path.join(tmp, "cache"), [a.packages]) for _ in range(2)]
    tests = sorted(t for t in runs[0] if runs[0][t] == "pass" and runs[1].get(t) == "pass")
    unstable = sorted(t for t in set(runs[0]) | set(runs[1]) if runs[0].get(t) != runs[1].get(t))
    doc = {"about": "go/-closed Go test subset: top-level tests passing twice on the untouched go/ tree alone (derive_go_subset.py)",
           "base_commit": base, "go_tree_sha256": go_tree_id, "go_version": CL.pins()["go_version"], "packages": [a.packages],
           "flags": "-short -count=1, hermetic (GOPROXY=off GOTOOLCHAIN=local -mod=vendor, unshare -rn with loopback)",
           "tree_listing": listing, "runs": [dict(collections.Counter(r.values())) for r in runs], "unstable": unstable,
           "excluded_fail": sorted(t for t in runs[0] if runs[0][t] == "fail"), "excluded_skip": sorted(t for t in runs[0] if runs[0][t] == "skip"),
           "tests": tests, "sha256": hashlib.sha256("\n".join(tests).encode()).hexdigest()}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    # Printed for the ledger: hashes and counts only, never test names.
    print(json.dumps({"go_tree_sha256": go_tree_id, "runs": doc["runs"], "sha256": doc["sha256"], "tests": len(tests), "unstable": len(unstable)},
                     sort_keys=True))


if __name__ == "__main__":
    main()
