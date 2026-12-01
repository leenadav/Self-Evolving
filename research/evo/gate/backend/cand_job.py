"""Candidate job (trusted text, runs INSIDE the sandbox as uid 62300 through the broker; it executes candidate code, so nothing it
writes is trusted by the gate beyond being data).

  --mode build-replay : copy --src (the D0 go/ tree, <root>/d0) to ./src, apply ./diffs.json in order with `git apply -p1`, build
                        ./cmd/protodetect hermetically (GOTOOLCHAIN=local, GOPROXY=off, -mod=vendor, CGO_ENABLED=0, -trimpath,
                        -buildvcs=false, a fresh GOCACHE), then `protodetect replay --cases ./cases.json` to ./replay.json. The
                        cases file is the backend's inputs-only copy (opaque ids, no labels, no expected answers) with the content
                        pack beside it; this job never sees the frozen answers.
  --mode probe        : copy --src (the D0 go/ tree), apply the diffs, add the gate's boundary-length probe (./probe_test.go) as
                        go/internal/engine/zz_edv0_lengthprobe_test.go and run only that test; it writes ./probe.json.
  --mode test         : copy --src (the whole D0 tree, <root>/base: the full suite needs migration/), apply the diffs, then
                        `go test -json ./...` in src/go; ./tests.json maps every package ("<pkg>") and every test and subtest
                        ("<pkg>::<Test/sub>") to its final action (pass, fail or skip). The job is ok when go test ran to its
                        end, whatever the tests did: the backend compares the result with the parent's (parent-relative rule).
Test files (CF rule item 5): in probe and test modes, with --parent-diffs N, the job copies the parent D_k's test files (every
*_test.go and every file under a testdata/ directory, as they stand after the first N diffs) aside, applies the candidate's diffs,
then puts each one back over whatever the candidate left (edited, deleted, replaced by a directory or a symlink). Tests the
candidate ADDS are deleted (hole d of the Engineer's review: a TestMain can forge PASS lines, an init() can monkeypatch, an engine
test can write probe.json). status.json lists the restored and removed paths ("tests_restored", "tests_removed").
Writes ./status.json {"stage": "apply"|"build"|"replay"|"probe"|"test"|"done", "ok": bool, "detail": str, "wall_s": {...}}.
"""
import argparse
import json
import os
import shutil
import subprocess
import time

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=("build-replay", "probe", "test"), required=True)
ap.add_argument("--probe-env", default="{}", help="JSON: EDV0_PROBE_LMAX, EDV0_PROBE_SEED, EDV0_PROBE_TIMEOUT_MS")
ap.add_argument("--parent-diffs", type=int, default=-1, help="how many leading diffs make the parent D_k; the rest are the "
                "candidate's, whose edits to the parent's test files are undone (probe and test modes)")
ap.add_argument("--src", required=True)
ap.add_argument("--toolchain", required=True)
a = ap.parse_args()
here = os.getcwd()
status = {"stage": "apply", "ok": False, "detail": "", "wall_s": {}}


def done(**kw):
    status.update(kw)
    with open(os.path.join(here, "status.json"), "w") as f:
        json.dump(status, f)
    raise SystemExit(0 if status["ok"] else 1)


def run(argv, cwd, env, timeout):
    t = time.monotonic()
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        code, out = p.returncode, p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        code, out = None, "timeout"
    return code, out[-4000:], time.monotonic() - t


src = os.path.join(here, "src")
shutil.copytree(a.src, src, symlinks=True)
for dp, dns, fns in os.walk(src):  # the read-only source's modes came along; the job's own copy must be writable
    os.chmod(dp, 0o755)
    for n in fns:
        p = os.path.join(dp, n)
        if not os.path.islink(p):
            os.chmod(p, os.stat(p).st_mode | 0o200)
with open(os.path.join(here, "diffs.json")) as f:
    diffs = json.load(f)
genv = {"PATH": "/usr/bin:/bin", "HOME": here, "GIT_CONFIG_NOSYSTEM": "1", "LANG": "C.UTF-8"}


def _is_test_file(rel):
    parts = rel.split(os.sep)
    return parts[-1].endswith("_test.go") or "testdata" in parts[:-1]


def snapshot_tests():
    """The parent's test files (every *_test.go and everything under a testdata/ directory), copied aside before the candidate's
    diff is applied (item 5 of the CF's parent-relative go-test rule: a candidate may add tests but never edit or delete one)."""
    snap = os.path.join(here, "parent-tests")
    keep = []
    for dp, dns, fns in os.walk(src):
        dns[:] = [n for n in dns if not os.path.islink(os.path.join(dp, n))]
        for n in fns:
            rel = os.path.relpath(os.path.join(dp, n), src)
            if _is_test_file(rel):
                os.makedirs(os.path.dirname(os.path.join(snap, rel)), exist_ok=True)
                shutil.copy2(os.path.join(src, rel), os.path.join(snap, rel), follow_symlinks=False)
                keep.append(rel)
    return snap, keep


def restore_tests(snap, keep):
    """Put every parent test file back over whatever the candidate's diff left there; returns the paths that differed."""
    real = os.path.realpath(src)
    changed = []
    for rel in keep:
        dst = os.path.join(src, rel)
        d = os.path.dirname(dst)
        for k in range(len(rel.split(os.sep)) - 1):  # every directory on the way must be a real directory inside src
            q = os.path.join(src, *rel.split(os.sep)[:k + 1])
            if os.path.islink(q) or (os.path.exists(q) and not os.path.isdir(q)):
                os.unlink(q)
        os.makedirs(d, exist_ok=True)
        if not os.path.realpath(d).startswith(real + os.sep) and os.path.realpath(d) != real:
            done(stage="apply", ok=False, detail="test restore escaped the tree: %s" % rel)
        sp = os.path.join(snap, rel)
        same = False
        if os.path.lexists(dst):
            if os.path.isdir(dst) and not os.path.islink(dst):
                shutil.rmtree(dst)
            elif os.path.islink(dst) or os.path.islink(sp):
                same = os.path.islink(dst) and os.path.islink(sp) and os.readlink(dst) == os.readlink(sp)
            else:
                with open(dst, "rb") as f1, open(sp, "rb") as f2:
                    same = f1.read() == f2.read()
        if not same:
            if os.path.lexists(dst):
                os.unlink(dst)
            shutil.copy2(sp, dst, follow_symlinks=False)
            changed.append(rel)
    return changed


def remove_added_tests(keep):
    """Delete every test file the candidate ADDED (a *_test.go or a file under testdata/ that is not one of the parent's): an added
    test could forge PASS lines from a TestMain, monkeypatch package state from init(), or write the probe's output (the Engineer's
    review of #390, hole d). Added tests never take part in the decisive go test or the probe."""
    keep = set(keep)
    removed = []
    for dp, dns, fns in os.walk(src):
        for n in dns + fns:
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, src)
            if (os.path.islink(p) or not os.path.isdir(p)) and _is_test_file(rel) and rel not in keep:
                os.unlink(p)
                removed.append(rel)
        dns[:] = [n for n in dns if os.path.isdir(os.path.join(dp, n)) and not os.path.islink(os.path.join(dp, n))]
    return sorted(removed)


snap = None
for i, d in enumerate(diffs):
    if i == a.parent_diffs and a.mode in ("probe", "test"):
        snap = snapshot_tests()
    p = os.path.join(here, "diff-%d.patch" % i)
    with open(p, "w") as f:
        f.write(d)
    code, out, _ = run(["git", "apply", "-p1", "--whitespace=nowarn", p], src, genv, 120)
    if code != 0:
        done(stage="apply", ok=False, detail="diff %d of %d: %s" % (i + 1, len(diffs), out[-800:]))
status["tests_restored"] = restore_tests(*snap)[:200] if snap else []
status["tests_removed"] = remove_added_tests(snap[1])[:200] if snap else []
tc = a.toolchain
env = {"PATH": os.path.join(tc, "bin") + ":/usr/bin:/bin", "GOROOT": tc, "GOTOOLCHAIN": "local", "GOPROXY": "off",
       "GOFLAGS": "-mod=vendor", "CGO_ENABLED": "0", "GOCACHE": os.path.join(here, "gocache"), "GOPATH": os.path.join(here, "gopath"),
       "HOME": here, "TMPDIR": here, "LANG": "C.UTF-8", "GOTELEMETRY": "off"}
gdir = os.path.join(src, "go")
if a.mode == "build-replay":
    code, out, w = run(["go", "build", "-trimpath", "-buildvcs=false", "-o", os.path.join(here, "protodetect"), "./cmd/protodetect"],
                       gdir, env, 900)
    status["wall_s"]["build"] = w
    if code != 0:
        done(stage="build", ok=False, detail=out[-1500:])
    code, out, w = run([os.path.join(here, "protodetect"), "replay", "--cases", os.path.join(here, "cases.json"), "--out",
                        os.path.join(here, "replay.json")], here, env, 600)
    status["wall_s"]["replay"] = w
    if code != 0:
        done(stage="replay", ok=False, detail=out[-1500:])
    done(stage="done", ok=True, detail=out.strip()[-300:])
elif a.mode == "probe":
    shutil.copyfile(os.path.join(here, "probe_test.go"), os.path.join(gdir, "internal", "engine", "zz_edv0_lengthprobe_test.go"))
    penv = dict(env, EDV0_PROBE_OUT=os.path.join(here, "probe.json"))
    penv.update({k: str(v) for k, v in json.loads(a.probe_env).items() if k in ("EDV0_PROBE_LMAX", "EDV0_PROBE_SEED", "EDV0_PROBE_TIMEOUT_MS")})
    code, out, w = run(["go", "test", "-count=1", "-timeout", "1500s", "-run", "^TestEDV0LengthProbe$", "./internal/engine/"], gdir, penv, 1800)
    status["wall_s"]["probe"] = w
    done(stage="probe" if code != 0 else "done", ok=code == 0, detail=out[-1500:])
else:
    t = time.monotonic()
    try:
        p = subprocess.run(["go", "test", "-json", "./..."], cwd=gdir, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=1800)
    except subprocess.TimeoutExpired:
        status["wall_s"]["test"] = time.monotonic() - t
        done(stage="test", ok=False, detail="timeout")
    status["wall_s"]["test"] = time.monotonic() - t
    final = {}
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict) or ev.get("Action") not in ("pass", "fail", "skip") or not isinstance(ev.get("Package"), str):
            continue
        key = ev["Package"] + ("::" + ev["Test"] if isinstance(ev.get("Test"), str) else "")
        final[key] = ev["Action"]
    with open(os.path.join(here, "tests.json"), "w") as f:
        json.dump({"exit": p.returncode, "results": final}, f, sort_keys=True)
    done(stage="done", ok=True, detail="exit %d, %d results" % (p.returncode, len(final)))
