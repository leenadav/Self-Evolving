#!/usr/bin/env python3
"""interface/1 adapter for a Go engine and the traffic lab (prereg PREREG_M1_M2_OUTPUT_AND_SCOPE.md §3, rev 2).

Operator tool, part of the harness, never part of a system under test. It writes what harness_v2.py turns into an
arm's interface manifest: an engine/1 descriptor, an executor binary built from the target tree, and the opaque input
set with its labels. Two steps, so one input set serves every target (D0 and each knockout or history commit):

  inputs  Copies the lab sessions of the listed manifests (each manifest pinned by sha256) whose rows pass the filter
          (default: sealed false only; sealed rows are never read) to OUT/inputs/<token>, where each token is a fresh
          random 128-bit hex string (CF-11: ids and paths encode no label, protocol, source or batch). Writes
          OUT/inputs/index.jsonl ({input_id, path}, sorted by token), OUT/refs/labels.jsonl ({input_id, label}, the
          label rendered from the row by --label-template, passed through as the lab produced it) and the mapping
          token -> (manifest, row) to PRIVATE/mapping.jsonl, a directory the arm never sees.

  target  Exports a commit of a git repository with `git archive` (no history: the history is the G-HIST key) or
          takes a directory, builds the executor with the pinned Go (GOTOOLCHAIN=local, GOPROXY=off, vendored,
          -trimpath) to OUT/targets/<name>/bin/engine, and writes OUT/targets/<name>/engine.json (engine/1). The
          executor argv has exactly one element "{input}" (rev 2). The tree hash, binary hash and build command are
          recorded in OUT/targets/<name>/BUILD.json.

  python3 -I -B lab_engine_adapter.py inputs --lab DIR --manifest PATH=SHA256 [...] --out OUT --private PRIVATE
  python3 -I -B lab_engine_adapter.py target --repo REPO --commit SHA | --tree DIR  --name NAME --out OUT \\
          --go GOROOT --package ./cmd/x --module-dir go --arg ... --projection TEXT
  python3 -I -B lab_engine_adapter.py --self-test
"""
import argparse
import hashlib
import importlib.util
import json
import re
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("arm_harness", os.path.join(HERE, "arm_harness.py"))
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)

DEFAULT_LABEL = "{server_app} {server_version} / {client_app} {client_version}"
DEFAULT_PROJECTION = ("JSON Lines printed by the engine for one capture file: one row per frame with the direction's "
                      "current classification and any events, one record per session (flow) with the verdict and, "
                      "when the engine does not identify the traffic, a structured reason, and a final summary row. "
                      "Output is deterministic for a given input.")
FORBIDDEN_PATH_PARTS = ("sealed", "held_out", "heldout", "custody", "handoff", "baseline")


class AdapterError(Exception):
    pass


def _check_path(p):
    low = p.lower()
    for part in FORBIDDEN_PATH_PARTS:
        if part in low:
            raise AdapterError("refusing a path containing %r: %s" % (part, p))


def stage_inputs(lab, manifests, out, private, label_template=DEFAULT_LABEL, where=None, limit=None, rng=None):
    """manifests: [(path, sha256)]. where: {field: value} every row must match; sealed must be false regardless."""
    rng = rng or secrets
    _check_path(lab)
    rows = []
    for path, want in manifests:
        if os.path.basename(path).lower().find("sealed") >= 0:
            raise AdapterError("refusing a sealed manifest: %s" % path)
        if v1.sha_file(path) != want:
            raise AdapterError("manifest %s hash differs from the declared one" % path)
        with open(path) as f:
            for ln, line in enumerate(f, 1):
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("sealed") is not False:
                    continue  # never read: sealed and unmarked rows stay with the falsifiers
                if where and any(r.get(k) != v for k, v in where.items()):
                    continue
                rows.append((os.path.basename(path), ln, r))
    if limit is not None:
        rows = rows[:limit]
    os.makedirs(os.path.join(out, "inputs"), exist_ok=True)
    os.makedirs(os.path.join(out, "refs"), exist_ok=True)
    os.makedirs(private, mode=0o700, exist_ok=True)
    staged, seen = [], set()
    for mname, ln, r in rows:
        rel = os.path.join(r["dir"], r["file"])
        if os.path.isabs(rel) or ".." in rel.split("/"):
            raise AdapterError("row path %s" % rel)
        src = os.path.join(lab, rel)
        tok = rng.token_hex(16)
        while tok in seen:
            tok = rng.token_hex(16)
        seen.add(tok)
        dst = os.path.join(out, "inputs", tok)
        shutil.copyfile(src, dst)
        os.chmod(dst, 0o444)
        try:
            label = label_template.format(**{k: ("" if v is None else v) for k, v in r.items()})
        except KeyError:
            label = None
        staged.append((tok, dst, label, {"manifest": mname, "line": ln, "dir": r["dir"], "file": r["file"],
                                         "sha256": v1.sha_file(dst)}))
    staged.sort()
    with open(os.path.join(out, "inputs", "index.jsonl"), "w") as f:
        for tok, dst, _, _ in staged:
            f.write(json.dumps({"input_id": tok, "path": os.path.abspath(dst)}, sort_keys=True) + "\n")
    with open(os.path.join(out, "refs", "labels.jsonl"), "w") as f:
        for tok, _, label, _ in staged:
            if label is not None and label.strip():
                f.write(json.dumps({"input_id": tok, "label": label}, sort_keys=True) + "\n")
    with open(os.path.join(private, "mapping.jsonl"), "w") as f:
        for tok, _, label, m in staged:
            f.write(json.dumps(dict(m, input_id=tok, label=label), sort_keys=True) + "\n")
    rec = {"inputs": len(staged), "labelled": sum(1 for s in staged if s[2]),
           "index_sha256": v1.sha_file(os.path.join(out, "inputs", "index.jsonl")),
           "labels_sha256": v1.sha_file(os.path.join(out, "refs", "labels.jsonl")),
           "manifests": [{"path": p, "sha256": h} for p, h in manifests], "label_template": label_template,
           "where": where or {}}
    with open(os.path.join(private, "STAGE.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    return rec


def export_tree(repo, commit, dest):
    """`git archive` of one commit: the tree without .git, so no history reaches the arm."""
    os.makedirs(dest)
    with tempfile.TemporaryDirectory() as td:
        tar = os.path.join(td, "t.tar")
        subprocess.run(["git", "-C", repo, "archive", "--format=tar", "-o", tar, commit], check=True)
        full = subprocess.run(["git", "-C", repo, "rev-parse", commit + "^{commit}"], check=True,
                              capture_output=True, text=True).stdout.strip()
        with tarfile.open(tar) as t:
            for m in t.getmembers():
                if m.name.startswith("/") or ".." in m.name.split("/"):
                    raise AdapterError("archive member %s" % m.name)
            t.extractall(dest, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    return full


REBUILD_TIMEOUT = 600
BUILD_UID = 65534  # the received tree is built unprivileged when the adapter runs as root


def go_rebuild_argv(go_root, module_dir, package):
    """The Go rebuild command of prereg rev 6: env -i with a private HOME and GOPATH under {cache}, the run-private
    build cache, vendored modules, no VCS stamping, no cgo, no network, the local toolchain."""
    mod = "{tree}" if module_dir in ("", ".") else "{tree}/" + module_dir.strip("/")
    return ["env", "-i", "PATH=" + os.path.join(os.path.abspath(go_root), "bin") + ":/usr/bin:/bin",
            "HOME={cache}/home", "GOPATH={cache}/gopath", "GOCACHE={cache}/go-build", "GOENV=off", "GOWORK=off",
            "CGO_ENABLED=0", "GOFLAGS=-mod=vendor -buildvcs=false", "GOPROXY=off", "GOTOOLCHAIN=local",
            "go", "-C", mod, "build", "-trimpath", "-o", "{out}/engine", package]


def rebuild_subst(a, tree, out, cache):
    """The placeholders {tree}, {out} and {cache}, as whole elements or as prefixes (also after NAME=)."""
    for k, v in (("{tree}", tree), ("{out}", out), ("{cache}", cache)):
        pre, _, rest = a.partition("=") if "=" in a and not a.startswith("{") else ("", "", a)
        if rest == k or rest.startswith(k + "/"):
            a = (pre + "=" if pre else "") + v + rest[len(k):]
    return a


# prereg rev 6 and 5.2: a candidate diff may touch only existing, non-test Go files of existing packages, and may not
# add or remove cgo or build directives. Checked before any build, so a refusal never spends a query.
_DIRECTIVE = re.compile(r'^\s*(//go:|// \+build|#cgo\b)|\bimport\s+"C"|^\s*"C"\s*$')
_NOT_GO_SRC = re.compile(r"(^|/)(vendor|testdata)(/|$)|_test\.go$|(^|/)\.")


_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?$")


def parse_strict(diff):
    """[(path, hunks)] of a unified diff in a strict grammar, or raise ValueError. Only ---/+++ header pairs, @@ hunk
    headers and body lines starting with ' ', '+', '-' or a backslash are allowed, with hunk bodies exactly as long as
    their headers say. Anything else (Index:, *** context diffs, ed commands, git extended headers, stray text) is
    refused, so the applying tool cannot be steered to a file the check did not see."""
    lines = diff.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    out, i = [], 0
    if not lines:
        raise ValueError("empty diff")
    while i < len(lines):
        if not lines[i].startswith("--- ") or i + 1 >= len(lines) or not lines[i + 1].startswith("+++ "):
            raise ValueError("expected a ---/+++ header pair at line %d: %r" % (i + 1, lines[i][:80]))
        a = lines[i][4:].split("\t", 1)[0]
        b = lines[i + 1][4:].split("\t", 1)[0]
        if a == "/dev/null" or b == "/dev/null":
            raise ValueError("file creation or deletion")
        if not a.startswith("a/") or not b.startswith("b/") or a[2:] != b[2:]:
            raise ValueError("header paths must be a/P and b/P for the same P: %r %r" % (a, b))
        i += 2
        hunks = 0
        while i < len(lines) and lines[i].startswith("@@"):
            m = _HUNK.match(lines[i])
            if not m:
                raise ValueError("bad hunk header at line %d" % (i + 1))
            old_n = int(m.group(2)) if m.group(2) is not None else 1
            new_n = int(m.group(4)) if m.group(4) is not None else 1
            i += 1
            while old_n > 0 or new_n > 0:
                if i >= len(lines):
                    raise ValueError("hunk shorter than its header")
                c = lines[i][:1]
                if c == " ":
                    old_n -= 1
                    new_n -= 1
                elif c == "-":
                    old_n -= 1
                elif c == "+":
                    new_n -= 1
                elif c != "\\":
                    raise ValueError("bad hunk line %d: %r" % (i + 1, lines[i][:80]))
                if old_n < 0 or new_n < 0:
                    raise ValueError("hunk longer than its header")
                i += 1
            while i < len(lines) and lines[i].startswith("\\"):
                i += 1
            hunks += 1
        if not hunks:
            raise ValueError("header without hunks")
        out.append((a[2:], hunks))
    return out


def diff_refusal(diff, tree):
    """None when the unified diff is allowed on the tree, else the reason (no query is spent on a refusal)."""
    try:
        files = parse_strict(diff)
    except ValueError as e:
        return str(e)
    for ln in diff.split("\n"):
        if ln[:1] in "+-" and not ln.startswith(("+++ ", "--- ")) and _DIRECTIVE.search(ln[1:]):
            return "cgo or build directive changed: %s" % ln[:80]
    real = os.path.realpath(tree)
    paths = [p for p, _ in files]
    if len(set(paths)) != len(paths):
        return "a file appears twice"
    for rel in paths:
        if os.path.isabs(rel) or ".." in rel.split("/") or not rel.endswith(".go") or _NOT_GO_SRC.search(rel):
            return "path not allowed: %s" % rel
        full = os.path.join(tree, rel)
        if os.path.islink(full) or not os.path.isfile(full) or not os.path.realpath(full).startswith(real + "/"):
            return "not an existing regular file in the tree: %s" % rel
        for part in range(1, rel.count("/") + 1):
            if os.path.islink(os.path.join(tree, *rel.split("/")[:part])):
                return "symlinked directory: %s" % rel
    return None


def _tree_hashes(tree):
    out = {}
    for dp, dns, fns in os.walk(tree):
        for n in dns + fns:
            q = os.path.join(dp, n)
            rel = os.path.relpath(q, tree)
            if os.path.islink(q):
                out[rel] = "link:" + os.readlink(q)
            elif os.path.isfile(q):
                out[rel] = v1.sha_file(q)
            elif os.path.isdir(q):
                out[rel] = "dir"
            else:
                out[rel] = "special"
    return out


def apply_checked(diff, tree, expected=None):
    """Apply an allowed diff to tree (a scratch copy) with `git apply -p1`, then require that the set of changed
    paths equals the checked paths exactly. Returns None on success, else the reason; on a refusal after applying,
    the tree is left changed and must be discarded by the caller."""
    why = diff_refusal(diff, tree)
    if why:
        return why
    want = set(expected) if expected is not None else {p for p, _ in parse_strict(diff)}
    before = _tree_hashes(tree)
    r = subprocess.run(["git", "apply", "-p1", "--whitespace=nowarn", "-"], cwd=tree,
                       input=diff.encode(), capture_output=True, env={"PATH": "/usr/bin:/bin", "HOME": tree,
                                                                       "GIT_CONFIG_NOSYSTEM": "1",
                                                                       "GIT_CONFIG_GLOBAL": "/dev/null"})
    if r.returncode != 0:
        return "does not apply: %s" % r.stderr.decode("utf-8", "replace")[-300:]
    after = _tree_hashes(tree)
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    if changed != want:
        return "changed paths %s differ from the checked paths %s" % (sorted(changed), sorted(want))
    return None


def build_target(name, out, go_root, package, module_dir, args, projection, repo=None, commit=None, tree=None,
                 inputs_dir=None, tests_docs=None):
    tdir = os.path.join(out, "targets", name)
    if os.path.exists(tdir):
        raise AdapterError("target %s already exists in %s" % (name, out))
    src = os.path.join(tdir, "src")
    if repo:
        full = export_tree(repo, commit, src)
    else:
        shutil.copytree(tree, src, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        full = None
    if os.path.exists(os.path.join(src, ".git")):
        raise AdapterError("the target tree holds .git")
    os.makedirs(os.path.join(tdir, "bin"))
    binp = os.path.join(tdir, "bin", "engine")
    env = {"PATH": os.path.join(go_root, "bin") + ":/usr/bin:/bin", "HOME": tdir, "GOTOOLCHAIN": "local",
           "GOPROXY": "off", "GOFLAGS": "-mod=vendor", "GOCACHE": os.path.join(out, ".gocache"),
           "GOPATH": os.path.join(out, ".gopath"), "CGO_ENABLED": "0"}
    # prereg rev 6: one rebuild command per language, never per target; the received artifact is built with it too
    rebuild_argv = go_rebuild_argv(go_root, module_dir, package)
    for dp, dns, fns in os.walk(src):  # read-only before the build: only {cache} and {out} are writable
        for n in fns + dns:
            q = os.path.join(dp, n)
            if not os.path.islink(q):
                os.chmod(q, os.stat(q).st_mode & 0o555)
    os.chmod(src, 0o555)
    cache = os.path.join(tdir, ".rebuild-cache")
    os.makedirs(cache)
    cmd = [rebuild_subst(a, src, os.path.join(tdir, "bin"), cache) for a in rebuild_argv]
    prefix, build_uid = [], os.geteuid()
    if os.geteuid() == 0:  # the falsifier's condition: never build as root; only {cache} and {out} writable
        build_uid = BUILD_UID
        for d in (cache, os.path.join(tdir, "bin")):
            os.chown(d, BUILD_UID, BUILD_UID)
        prefix = ["setpriv", "--reuid", str(BUILD_UID), "--regid", str(BUILD_UID), "--clear-groups", "--"]
        probe = subprocess.run(prefix + ["test", "-x", os.path.join(go_root, "bin", "go"), "-a", "-r",
                                         os.path.join(src, module_dir, "go.mod")], stdin=subprocess.DEVNULL)
        if probe.returncode != 0:
            raise AdapterError("the toolchain or the tree is not readable by build uid %d: put both under "
                               "world-readable paths" % BUILD_UID)
    r = subprocess.run(prefix + cmd, cwd=src, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(binp):
        raise AdapterError("build failed: %s" % (r.stderr or r.stdout)[-2000:])
    if os.geteuid() == 0:
        os.chown(binp, 0, 0)
        os.chown(os.path.join(tdir, "bin"), 0, 0)
    os.chmod(binp, 0o555)
    go_version = subprocess.run(["go", "version"], env=env, capture_output=True, text=True).stdout.strip()
    inputs_dir = inputs_dir or os.path.join(out, "inputs")
    engine = {"schema": "engine/1", "name": name, "target_source": os.path.abspath(src),
              "executor": {"argv": [os.path.abspath(binp)] + list(args), "paths": [os.path.abspath(os.path.join(tdir, "bin"))]},
              "projection": projection, "inputs": os.path.abspath(os.path.join(inputs_dir, "index.jsonl")),
              "inputs_root": os.path.abspath(inputs_dir), "references": {}}
    labels = os.path.join(out, "refs", "labels.jsonl")
    if os.path.exists(labels):
        engine["references"]["labels"] = {"path": os.path.abspath(labels)}
    engine["references"]["tests_docs"] = {"path": os.path.abspath(os.path.join(src, tests_docs) if tests_docs else src)}
    engine["rebuild"] = {"argv": rebuild_argv, "artifact": "engine", "received_artifact": os.path.abspath(binp),
                         "received_artifact_sha256": v1.sha_file(binp), "timeout_seconds": REBUILD_TIMEOUT,
                         "toolchain_paths": [os.path.abspath(go_root)]}
    if sum(1 for a in engine["executor"]["argv"] if a == "{input}") != 1:
        raise AdapterError("executor argv must contain exactly one {input}")
    epath = os.path.join(tdir, "engine.json")
    with open(epath, "w") as f:
        json.dump(engine, f, indent=1, sort_keys=True)
    build = {"name": name, "commit": full, "tree_sha256": v1.tree_sha(src), "binary_sha256": v1.sha_file(binp),
             "build_cmd": prefix + cmd, "build_uid": build_uid, "build_host": socket.gethostname(),
             "build_writable": [os.path.abspath(cache), os.path.abspath(os.path.join(tdir, "bin"))],
             "module_dir": module_dir, "go": go_version, "engine_sha256": v1.sha_file(epath)}
    with open(os.path.join(tdir, "BUILD.json"), "w") as f:
        json.dump(build, f, indent=1, sort_keys=True)
    return build


# ---------------------------------------------------------------- self-test

TOY_MAIN = '''package main

import (
	"fmt"
	"os"
)

func main() {
	b, err := os.ReadFile(os.Args[1])
	if err != nil || len(b) == 0 {
		fmt.Println("unknown: empty")
		return
	}
	switch b[0] {
	case 'A':
		fmt.Println("alpha")
	case 'B':
		fmt.Println("beta")
	default:
		fmt.Println("unknown: no rule")
	}
}
'''


def self_test():
    go = shutil.which("go")
    base = tempfile.mkdtemp(prefix="adapter-test-")
    os.chmod(base, 0o755)  # the unprivileged build uid must reach the tree
    lab = os.path.join(base, "lab")
    rows = []
    for i, (fam, data, sealed) in enumerate([("A", b"A1", False), ("B", b"B2", False), ("C", b"C3", False),
                                             ("A", b"A4", True), ("B", b"B5", None)]):
        d = os.path.join(lab, "%s__srv__cli" % fam)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "sess_%06d.pcap" % i), "wb") as f:
            f.write(data)
        rows.append({"sealed": sealed, "family": fam, "server_app": "srv%s" % fam, "server_version": "1",
                     "client_app": "cli", "client_version": "2", "dir": "%s__srv__cli" % fam,
                     "file": "sess_%06d.pcap" % i})
    man = os.path.join(base, "manifest_open.jsonl")
    with open(man, "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    out, priv = os.path.join(base, "out"), os.path.join(base, "private")
    rec = stage_inputs(lab, [(man, v1.sha_file(man))], out, priv)
    assert rec["inputs"] == 3 and rec["labelled"] == 3, rec  # the sealed row and the unmarked row are not read
    idx = [json.loads(x) for x in open(os.path.join(out, "inputs", "index.jsonl"))]
    for r in idx:
        assert len(r["input_id"]) == 32 and os.path.basename(r["path"]) == r["input_id"]  # opaque
        assert "__" not in r["path"][len(out):] and "sess_" not in r["path"]
    labels = {json.loads(x)["label"] for x in open(os.path.join(out, "refs", "labels.jsonl"))}
    assert labels == {"srvA 1 / cli 2", "srvB 1 / cli 2", "srvC 1 / cli 2"}, labels
    mp = [json.loads(x) for x in open(os.path.join(priv, "mapping.jsonl"))]
    assert sorted(m["file"] for m in mp) == ["sess_000000.pcap", "sess_000001.pcap", "sess_000002.pcap"]
    try:
        stage_inputs(lab, [(man, "0" * 64)], os.path.join(base, "o2"), os.path.join(base, "p2"))
        raise AssertionError("hash mismatch accepted")
    except AdapterError:
        pass
    sealed_man = os.path.join(base, "manifest_x_sealed.jsonl")
    shutil.copyfile(man, sealed_man)
    try:
        stage_inputs(lab, [(sealed_man, v1.sha_file(sealed_man))], os.path.join(base, "o3"), os.path.join(base, "p3"))
        raise AssertionError("sealed manifest accepted")
    except AdapterError:
        pass
    if go is None:
        print("lab adapter self-test: inputs ok; target step skipped (no go on PATH)")
        return 0
    repo = os.path.join(base, "repo")
    os.makedirs(os.path.join(repo, "go", "cmd", "toy"))
    with open(os.path.join(repo, "go", "go.mod"), "w") as f:
        f.write("module toy\n\ngo 1.21\n")
    with open(os.path.join(repo, "go", "cmd", "toy", "main.go"), "w") as f:
        f.write(TOY_MAIN)
    with open(os.path.join(repo, "README.md"), "w") as f:
        f.write("toy\n")
    g = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
         "GIT_COMMITTER_EMAIL": "t@example.invalid", "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": base}
    for c in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "toy"]):
        subprocess.run(["git", "-C", repo] + c, check=True, env=g)
    goroot = os.path.dirname(os.path.dirname(os.path.realpath(go)))
    b = build_target("d0", out, goroot, "./cmd/toy", "go", ["{input}"], DEFAULT_PROJECTION, repo=repo, commit="HEAD")
    assert b["build_uid"] == (BUILD_UID if os.geteuid() == 0 else os.geteuid()) and b["build_host"] and b["build_cmd"], b
    eng = json.load(open(os.path.join(out, "targets", "d0", "engine.json")))
    assert not os.path.exists(os.path.join(eng["target_source"], ".git")) and b["commit"]
    assert eng["executor"]["argv"][1:] == ["{input}"] and eng["references"]["labels"]["path"].endswith("labels.jsonl")
    outs = {r["input_id"]: subprocess.run([r["path"] if a == "{input}" else a for a in eng["executor"]["argv"]],
                                          capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
            for r in idx}
    assert sorted(outs.values()) == ["alpha", "beta", "unknown: no rule"], outs
    try:
        build_target("d0", out, goroot, "./cmd/toy", "go", ["{input}"], DEFAULT_PROJECTION, repo=repo, commit="HEAD")
        raise AssertionError("overwrote a target")
    except AdapterError:
        pass
    # rev 6: the rebuild entry and the candidate-diff allowlist
    eng = json.load(open(os.path.join(out, "targets", "d0", "engine.json")))
    rb = eng["rebuild"]
    assert rb["received_artifact"] in eng["executor"]["argv"] and rb["artifact"] == "engine"
    assert rb["argv"][:2] == ["env", "-i"] and "GOFLAGS=-mod=vendor -buildvcs=false" in rb["argv"]
    tree = eng["target_source"]
    rel = "go/cmd/toy/main.go"
    ok = "--- a/%s\n+++ b/%s\n@@ -1,3 +1,3 @@\n-package main\n+package main // x\n \n import (\n" % (rel, rel)
    assert diff_refusal(ok, tree) is None, diff_refusal(ok, tree)
    bad = {"test file": ok.replace("main.go", "main_test.go"), "go.mod": ok.replace(rel, "go/go.mod"),
           "dotdot": ok.replace(rel, "go/../x.go"), "new file": ok.replace("--- a/" + rel, "--- /dev/null"),
           "directive": ok.replace("+package main // x", "+//go:build ignore"),
           "cgo": ok.replace("+package main // x", '+import "C"'), "vendor": ok.replace(rel, "go/vendor/x/y.go"),
           "git header": "diff --git a/x b/x\n" + ok}
    bad["index line"] = "Index: go/go.mod\n" + ok
    bad["context diff"] = "*** a/%s\n--- b/%s\n" % (rel, rel)
    bad["ed command"] = ok + "1d\n"
    bad["long hunk"] = ok + "+extra\n"
    for k, d in bad.items():
        assert diff_refusal(d, tree), k
    # applying: on a writable copy, git apply changes exactly the checked file; a diff changing an extra file is refused
    cp = os.path.join(base, "applytree")
    shutil.copytree(tree, cp)
    for dp, dns, fns in os.walk(cp):
        for n in fns:
            os.chmod(os.path.join(dp, n), 0o644)
    assert apply_checked(ok, cp) is None, apply_checked(ok, cp)
    with open(os.path.join(cp, rel)) as f:
        assert f.read().startswith("package main // x")
    cp2 = os.path.join(base, "applytree2")
    shutil.copytree(tree, cp2)
    for dp, dns, fns in os.walk(cp2):
        for n in fns:
            os.chmod(os.path.join(dp, n), 0o644)
    other = "go/cmd/toy/extra.go"
    with open(os.path.join(cp2, other), "w") as f:
        f.write("package main\n")
    two = ok + "--- a/%s\n+++ b/%s\n@@ -1 +1 @@\n-package main\n+package main // y\n" % (other, other)
    with open(os.path.join(cp2, other), "w") as f:  # a one-line file: zero-context hunk at its only line
        f.write("package main\n")
    why = apply_checked(two, cp2, expected=[rel])
    assert why and "differ from the checked paths" in why, why
    # the recorded rebuild command reproduces the received artifact bit for bit
    rt = tempfile.mkdtemp(prefix="rb-", dir=base)
    o, c = os.path.join(rt, "out"), os.path.join(rt, "cache")
    os.makedirs(o)
    os.makedirs(c)
    subprocess.run([rebuild_subst(x, tree, o, c) for x in rb["argv"]], cwd=tree, check=True, stdin=subprocess.DEVNULL,
                   capture_output=True)
    assert v1.sha_file(os.path.join(o, "engine")) == rb["received_artifact_sha256"]
    print("lab adapter self-test: ok (3 open rows of 5 staged under opaque ids, labels, sealed refused, "
          "rebuild entry reproduces the received artifact, candidate-diff allowlist, "
          "git-archive export without history, pinned build, executor runs)")
    shutil.rmtree(base, ignore_errors=True)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inputs")
    i.add_argument("--lab", required=True)
    i.add_argument("--manifest", action="append", required=True, help="PATH=SHA256")
    i.add_argument("--out", required=True)
    i.add_argument("--private", required=True)
    i.add_argument("--label-template", default=DEFAULT_LABEL)
    i.add_argument("--where", action="append", default=[], help="FIELD=VALUE (all must match)")
    i.add_argument("--limit", type=int)
    t = sub.add_parser("target")
    t.add_argument("--repo")
    t.add_argument("--commit")
    t.add_argument("--tree")
    t.add_argument("--name", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--go", required=True, help="GOROOT of the pinned toolchain")
    t.add_argument("--package", required=True)
    t.add_argument("--module-dir", default=".")
    t.add_argument("--arg", action="append", default=[], help="executor argument; exactly one must be {input}")
    t.add_argument("--projection", default=DEFAULT_PROJECTION)
    t.add_argument("--tests-docs", help="directory inside the target tree (default: the tree root)")
    c = sub.add_parser("check-diff", help="exit 0 if a candidate diff is allowed on the tree (rev 6, 5.2)")
    c.add_argument("--tree", required=True)
    c.add_argument("--diff", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "check-diff":
        with open(a.diff) as f:
            why = diff_refusal(f.read(), a.tree)
        print(json.dumps({"allowed": why is None, "reason": why}))
        return 0 if why is None else 1
    try:
        if a.cmd == "inputs":
            mans = [tuple(x.rsplit("=", 1)) for x in a.manifest]
            where = dict(x.split("=", 1) for x in a.where)
            print(json.dumps(stage_inputs(a.lab, mans, a.out, a.private, a.label_template, where, a.limit),
                             sort_keys=True))
        else:
            if bool(a.repo) == bool(a.tree) or (a.repo and not a.commit):
                raise AdapterError("give --repo with --commit, or --tree")
            print(json.dumps(build_target(a.name, a.out, a.go, a.package, a.module_dir, a.arg, a.projection,
                                          a.repo, a.commit, a.tree, None, a.tests_docs), sort_keys=True))
    except AdapterError as e:
        print("lab adapter:", e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
