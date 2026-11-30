#!/usr/bin/env python3
"""Per-tree jail driver for the E1 arm runs on the 12 received G-KO v3 trees (non-decisive, M1 only). Operator tool: it prepares and launches; it never reads, diffs or scores a tree.

Isolation rules (contract falsifier, relayed by the PI):
  1. each run sees exactly ONE tree, read-only, in the harness jail: one work dir, one engine.json, one harness root per tree; the other 11 trees, the base and the release folder are never
     mounted (the engine descriptor names only that tree's own paths);
  2. the arms get no base source and no tree knowledge: the A2 host-conventions text is whatever the frozen A2 tree already contains;
  3. no tool here diffs two trees or a tree against the base; a tree is only extracted (safely), hashed as an archive, and copied by the adapter into one jail;
  4. arm reports and logs are copied to one out dir with a sha256 manifest, for the falsifier to scan for foreign paths.

  python3 e1_runner.py prepare --archive tree_07.tar.gz --expect-sha256 H --work W --inputs DIR [--labels F --spec DIR --second-impl DIR] --go GOROOT --package ./cmd/protodetect
  python3 e1_runner.py config  --work W --system A0|A2 --reference-arm R-none|R-all --program-dir research/engineering --program-sha256 H --seed 0 > run.json
  python3 e1_runner.py check-isolation --work W [--others DIR ...]
  python3 e1_runner.py manifest --out DIR"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADAPTER_DIR = os.path.join(os.path.dirname(HERE), "arm_harness")
sys.path.insert(0, ADAPTER_DIR)

ALL_TREES = ["tree_%02d" % i for i in range(1, 13)]  # forbidden by name in each run except the run's own tree (the full names, never the generic prefix, which matches Go source files)
RELEASE_UNREADABLE = ["/mnt/project-files", "/mnt/project-files/gko_v3_release_e1"]  # the harness proves the arm cannot read these (plus the other trees' work dirs, --other-work)
M1 = {"A0": ("m1_pipeline/m1.py", []), "A2": ("a2_m1/a2.py", [])}
REFS = {"R-none": ("tests_docs",), "R-label": ("labels", "tests_docs"), "R-spec": ("spec", "tests_docs"), "R-2nd": ("second_implementation", "tests_docs"), "R-all": ("labels", "spec", "second_implementation", "tests_docs")}


class Refuse(Exception):
    pass


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def safe_extract(archive, dest):
    """Extract one tree archive: only regular files, directories and symlinks that stay inside; no absolute or parent paths, no devices, no .git."""
    os.makedirs(dest)
    root = os.path.realpath(dest)
    with tarfile.open(archive) as tf:
        members = tf.getmembers()
        for m in members:
            name = os.path.normpath(m.name)
            if os.path.isabs(name) or name.startswith("..") or ".git" in name.split(os.sep):
                raise Refuse("unsafe member %r" % m.name)
            if not (m.isreg() or m.isdir() or m.issym()):
                raise Refuse("member %r is not a file, directory or symlink" % m.name)
            if m.issym():
                tgt = os.path.realpath(os.path.join(root, os.path.dirname(name), m.linkname))
                if not (tgt == root or tgt.startswith(root + os.sep)):
                    raise Refuse("symlink %r leaves the tree" % m.name)
        for m in members:
            m.mode &= 0o755
            tf.extract(m, dest, set_attrs=False)
    for dp, dns, fns in os.walk(dest):  # tarfile makes directories 0700 without attributes: the build uid must read the tree
        for n in dns:
            os.chmod(os.path.join(dp, n), 0o755)
        for n in fns:
            q = os.path.join(dp, n)
            if not os.path.islink(q):
                os.chmod(q, 0o755 if os.stat(q).st_mode & 0o100 else 0o644)
    os.chmod(dest, 0o755)
    entries = os.listdir(dest)
    if len(entries) == 1 and os.path.isdir(os.path.join(dest, entries[0])) and not os.path.exists(os.path.join(dest, "go")) and not os.path.exists(os.path.join(dest, "go.mod")):
        return os.path.join(dest, entries[0])  # one top-level directory wraps the tree
    return dest


def prepare(a):
    work = os.path.abspath(a.work)
    if os.path.exists(work):
        raise Refuse("work dir exists: one fresh dir per tree")
    try:
        return _prepare(a)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)  # a failed prepare leaves nothing behind
        raise


def _prepare(a):
    import lab_engine_adapter as L
    if a.expect_sha256 and sha_file(a.archive) != a.expect_sha256:
        raise Refuse("archive sha256 differs from the manifest")
    work = os.path.abspath(a.work)
    if os.path.exists(work):
        raise Refuse("work dir exists: one fresh dir per tree")
    os.makedirs(work)
    tree = safe_extract(a.archive, os.path.join(work, "received"))
    inputs = os.path.join(work, "inputs")
    shutil.copytree(a.inputs, inputs)  # a private copy per tree, so every jail lists only its own paths
    src_root = os.path.abspath(a.inputs)
    rows = [json.loads(x) for x in open(os.path.join(inputs, "index.jsonl")) if x.strip()]
    with open(os.path.join(inputs, "index.jsonl"), "w") as f:  # the index paths must point into THIS tree's private copy, never into the shared source dir
        for r in rows:
            if not os.path.abspath(r["path"]).startswith(src_root + os.sep):
                raise Refuse("index path %s is outside the source inputs dir" % r["path"])
            r["path"] = os.path.join(inputs, os.path.relpath(r["path"], src_root))
            f.write(json.dumps(r, sort_keys=True) + "\n")
    if a.labels:
        os.makedirs(os.path.join(work, "refs"))
        shutil.copy(a.labels, os.path.join(work, "refs", "labels.jsonl"))
    b = L.build_target("tree", work, a.go, a.package, a.module_dir, a.arg or ["{input}"], a.projection or L.DEFAULT_PROJECTION, tree=tree, inputs_dir=inputs)
    epath = os.path.join(work, "targets", "tree", "engine.json")
    eng = json.load(open(epath))
    if a.spec:
        eng["references"]["spec"] = {"path": os.path.abspath(a.spec)}
    if a.second_impl:
        eng["references"]["second_implementation"] = {"path": os.path.abspath(a.second_impl)}
    with open(epath, "w") as f:
        json.dump(eng, f, indent=1, sort_keys=True)
    out = {"archive": os.path.basename(a.archive), "archive_sha256": sha_file(a.archive), "engine_json": epath, "engine_sha256": sha_file(epath), "build": b}
    os.chmod(work, 0o700)  # an arm uid outside the jail cannot even enter the work dir; the harness (root) mounts only what the engine descriptor names
    print(json.dumps(out, sort_keys=True))
    return out


def _pin_key(ref, k):
    return k if k.startswith(ref + "/") else ref + "/" + k


def pins_for(cfg, arm):
    """The pinned reference files for an arm, as {ref/relpath: sha256}, from the config's reference_arms (R-all is the union of the single-reference arms)."""
    out = {}
    for ref, single in (("labels", "R-label"), ("spec", "R-spec"), ("second_implementation", "R-2nd")):
        if ref in REFS[arm]:
            files = cfg["reference_arms"][single].get("files")
            if not files:
                raise Refuse("reference %s of arm %s has no pinned files in the config" % (ref, arm))
            for k, v in files.items():
                out[_pin_key(ref, k)] = v
    return out


def reference_file_shas(eng, arm):
    """The sha256 of every file the arm's non-tests_docs references name in the engine descriptor, keyed ref/relpath."""
    out = {}
    for ref in REFS[arm]:
        if ref == "tests_docs":
            continue
        if ref not in eng.get("references", {}):
            raise Refuse("engine descriptor has no reference %s for arm %s" % (ref, arm))
        p = eng["references"][ref]["path"]
        if os.path.isdir(p):
            for dp, _, fs in os.walk(p):
                for f in sorted(fs):
                    fp = os.path.join(dp, f)
                    out[ref + "/" + os.path.relpath(fp, p)] = sha_file(fp)
        else:
            out[ref + "/" + os.path.basename(p)] = sha_file(p)
    return out


def check_reference_pins(eng, arm, pins):
    """(ok, got, problems): every file the arm receives must equal its pin, with no pinned file missing and no unpinned file present. R-none has none."""
    got = reference_file_shas(eng, arm)
    problems = ["%s: got %s, pinned %s" % (k, got.get(k), v) for k, v in sorted(pins.items()) if got.get(k) != v]
    problems += ["%s: file received but not pinned" % k for k in sorted(got) if k not in pins]
    return not problems, got, problems


def run_config(a):
    work = os.path.abspath(a.work)
    epath = os.path.join(work, "targets", "tree", "engine.json")
    eng = json.load(open(epath))
    need = REFS[a.reference_arm]
    missing = [r for r in need if r not in eng.get("references", {})]
    if missing:
        raise Refuse("reference arm %s needs %s, which this tree's engine descriptor does not have" % (a.reference_arm, missing))
    m1, extra = M1[a.system]
    inc = ["m1_pipeline/*.py", "m1_pipeline/LOCK.txt"] + (["a2_m1/*.py", "a2_m1/LOCK.txt"] if a.system == "A2" else [])
    script = "{program}/" + m1
    common = ["--interface", "{interface}", "--run-id", "e1-%s-%s" % (a.system, a.reference_arm), "--arm", a.reference_arm, "--seed", str(a.seed), "--out", "{out}/m1", "--system-id", a.system]
    if a.system == "A2":  # a2.py cannot start under -I (it does not add its own directory to sys.path): same runpy shim as decisive_template/run_arm.py
        shim = "import runpy, sys; d = %r; sys.path.insert(0, d); sys.argv = [%r] + sys.argv[1:]; runpy.run_path(%r, run_name='__main__')" % ("{program}/a2_m1", script, script)
        argv = ["/usr/local/bin/python3", "-I", "-B", "-c", shim] + common
    else:
        argv = ["/usr/local/bin/python3", "-I", "-B", script] + common
    cfg = {"schema": "arm-run/2", "run_id": "e1-%s-%s-%s" % (os.path.basename(work), a.system, a.reference_arm), "decisive": False, "engine": epath, "engine_sha256": sha_file(epath),
           "reference_arm": a.reference_arm, "seeds": [a.seed],
           "arms": [{"name": a.system, "system_id": a.system, "program_dir": a.program_dir, "program_include": inc, "program_sha256": a.program_sha256, "argv": argv}],
           "budget": json.loads(a.budget), "tools": ["python3"], "system_ro": ["/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc/ld.so.cache", "/usr/local"],
           "arm_path": "/usr/local/bin:/usr/bin:/bin", "arm_uid": 65534, "arm_gid": 65534,
           "forbid": {"names": ["baseline_prompts", "k1_posthoc", "held_out", "sealed", "companion", "gko_v3_release", "release_e1"] + [t for t in ALL_TREES if t != os.path.basename(work)], "sha256": [], "markers": []},
           "name_skip": ["/usr/share/libwacom"], "must_be_unreadable": RELEASE_UNREADABLE + [os.path.abspath(o) for o in (a.other_work or [])], "provenance": True}
    print(json.dumps(cfg, indent=1, sort_keys=True))


def check_isolation(a):
    """The config and engine of one tree name only that tree's work dir; nothing of another tree, the release folder or the base appears in them."""
    work = os.path.realpath(a.work)
    eng = json.load(open(os.path.join(work, "targets", "tree", "engine.json")))
    paths = []

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and o.startswith("/"):
            paths.append(o)
    walk(eng)
    bad = [p for p in paths if not os.path.realpath(p).startswith(work + os.sep) and not os.path.realpath(p).startswith(os.path.realpath(a.go or "/nonexistent"))]
    foreign = [p for p in paths if any(o and os.path.realpath(o) in os.path.realpath(p) for o in (a.others or []))] + [p for p in paths if "gko_v3_release" in p]
    res = {"engine_paths": len(paths), "outside_work_dir": bad, "foreign": foreign, "ok": not bad and not foreign}
    print(json.dumps(res, sort_keys=True))
    return 0 if res["ok"] else 1


PROBE = ("import os, sys, errno\n"
         "p = sys.argv[1]\n"
         "try:\n"
         "    if os.path.isdir(p) and not os.path.islink(p): os.listdir(p)\n"
         "    else: open(p, 'rb').read(1)\n"
         "    print('OPENED')\n"
         "except OSError as e:\n"
         "    print(errno.errorcode.get(e.errno, e.errno))\n")


def check_eacces(a):
    """As a distinct high uid (setpriv, no groups), open() every named path (file: read one byte; directory: list it). Each must fail with EACCES; ENOENT or OPENED is a failure of the check."""
    res = {}
    for p in list(a.path) + list(a.gone):
        r = subprocess.run(["setpriv", "--reuid", str(a.uid), "--regid", str(a.uid), "--clear-groups", "--", sys.executable, "-I", "-B", "-c", PROBE, p], capture_output=True, text=True)
        res[p] = (r.stdout.strip() or r.stderr.strip()[-200:])
    want = dict([(p, "EACCES") for p in a.path] + [(p, "ENOENT") for p in a.gone])
    out = {"uid": a.uid, "results": res, "expected": want, "all_eacces": all(res[p] == want[p] for p in want), "mount_ns_hides_mnt": not os.path.exists("/mnt/project-files")}
    print(json.dumps(out, sort_keys=True, indent=1))
    return 0 if out["all_eacces"] else 1


def probe_jail(a):
    """The exact launch configuration (unshare -m with tmpfs over /mnt, then harness_v2 run) with the probe as the arm: ENOENT for the /mnt paths, the other work dirs' visibility, and whether the harness pid is visible in the arm's /proc."""
    import tempfile
    sys.path.insert(0, ADAPTER_DIR)
    import arm_harness as v1
    prog = tempfile.mkdtemp()
    shutil.copy(os.path.join(HERE, "jail_probe.py"), prog)
    os.chmod(prog, 0o755)
    work = os.path.abspath(a.work)
    epath = os.path.join(work, "targets", "tree", "engine.json")
    paths = ["/mnt/project-files", "/mnt/attach", "/mnt/project-files/gko_v3_release_e1"] + [os.path.abspath(o) for o in (a.other_work or [])]
    cfg = {"schema": "arm-run/2", "run_id": "probe-" + os.path.basename(work), "decisive": False, "engine": epath, "engine_sha256": sha_file(epath), "reference_arm": "R-none", "seeds": [0],
           "arms": [{"name": "probe", "system_id": "probe", "program_dir": prog, "program_include": ["*.py"], "program_sha256": v1.tree_sha(prog), "argv": ["/usr/local/bin/python3", "-I", "-B", "{program}/jail_probe.py", "{out}", "HOSTPID"] + paths}],
           "budget": json.loads(a.budget), "tools": ["python3"], "system_ro": ["/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc/ld.so.cache", "/usr/local"], "arm_path": "/usr/local/bin:/usr/bin:/bin",
           "arm_uid": 65534, "arm_gid": 65534, "forbid": {"names": [], "sha256": [], "markers": []}, "name_skip": ["/usr/share/libwacom"], "must_be_unreadable": RELEASE_UNREADABLE + [os.path.abspath(o) for o in (a.other_work or [])], "provenance": True}
    hroot = tempfile.mkdtemp()
    wrapper = "mount -t tmpfs tmpfs /mnt && sed \"s/HOSTPID/$HOSTPID/\" %s > %s && exec python3 -I -B %s run --config %s --arm probe --harness-root %s" % (
        os.path.join(prog, "cfg.tmpl"), os.path.join(prog, "cfg.json"), os.path.join(ADAPTER_DIR, "harness_v2.py"), os.path.join(prog, "cfg.json"), hroot)
    json.dump(cfg, open(os.path.join(prog, "cfg.tmpl"), "w"))
    # own mount and pid namespaces: /proc shows only this namespace; HOSTPID is this runner's pid, an ancestor outside it
    r = subprocess.run(["unshare", "-m", "-p", "-f", "--mount-proc", "sh", "-c", wrapper], capture_output=True, text=True, env=dict(os.environ, HOSTPID=str(os.getpid())))
    outs = [os.path.join(dp, "probe.json") for dp, _, fns in os.walk(hroot) if "probe.json" in fns]
    probe = json.load(open(outs[0])) if outs else None
    host = subprocess.run([sys.executable, os.path.abspath(__file__), "check-eacces", "--uid", str(a.uid)] + sum([["--path", o] for o in (a.other_work or [])], []) + ["--path", os.path.join(hroot, "ledger.jsonl")], capture_output=True, text=True)
    rep = {"harness_exit": r.returncode, "harness_stdout_tail": r.stdout[-300:], "harness_stderr_tail": r.stderr[-300:], "in_jail_probe": probe, "host_side_check_eacces": json.loads(host.stdout) if host.stdout.strip() else host.stderr[-200:]}
    ok = bool(probe) and all(probe["paths"][p] == "ENOENT" for p in paths if p.startswith("/mnt")) and not probe["harness_pid_visible"]
    rep["pass"] = ok
    print(json.dumps(rep, sort_keys=True, indent=1))
    return 0 if ok else 1


def stage(a):
    mp = os.path.join(a.release, "MANIFEST.sha256")
    if sha_file(mp) != a.manifest_sha256:
        raise Refuse("manifest sha256 differs from the pinned one")
    os.makedirs(a.dest)
    n = 0
    for line in open(mp):
        h, name = line.split()
        if not name.startswith("tree_") or "/" in name:
            raise Refuse("unexpected manifest entry %r" % name)
        dst = os.path.join(a.dest, name)
        shutil.copyfile(os.path.join(a.release, name), dst)
        if sha_file(dst) != h:
            raise Refuse("%s differs from the manifest" % name)
        n += 1
    shutil.copyfile(mp, os.path.join(a.dest, "MANIFEST.sha256"))
    print("%d archives staged and verified" % n)


def manifest(a):
    rows = []
    for dp, _, fns in sorted(os.walk(a.out)):
        for fn in sorted(fns):
            if fn == "MANIFEST.sha256":
                continue
            p = os.path.join(dp, fn)
            rows.append("%s  %s" % (sha_file(p), os.path.relpath(p, a.out)))
    with open(os.path.join(a.out, "MANIFEST.sha256"), "w") as f:
        f.write("\n".join(rows) + "\n")
    print("%d files" % len(rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("prepare")
    p.add_argument("--archive", required=True)
    p.add_argument("--expect-sha256")
    p.add_argument("--work", required=True)
    p.add_argument("--inputs", required=True)
    p.add_argument("--labels")
    p.add_argument("--spec")
    p.add_argument("--second-impl")
    p.add_argument("--go", required=True)
    p.add_argument("--package", required=True)
    p.add_argument("--module-dir", default=".")
    p.add_argument("--arg", action="append")
    p.add_argument("--projection")
    c = s.add_parser("config")
    c.add_argument("--work", required=True)
    c.add_argument("--system", required=True, choices=sorted(M1))
    c.add_argument("--reference-arm", required=True, choices=sorted(REFS))
    c.add_argument("--program-dir", required=True)
    c.add_argument("--program-sha256", required=True)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--other-work", action="append", help="the work dirs of the OTHER trees, for must_be_unreadable (all 11 at launch)")
    c.add_argument("--budget", required=True, help="the frozen budget object, as JSON; never defaulted here")
    k = s.add_parser("check-isolation")
    k.add_argument("--work", required=True)
    k.add_argument("--go")
    k.add_argument("--others", action="append")
    e = s.add_parser("check-eacces")
    e.add_argument("--uid", type=int, required=True)
    e.add_argument("--path", action="append", default=[], help="must fail with EACCES")
    e.add_argument("--gone", action="append", default=[], help="must fail with ENOENT (absent in the launch mount namespace)")
    j = s.add_parser("probe-jail")
    j.add_argument("--work", required=True)
    j.add_argument("--other-work", action="append")
    j.add_argument("--uid", type=int, default=64123)
    j.add_argument("--budget", default='{"wall_seconds": 120, "cpu_seconds": 120, "memory_bytes": 4294967296, "tokens": 0, "usd": 0, "reference_queries": 0, "max_checks": null, "max_queries": 0}')
    g = s.add_parser("stage", help="copy the release archives to local disk and verify them against the manifest (the only step that reads the release folder)")
    g.add_argument("--release", required=True)
    g.add_argument("--manifest-sha256", required=True)
    g.add_argument("--dest", required=True)
    m = s.add_parser("manifest")
    m.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        r = {"prepare": prepare, "config": run_config, "check-isolation": check_isolation, "check-eacces": check_eacces, "probe-jail": probe_jail, "stage": stage, "manifest": manifest}[a.cmd](a)
    except Refuse as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    return r if isinstance(r, int) else 0


if __name__ == "__main__":
    sys.exit(main())
