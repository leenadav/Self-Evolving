"""Hermetic, reproducible candidate build of the isolated detector clone.

A candidate is a unified diff against the clone. `build(tree, diff)` copies the tree to a fresh scratch directory, refuses a diff that
touches build configuration, tests or frozen answers, applies it with `git apply`, and builds `./cmd/protodetect` with the pinned Go:
GOTOOLCHAIN=local, GOPROXY=off, -mod=vendor, CGO_ENABLED=0, -trimpath, -buildvcs=false, a stripped environment, inside `unshare -rn`
(an empty network namespace; only loopback is up). The result is a binary plus the tree's content pack beside it, or a build failure with its log.
`go_test` runs the clone's Go tests the same way.

    python3 -B build.py --tree {tree} --out {out} --cache {cache} [--base CLONE --sub go/internal]
        (M2's compiled-target `rebuild` entry: writes {out}/artifact; with --base, {tree} is the edited copy of CLONE/go/internal)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from adapter.protocol import clone as CL  # noqa: E402

# Paths a candidate may never touch: build configuration, vendored code, tests and test data, the frozen reference answers, CI.
FROZEN = [re.compile(x) for x in (r"(^|/)go\.(mod|sum)$", r"(^|/)vendor/", r"_test\.go$", r"(^|/)testdata/", r"^migration/", r"^\.github/",
                                  r"(^|/)Makefile$", r"\.sh$", r"^tools/", r"(^|/)\.evo_admitted\.jsonl$")]


class DiffRefused(Exception):
    pass


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def diff_paths(diff):
    paths = set()
    for line in diff.splitlines():
        if line.startswith(("--- ", "+++ ")):
            p = line[4:].split("\t", 1)[0].strip()
            if p == "/dev/null":
                continue
            if p.startswith(("a/", "b/")):
                p = p[2:]
            paths.add(p)
        elif line.startswith(("rename from ", "rename to ", "copy from ", "copy to ")):
            paths.add(line.split(" ", 2)[2].strip())
        elif line.startswith("GIT binary patch") or line.startswith("Binary files"):
            raise DiffRefused("binary patches are refused")
    return sorted(paths)


def check_diff(diff):
    if not diff or not diff.strip():
        return []
    paths = diff_paths(diff)
    if not paths:
        raise DiffRefused("no file headers in the diff")
    for p in paths:
        n = os.path.normpath(p)
        if os.path.isabs(p) or n.startswith("..") or "\\" in p:
            raise DiffRefused("path leaves the tree: %s" % p)
        for rx in FROZEN:
            if rx.search(n):
                raise DiffRefused("frozen path: %s" % p)
    return paths


def apply_diff(tree, diff):
    if not diff or not diff.strip():
        return
    with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False) as f:
        f.write(diff if diff.endswith("\n") else diff + "\n")
        dp = f.name
    try:
        for args in (["--check"], []):
            r = subprocess.run(["git", "apply", "--whitespace=nowarn", "--unsafe-paths"] + args + [dp], cwd=tree, capture_output=True, text=True,
                               env={"PATH": "/usr/bin:/bin", "GIT_CEILING_DIRECTORIES": os.path.dirname(os.path.abspath(tree)), "HOME": tree})
            if r.returncode != 0:
                raise DiffRefused("diff does not apply: " + (r.stderr or r.stdout)[-600:])
    finally:
        os.unlink(dp)


def goroot():
    p = CL.pins()
    cands = [os.environ.get("EVO_GOROOT"), os.path.expanduser("~/go/pkg/mod/golang.org/toolchain@v0.0.1-%s.linux-amd64" % p["go_version"])]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "bin", "go")):
            if sha_file(os.path.join(c, "bin", "go")) != p["go_binary_sha256"]:
                raise RuntimeError("Go at %s is not the pinned %s binary" % (c, p["go_version"]))
            return c
    raise RuntimeError("pinned %s not found; fetch it once (outside any build) with `GOTOOLCHAIN=%s go version`, or set EVO_GOROOT"
                       % (p["go_version"], p["go_version"]))


def _env(gr, cache):
    os.makedirs(os.path.join(cache, "gocache"), exist_ok=True)
    os.makedirs(os.path.join(cache, "home"), exist_ok=True)
    os.makedirs(os.path.join(cache, "tmp"), exist_ok=True)
    return {"PATH": os.path.join(gr, "bin") + ":/usr/bin:/bin", "GOROOT": gr, "GOTOOLCHAIN": "local", "GOPROXY": "off", "GOFLAGS": "-mod=vendor",
            "GONOSUMDB": "*", "GOSUMDB": "off", "CGO_ENABLED": "0", "GOCACHE": os.path.join(cache, "gocache"), "HOME": os.path.join(cache, "home"),
            "GOPATH": os.path.join(cache, "gopath"), "TMPDIR": os.path.join(cache, "tmp"), "LC_ALL": "C"}


VERIFIED_NETNS = "lo-only netns (verified)"
UNVERIFIED_NETNS = "unverified: caller must provide a network namespace"


def _netdev_names(path):
    with open(path, encoding="ascii", errors="replace") as f:
        return sorted(line.split(":", 1)[0].strip() for line in f.read().splitlines()[2:] if ":" in line)


def lo_only_netns(self_ns="/proc/self/ns/net", init_ns="/proc/1/ns/net", net_dev="/proc/self/net/dev"):
    """True only when this process's own network namespace has no interface but "lo" (read from /proc/self/net/dev, which is
    per namespace; /sys/class/net is not, it shows the namespace sysfs was mounted in) AND, when init's namespace link can be read,
    it differs from ours. Inside an unprivileged user namespace /proc/1/ns/net is not readable (EACCES); the interface check then
    decides on its own (init's namespace always has more than "lo" on these hosts). Any other read failure is False. Checked,
    not trusted from the environment."""
    try:
        mine = os.readlink(self_ns)
        try:
            if mine == os.readlink(init_ns):
                return False
        except PermissionError:
            pass
        return _netdev_names(net_dev) == ["lo"]
    except OSError:
        return False


def net_isolation(**paths):
    """How build and test commands are network-isolated. Default: "adapter-unshare" (this module makes its own empty namespace with
    loopback up), or "none (unshare not installed)". With EVO_NO_UNSHARE=1 the adapter does not unshare and instead VERIFIES that
    the caller put it in a loopback-only namespace (lo_only_netns): VERIFIED_NETNS when it did, UNVERIFIED_NETNS otherwise, in
    which case _jail refuses to run anything."""
    if os.environ.get("EVO_NO_UNSHARE") == "1":
        return VERIFIED_NETNS if lo_only_netns(**paths) else UNVERIFIED_NETNS
    return "adapter-unshare" if shutil.which("unshare") else "none (unshare not installed)"


class NetIsolationRefused(RuntimeError):
    pass


def _jail(argv):
    """An empty network namespace with loopback up (lo_up.py): no route out, 127.0.0.1 works for the detector's own server tests.
    Under EVO_NO_UNSHARE=1 the caller's namespace must verify as loopback-only, or nothing runs."""
    iso = net_isolation()
    if iso == UNVERIFIED_NETNS:
        raise NetIsolationRefused("EVO_NO_UNSHARE=1 but this process is not in a verified loopback-only network namespace")
    if iso == "adapter-unshare":
        return ["unshare", "-rn", sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lo_up.py")] + argv
    return argv


def content_source(tree):
    """The content pack the binary embeds (go/internal/content/pack.json, inside go/); migration/fixtures/content.json is the same file
    at the pinned bases and is only a fallback for trees without it."""
    for rel in (("go", "internal", "content", "pack.json"), ("migration", "fixtures", "content.json")):
        p = os.path.join(tree, *rel)
        if os.path.isfile(p):
            return p
    raise FileNotFoundError("no content pack in %s" % tree)


def compile_tree(tree, out, cache, timeout=900):
    """Build tree (already patched) into out/artifact + out/content.json. Returns the result dict."""
    p = CL.pins()
    t0 = time.time()
    gr = goroot()
    os.makedirs(out, exist_ok=True)
    art = os.path.join(out, "artifact")
    cmd = _jail(["go", "build", "-trimpath", "-buildvcs=false", "-o", art, p["package"]])
    try:
        r = subprocess.run(cmd, cwd=os.path.join(tree, p["module_dir"]), env=_env(gr, cache), capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "build timeout after %ds" % timeout, "seconds": round(time.time() - t0, 2)}
    if r.returncode != 0 or not os.path.isfile(art):
        return {"ok": False, "error": "build failed: " + (r.stderr or r.stdout)[-2000:], "seconds": round(time.time() - t0, 2)}
    shutil.copyfile(content_source(tree), os.path.join(out, "content.json"))
    return {"ok": True, "artifact": art, "artifact_sha256": sha_file(art), "seconds": round(time.time() - t0, 2),
            "build": {"go": p["go_version"], "flags": "-trimpath -buildvcs=false -mod=vendor CGO_ENABLED=0 GOPROXY=off GOTOOLCHAIN=local unshare -rn"}}


def build(tree, diff, out, cache, timeout=900):
    """Copy tree, apply diff, compile. {"ok": True, artifact, artifact_sha256, tree_sha256, ...} or {"ok": False, "error"}."""
    t0 = time.time()
    try:
        check_diff(diff)
    except DiffRefused as e:
        return {"ok": False, "error": "refused: %s" % e, "seconds": 0.0}
    scratch = tempfile.mkdtemp(prefix="evo_build_", dir=os.path.join(cache, "tmp") if os.path.isdir(os.path.join(cache, "tmp")) else None)
    try:
        work = os.path.join(scratch, "tree")
        shutil.copytree(tree, work, symlinks=True, ignore=shutil.ignore_patterns(".git", CL.ADMITTED))
        try:
            apply_diff(work, diff)
        except DiffRefused as e:
            return {"ok": False, "error": str(e), "seconds": round(time.time() - t0, 2)}
        res = compile_tree(work, out, cache, timeout)
        if res["ok"]:
            res["tree_sha256"] = CL.tree_id(work)
        res["seconds"] = round(time.time() - t0, 2)
        return res
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def test_events(stdout):
    """`go test -json` output -> {"<package> <TopLevelTest>": "pass"|"fail"|"skip"} (subtests are folded into their parent)."""
    out = {}
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        t, act = ev.get("Test"), ev.get("Action")
        if t and "/" not in t and act in ("pass", "fail", "skip"):
            out["%s %s" % (ev.get("Package"), t)] = act
    return out


def load_subset(path):
    """A go/-closed test subset file: {"tests": [...], "sha256": sha256 of the sorted, newline-joined test list, ...}; checked."""
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    tests = sorted(doc["tests"])
    if hashlib.sha256("\n".join(tests).encode()).hexdigest() != doc["sha256"]:
        raise ValueError("go test subset %s: hash does not match its list" % path)
    return doc


def go_test(tree, diff, cache, packages=("./internal/...",), timeout=1800, subset=None):
    """`go test -short` of the clone's packages with the diff applied (same hermetic environment). {"result": "pass"|"fail"|"error", ...}.

    subset (a load_subset document): the go/-closed mode. Only go/ is copied (the run cannot read migration/, RISKS.md or any other
    file outside go/), the packages run with -json, and the result is "pass" only when every listed test is present and passes;
    tests outside the list (those that need files outside go/) are not judged. A listed test that is skipped or missing fails."""
    p = CL.pins()
    t0 = time.time()
    try:
        check_diff(diff)
    except DiffRefused as e:
        return {"result": "error", "error": "refused: %s" % e, "packages": list(packages)}
    scratch = tempfile.mkdtemp(prefix="evo_test_")
    try:
        work = os.path.join(scratch, "tree")
        if subset is not None:
            os.makedirs(work)
            shutil.copytree(os.path.join(tree, p["module_dir"]), os.path.join(work, p["module_dir"]), symlinks=True)
            if diff.strip() and any(not f.startswith(p["module_dir"] + "/") for f in check_diff(diff)):
                return {"result": "error", "error": "go/-closed test run: the diff touches files outside go/", "packages": list(packages)}
        else:
            shutil.copytree(tree, work, symlinks=True, ignore=shutil.ignore_patterns(".git", CL.ADMITTED))
        try:
            apply_diff(work, diff)
        except DiffRefused as e:
            return {"result": "error", "error": str(e), "packages": list(packages)}
        if subset is not None:
            cmd = _jail(["go", "test", "-json", "-short", "-count=1"] + list(packages))
            try:
                r = subprocess.run(cmd, cwd=os.path.join(work, p["module_dir"]), env=_env(goroot(), cache), capture_output=True, text=True,
                                   timeout=timeout, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return {"result": "error", "error": "timeout", "packages": list(packages), "seconds": round(time.time() - t0, 2)}
            ev = test_events(r.stdout)
            bad = sorted(t for t in subset["tests"] if ev.get(t) != "pass")
            return {"result": "fail" if bad else "pass", "packages": list(packages), "mode": "go/-closed subset",
                    "subset_sha256": subset["sha256"], "subset_tests": len(subset["tests"]), "failed": bad[:50], "n_failed": len(bad),
                    "outside_subset_failed": sum(1 for t, a in ev.items() if a == "fail" and t not in set(subset["tests"])),
                    "tail": "" if not bad else (r.stderr or "")[-1500:], "seconds": round(time.time() - t0, 2)}
        cmd = _jail(["go", "test", "-short", "-count=1"] + list(packages))
        try:
            r = subprocess.run(cmd, cwd=os.path.join(work, p["module_dir"]), env=_env(goroot(), cache), capture_output=True, text=True,
                               timeout=timeout, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return {"result": "error", "error": "timeout", "packages": list(packages), "seconds": round(time.time() - t0, 2)}
        failed = sorted(set(re.findall(r"^(?:FAIL|---\s*FAIL:?)\s+(\S+)", r.stdout, re.M)))
        return {"result": "pass" if r.returncode == 0 else "fail", "packages": list(packages), "failed": failed,
                "tail": "" if r.returncode == 0 else (r.stdout + r.stderr)[-3000:], "seconds": round(time.time() - t0, 2)}
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Hermetic build of a detector tree (M2 rebuild entry).")
    ap.add_argument("--tree", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--diff", help="optional diff file applied to a copy first")
    ap.add_argument("--base", help="with --sub: --tree is only the subtree SUB of the full tree BASE (M2 edits go/internal only)")
    ap.add_argument("--sub")
    a = ap.parse_args(argv)
    os.makedirs(a.cache, exist_ok=True)
    if a.base:
        scratch = tempfile.mkdtemp(prefix="evo_overlay_")
        try:
            full = os.path.join(scratch, "tree")
            shutil.copytree(a.base, full, symlinks=True, ignore=shutil.ignore_patterns(".git", CL.ADMITTED))
            shutil.rmtree(os.path.join(full, a.sub))
            shutil.copytree(a.tree, os.path.join(full, a.sub), symlinks=True)
            res = compile_tree(full, a.out, a.cache)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    elif a.diff:
        with open(a.diff, encoding="utf-8") as f:
            res = build(a.tree, f.read(), a.out, a.cache)
    else:
        res = compile_tree(a.tree, a.out, a.cache)
    print(json.dumps({k: v for k, v in res.items() if k != "error"} if res["ok"] else res))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
