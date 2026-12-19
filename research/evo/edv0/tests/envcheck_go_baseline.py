"""Envcheck (run by hand; needs the pinned Go and a base tree): T1 baseline mode on a real go test.
  python3 -B tests/envcheck_go_baseline.py TREE WORK
1. make_baseline on TREE (packages ./internal/engine) -> its failing list.
2. go_test with that baseline and an empty diff -> pass, no new failures, blind spots = the baseline.
3. Plant: a diff that changes engine.Lookahead 24 -> 25 -> fail, new failures named.
4. Plant: a baseline that lists one extra (fake) failing test -> pass, that test reported in baseline_not_failing."""
import difflib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import build as B   # noqa: E402
TREE, WORK = sys.argv[1], sys.argv[2]
PK = ("./internal/engine",)
os.makedirs(WORK, exist_ok=True)
cache = os.path.join(WORK, "cache")
base = B.make_baseline(TREE, cache, PK)
print("baseline failing:", len(base["failing"]), base["sha256"][:12])
r = B.go_test(TREE, "", cache, PK, baseline=base)
assert r["result"] == "pass" and r["new_failures"] == [] and r["blind_spots"]["count"] == len(base["failing"]), r
src = open(os.path.join(TREE, "go/internal/engine/dispatch.go")).read()
assert src.count("const Lookahead = 24\n") == 1
new = src.replace("const Lookahead = 24\n", "const Lookahead = 25\n")
diff = "".join(difflib.unified_diff(src.splitlines(True), new.splitlines(True), "a/go/internal/engine/dispatch.go",
                                    "b/go/internal/engine/dispatch.go"))
r = B.go_test(TREE, diff, cache, PK, baseline=base)
assert r["result"] == "fail" and r["new_failures"], r
print("plant added failure: fail,", len(r["new_failures"]), "new, e.g.", r["new_failures"][:2])
fake = dict(base, failing=sorted(base["failing"] + ["example.org/fake TestGone"]))
fake["sha256"] = B.baseline_sha(fake)
r = B.go_test(TREE, "", cache, PK, baseline=fake)
assert r["result"] == "pass" and "example.org/fake TestGone" in r["baseline_not_failing"], r
print("plant removed baseline test: reported", r["baseline_not_failing"])
print(json.dumps({"envcheck": "ok"}))
