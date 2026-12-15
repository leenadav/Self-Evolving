#!/usr/bin/env python3
"""v8 isolated-gate trace operator (root): one EDv0 dev run through the REAL gate backend, for the read trace of a freeze.

Generalised from the f4 / dk3 operators (project folder edv0/f4/f4_operator_dk3.py). Its layout, launcher, probe, provisioning
and launch are the same; these were hard-coded there and are inputs here:
  --base            the pinned protocol-detector commit of D0 (was e5c0f90); it must be listed in the adapter's pins.json
  --patch           knockout patches applied to D0 (git apply --check first); without any, the built-in dev knockouts
  --traffic-file / --holdout-file   the dev traffic the learner reads, and the gate-only holdout (copied to TOP/op only)
  --code-dir        extra repository directories copied read-only next to research/evo/edv0 (e.g. a synthesis module tree
                    outside edv0); research/engineering/{m1,m2}_pipeline are always copied, as before
  --run-arg         options passed unchanged to run/dev_run.py after the fixed ones (repeatable; write --run-arg=--flag for an
                    option that starts with "--"); --labels, --cand-cap, --expect-cand-cap, --expect-m1-arm are inputs too
  --forbid-clone-path   a path, relative to D0, that must NOT exist in the learner's clone (repeatable, or --forbid-list FILE,
                    one per line; the list stays in custody, not in git). provision refuses when any exists. The fanotify trace
                    does not see reads inside the learner's tmpfs clone, so a file that must not be read must not be there.
  --scrub-config    provision: a JSON file (custody, never in git) that runs the content scrub SCRUB-1 (family_scrub_check.py,
                    PR #480) on the learner clone source with its MANDATORY positive control (CF, 14 Dec): keys tool, tool_sha256,
                    control_tree, cases, labels, out, and optional terms, allowlist, window. provision refuses unless the scrub
                    exits 0 (1 = traces found, 2 = invalid run, including a positive control that found nothing), and refuses when
                    the tool's sha differs from tool_sha256. Only the scrub's stdout (counts only) is printed. Without
                    --scrub-config provision refuses, unless --dev-no-scrub says this is a dev rehearsal with no removed family
                    (logged). The path check (--forbid-*) is not enough alone: F's text can sit in files no list names.
  --holdout-scope   provision: a custody JSON (never in git) passed to supervisor.provision_edv0(holdout_scope=...), the
                    gate-scope v2 keys exclude_file, exclude_min, f_label, opaque_salt, f_holdout_min, neg_min, dev_min. After
                    provisioning, provision refuses if the learner-readable gate/criteria/backend.json carries any scope secret
                    (opaque_salt, f_label, exclude_file, the minimums) instead of only holdout_scope / scope_file / scope_sha256
                    (GATE-PRIV-1, #513; a gate without it fails here). Only key names and counts are printed, never values.
                    The salt must be at least 32 characters (stricter than the gate's 16; the KH's generator rule is in the freeze
                    record). This check covers backend.json only; every other learner-visible path is covered by the visible-set
                    probe and the KH scan, so it is not a leak proof. The substring test can refuse a clean provision when f_label
                    is short and happens to occur in the file; that fails closed. A refused provision is VOID: the operator
                    unmounts and deletes TOP/root (its backend.json may hold the secrets) and writes TOP/op/<name>_VOID.txt; if the
                    deletion fails it writes root/SUPERVISOR_HALT so the root can never run. run refuses while a VOID record exists
  run               refuses unless provision left a scrub record (op/<name>_scrub.txt); a skipped scrub needs --dev-no-scrub again
  --counted         run: refuses a skipped scrub record and --dev-no-scrub (CF condition a)
  tree shas         provision records the tree sha of the scrubbed source (op/clone) and of the learner's copy (must be equal);
                    run refuses if the copy changed before start, and records it after the run (op/<name>_trees.json; equal
                    to the start unless an admission edited the clone, which the record lists) (CF condition b)
  .git              is always forbidden in the learner clone (KH condition b), in addition to the custody list
  --name            the learner work-dir name (default v8); the ledger is copied to TOP/op/<name>.run.jsonl
  visible set       (H11, RT-2 P2f; CF 15 Dec 09:04Z) provision runs visible_set.PROBE_SRC as uid 62200 through the same wrap()
                    call the run uses (supervisor.run_as_learner, the same root, uid, mode and code dirs), and refuses unless what the
                    learner sees equals the host-side expected set (visible_set.compare: no extra or missing path, hashes equal,
                    nothing writable outside learner/, spool/ and /tmp, hidden mounts as wrap() makes them, no /mnt, /home, ...).
                    The record is TOP/op/<name>_visible.json (outside the learner's view; its sha goes in the freeze record, with
                    visible_set.py's). run refuses unless that record passed, its wrap configuration equals the one run uses, and a
                    re-hash of the expected set at launch equals the one recorded at provision. `rehearse` (and anything else
                    run as the learner) writes into learner/, so after a rehearse run `visible` again before `run`:
                    prepare -> provision -> [rehearse -> visible] -> run. rehearse also checks that a real learner launch
                    (learner_main.py, gate and broker running) sees the same mount table as the probe (op/<name>_rehearse_mounts.json)
Mount record (CF rule E3/R6): provision writes TOP/op/<name>_mount.json with the filesystem type of the learner work dir as the
host sees it (/proc/self/mountinfo), and rehearse prints the type the learner sees for its clone. The gate supervisor mounts
<root>/learner as tmpfs today, so this record will say tmpfs until the gate lane changes that layout.
Nothing in research/evo/gate or the edv0 tree changes. The operator files (launcher, probe) are outside the import closure.

  python3 -B trace_operator.py prepare   --edv0 EDV0 --gate GATE --top /srv/edv0-v8 --base COMMIT --traffic-file F --holdout-file H [...]
  python3 -B trace_operator.py provision --gate GATE --top /srv/edv0-v8 [--forbid-clone-path P ...]
  python3 -B trace_operator.py rehearse  --gate GATE --top /srv/edv0-v8      # probe learner: paths, toolchain, clone, what it sees
  python3 -B trace_operator.py visible   --gate GATE --top /srv/edv0-v8      # re-prove the learner's visible set (after a rehearse)
  python3 -B trace_operator.py run       --gate GATE --top /srv/edv0-v8 --cand-cap N --gate-worst-case-s W --gate-timeout-s T [--run-arg=...]

The read trace: start research/edv0/freeze_v8/fan_watch.py on TOP's filesystem BEFORE provision, stop it after run, then
read_diff.py against the freeze's closure and addendum (see README.md in this directory).
Python 3.9, standard library only."""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visible_set as V   # noqa: E402

LEARNER_UID = 62200
ENTRY = '''import os, runpy, sys
root = os.environ["EDV0_ROOT"]
os.environ["EVO_GOROOT"] = os.path.join(root, "toolchain")
os.environ["EVO_NO_UNSHARE"] = "1"
here = os.path.dirname(os.path.abspath(__file__))
script = os.path.join(here, "research", "evo", "edv0", "run", "dev_run.py")
sys.argv = [script] + sys.argv[1:]
runpy.run_path(script, run_name="__main__")
'''
PROBE = '''import json, os, subprocess, sys
root = os.environ["EDV0_ROOT"]; here = os.path.dirname(os.path.abspath(__file__)); out = {}
name = sys.argv[1] if len(sys.argv) > 1 else "v8"
gr = os.path.join(root, "toolchain")
out["go_version"] = subprocess.run([os.path.join(gr, "bin", "go"), "version"], capture_output=True, text=True,
                                   env={"GOROOT": gr, "GOTOOLCHAIN": "local", "HOME": os.path.join(root, "learner")}).stdout.strip()
clone = os.path.join(root, "learner", name, "clone")
out["clone_go"] = os.path.isdir(os.path.join(clone, "go")); out["clone_base"] = open(os.path.join(clone, ".evo_base.json")).read()
out["clone_top"] = sorted(os.listdir(clone))
out["code"] = os.path.isfile(os.path.join(here, "research", "evo", "edv0", "run", "dev_run.py"))
out["m1"] = os.path.isfile(os.path.join(here, "research", "engineering", "m1_pipeline", "m1.py"))
out["traffic_lines"] = sum(1 for _ in open(os.path.join(here, "data", "traffic_dev.jsonl")))
out["holdout_bytes"] = os.path.getsize(os.path.join(here, "data", "empty_holdout.jsonl"))
best = None
for line in open("/proc/self/mountinfo"):
    left, _, right = line.partition(" - ")
    mp = left.split()[4]
    if (os.path.realpath(clone) + "/").startswith(mp.rstrip("/") + "/") and (best is None or len(mp) > len(best[0])):
        best = (mp, right.split()[0])
out["clone_mount_in_learner_view"] = {"mount_point": best[0], "fstype": best[1]} if best else None
mounts = []
for line in open("/proc/self/mountinfo"):   # the same normalisation as visible_set.PROBE_SRC (point, fstype, options, super options)
    left, _, right = line.partition(" - ")
    l, r = left.split(), right.split()
    mounts.append([l[4].replace("\\040", " "), r[0] if r else "", l[5], r[2] if len(r) > 2 else ""])
out["mounts"] = mounts
for p in ("/home/user/protocol-detector", "/mnt/project-files", os.path.join(root, "gate", "private")):
    out["sees " + p] = os.path.exists(p)
print(json.dumps(out, sort_keys=True))
'''
FIXED_RUN = ("--gate", "isolated")


def run_argv(code, root, name, a):
    """The learner's argv for `run` (pure: tested without a gate)."""
    if a.cand_cap is None:
        raise SystemExit("run needs --cand-cap (the registered cap; no default)")
    argv = [os.path.join(code, "v8_entry.py"), "--work", os.path.join(root, "learner", name),
            "--traffic", os.path.join(code, "data", "traffic_dev.jsonl"), "--holdout", os.path.join(code, "data", "empty_holdout.jsonl"),
            "--gate-root", root, "--gate-timeout-s", str(a.gate_timeout_s), "--gate-worst-case-s", str(a.gate_worst_case_s)]
    argv += list(FIXED_RUN) + ["--labels", a.labels, "--cand-cap", str(a.cand_cap), "--expect-cand-cap", str(a.cand_cap),
                               "--expect-m1-arm", a.expect_m1_arm, "--base", a.base]
    fixed = {"--work", "--traffic", "--holdout", "--gate-root", "--gate", "--labels", "--cand-cap", "--expect-cand-cap",
             "--expect-m1-arm", "--base", "--gate-timeout-s", "--gate-worst-case-s"}
    for x in a.run_arg:
        if x.split("=", 1)[0] in fixed:
            raise SystemExit("--run-arg %s: that option is set by the operator itself" % x)
    return argv + list(a.run_arg)


def forbidden_present(clone, paths):
    """The listed D0-relative paths that exist in CLONE (a path with .. or an absolute path is refused)."""
    bad = []
    for p in paths:
        p = p.strip()
        if not p or p.startswith("#"):
            continue
        if os.path.isabs(p) or ".." in p.split("/"):
            raise SystemExit("forbid path %r must be relative to D0, without .." % p)
        if os.path.lexists(os.path.join(clone, p)):
            bad.append(p)
    return sorted(bad)


ALWAYS_FORBIDDEN = (".git",)   # KH condition (b): no history in the learner clone, whatever the custody list says


def forbid_list(a):
    out = list(ALWAYS_FORBIDDEN) + list(a.forbid_clone_path or [])
    if a.forbid_list:
        with open(a.forbid_list) as f:
            out += [x.rstrip("\n") for x in f]
    return out


def mount_of(path, mountinfo="/proc/self/mountinfo"):
    """The mount that holds PATH: {mount_point, fstype, source} from the longest mount point that prefixes it."""
    path = os.path.realpath(path)
    best = None
    with open(mountinfo) as f:
        for line in f:
            left, _, right = line.partition(" - ")
            mp = left.split()[4].replace("\\040", " ")
            r = right.split()
            if (path == mp or path.startswith(mp.rstrip("/") + "/")) and (best is None or len(mp) > len(best["mount_point"])):
                best = {"mount_point": mp, "fstype": r[0] if r else None, "source": r[1] if len(r) > 1 else None}
    return best


SCRUB_KEYS = ("tool", "tool_sha256", "control_tree", "cases", "labels", "out")


def scrub_argv(cfg, tree):
    """The SCRUB-1 command line for TREE from a custody config (pure; tested). Refuses a config missing a key or a control."""
    miss = [k for k in SCRUB_KEYS if not cfg.get(k)]
    if miss:
        raise SystemExit("scrub config: missing %s" % ", ".join(miss))
    argv = [sys.executable, "-I", "-B", cfg["tool"], "--tree", tree, "--control-tree", cfg["control_tree"], "--cases", cfg["cases"],
            "--out", cfg["out"]]
    for lab in cfg["labels"]:
        argv += ["--label", lab]
    for t in cfg.get("terms") or []:
        argv += ["--term", t]
    if cfg.get("allowlist"):
        argv += ["--allowlist", cfg["allowlist"]]
    if cfg.get("window"):
        argv += ["--window", str(int(cfg["window"]))]
    return argv


def run_scrub(cfg_path, tree):
    """Run SCRUB-1 on TREE; returns its stdout (counts only). Exits (refuses) on a sha mismatch or any non-zero exit."""
    import hashlib
    with open(cfg_path) as f:
        cfg = json.load(f)
    argv = scrub_argv(cfg, tree)
    with open(cfg["tool"], "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    if got != cfg["tool_sha256"]:
        raise SystemExit("provision refused: the scrub tool's sha256 %s is not the configured %s" % (got[:16], str(cfg["tool_sha256"])[:16]))
    r = subprocess.run(argv, capture_output=True, text=True)
    if r.returncode != 0:   # stdout is counts only by the tool's contract; stderr may name paths, so it is not printed
        raise SystemExit("provision refused: the content scrub exited %d (%s); counts: %s" % (
            r.returncode, {1: "traces found", 2: "invalid run or positive control failed"}.get(r.returncode, "error"), r.stdout.strip()[-2000:]))
    return r.stdout.strip()


SCOPE_KEYS = ("exclude_file", "exclude_min", "f_label", "opaque_salt", "f_holdout_min", "neg_min", "dev_min")
PUBLIC_SCOPE_KEYS = ("holdout_scope", "scope_file", "scope_sha256")
MIN_SALT_CHARS = 32
LEAKY_CRITERIA_KEYS = ("exclude_sha256", "holdout_file")   # pre-#513 criteria carried these; ruled learner-readable and leaky (KH)


def load_holdout_scope(path):
    """The gate-scope v2 custody config (refuses a missing or unknown key; values are never printed)."""
    with open(path) as f:
        cfg = json.load(f)
    miss = [k for k in SCOPE_KEYS if k not in cfg]
    extra = sorted(set(cfg) - set(SCOPE_KEYS))
    if miss or extra:
        raise SystemExit("holdout scope config: missing %s, unknown %s" % (miss, extra))
    if len(str(cfg["opaque_salt"])) < MIN_SALT_CHARS:
        raise SystemExit("holdout scope config: opaque_salt shorter than %d characters (CF; the gate's own minimum is 16)" % MIN_SALT_CHARS)
    return cfg


def void_root(S, top, name, why):
    """A refused provision (CF condition 2 on #516): unmount and delete TOP/root, record op/<name>_VOID.txt; if the deletion
    fails, write root/SUPERVISOR_HALT (a halted root never runs again). Returns True when the root is gone."""
    root = os.path.join(top, "root")
    with open(os.path.join(top, "op", "%s_VOID.txt" % name), "w") as f:
        f.write("VOID: %s\n" % why)
    try:
        S.deprovision(root)
        shutil.rmtree(root)
        gone = not os.path.exists(root)
    except OSError:
        gone = False
    if not gone:
        try:
            with open(os.path.join(root, "SUPERVISOR_HALT"), "w") as f:
                f.write("VOID: provision refused (%s); never run this root\n" % why)
        except OSError:
            pass
    with open(os.path.join(top, "op", "%s_VOID.txt" % name), "a") as f:
        f.write("root deleted: %s\n" % gone)
    return gone


def scope_leak_errors(backend_json, cfg):
    """GATE-PRIV-1: the learner-readable criteria may carry only the public scope keys. Any scope parameter key, or any scope
    value (the salt, the label) as text anywhere in the file, is an error."""
    with open(backend_json) as f:
        raw = f.read()
    crit = json.loads(raw)
    errs = ["criteria carry scope key %s" % k for k in SCOPE_KEYS + LEAKY_CRITERIA_KEYS if k in crit]
    if crit.get("holdout_scope") != "v2" or not all(crit.get(k) for k in PUBLIC_SCOPE_KEYS):
        errs.append("criteria lack the public scope keys %s" % (PUBLIC_SCOPE_KEYS,))
    for k in ("opaque_salt", "f_label"):
        if str(cfg[k]) and str(cfg[k]) in raw:
            errs.append("criteria text contains the %s value" % k)
    return errs


def gate_mod(gate):
    sys.path.insert(0, os.path.abspath(gate))
    import supervisor as S
    return S


def chmod_ro(top):
    for dp, dns, fns in os.walk(top):
        os.chmod(dp, 0o755)
        for n in fns:
            os.chmod(os.path.join(dp, n), 0o444)


def prepare(a):
    top = os.path.abspath(a.top)
    if os.path.exists(top):
        sys.exit("%s exists" % top)
    if not (a.edv0 and a.base and a.traffic_file and a.holdout_file):
        sys.exit("prepare needs --edv0, --base, --traffic-file and --holdout-file")
    os.makedirs(os.path.join(top, "code", "data"))
    os.chmod(top, 0o755)
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    research = os.path.dirname(os.path.dirname(os.path.abspath(a.edv0)))
    shutil.copytree(a.edv0, os.path.join(top, "code", "research", "evo", "edv0"), ignore=ign)
    for n in ("m1_pipeline", "m2_pipeline"):
        shutil.copytree(os.path.join(research, "engineering", n), os.path.join(top, "code", "research", "engineering", n), ignore=ign)
    for d in a.code_dir or []:
        rel = os.path.relpath(os.path.abspath(d), os.path.dirname(research))
        if rel.startswith("..") or not rel.startswith("research" + os.sep):
            sys.exit("--code-dir %s must be inside the repository's research/ tree" % d)
        shutil.copytree(d, os.path.join(top, "code", rel), ignore=ign)
    with open(os.path.join(top, "code", "v8_entry.py"), "w") as f:
        f.write(ENTRY)
    with open(os.path.join(top, "code", "v8_probe.py"), "w") as f:
        f.write(PROBE)
    with open(os.path.join(top, "code", "v8_visible.py"), "w") as f:
        f.write(V.PROBE_SRC)
    shutil.copyfile(a.traffic_file, os.path.join(top, "code", "data", "traffic_dev.jsonl"))
    open(os.path.join(top, "code", "data", "empty_holdout.jsonl"), "w").close()
    os.makedirs(os.path.join(top, "op"))
    shutil.copyfile(a.holdout_file, os.path.join(top, "op", "traffic_holdout.jsonl"))
    chmod_ro(os.path.join(top, "code"))
    sys.path.insert(0, a.edv0)
    from adapter.protocol import clone as CL
    from dev_gaps.knockouts import KNOCKOUTS
    d0 = os.path.join(top, "op", "clone")
    CL.materialize(d0, a.pd, a.base)
    if a.patch:
        for pt in a.patch:
            for args in (["--check"], []):
                r = subprocess.run(["git", "apply"] + args + [os.path.abspath(pt)], cwd=d0, capture_output=True, text=True)
                if r.returncode:
                    sys.exit("%s does not apply: %s" % (pt, r.stderr))
    else:
        for ko, k in sorted(KNOCKOUTS.items()):
            p = os.path.join(d0, k["file"])
            s = open(p).read()
            if s.count(k["old"]) != 1:
                sys.exit("%s does not apply" % ko)
            open(p, "w").write(s.replace(k["old"], k["new"]))
    shutil.copytree(d0, os.path.join(top, "d0"), ignore=shutil.ignore_patterns(".evo_*"))
    print(json.dumps({"top": top, "base": a.base, "patches": len(a.patch or []), "code_dirs": a.code_dir or [], "d0_tree": CL.tree_id(d0)}))


def provision(a):
    top = os.path.abspath(a.top)
    bad = forbidden_present(os.path.join(top, "op", "clone"), forbid_list(a))
    if bad:   # counts only: the list itself may be custody material
        sys.exit("provision refused: %d forbidden path(s) present in the learner clone (see the custody list)" % len(bad))
    if a.scrub_config:
        scrub = run_scrub(a.scrub_config, os.path.join(top, "op", "clone"))
    elif a.dev_no_scrub:
        scrub = "NOT RUN: --dev-no-scrub (dev rehearsal, no removed family)"
    else:
        sys.exit("provision refused: no --scrub-config (the content scrub is required; --dev-no-scrub only for a dev rehearsal)")
    with open(os.path.join(top, "op", "%s_scrub.txt" % a.name), "w") as f:
        f.write(scrub + "\n")
    S = gate_mod(a.gate)
    scope = load_holdout_scope(a.holdout_scope) if a.holdout_scope else None
    S.provision_edv0(os.path.join(top, "root"), os.path.join(top, "d0"), a.toolchain, os.path.join(top, "op", "traffic_holdout.jsonl"),
                     quota_mb=2048, tmp_mb=1024, **({"holdout_scope": scope} if scope else {}))
    if scope:
        leak = scope_leak_errors(os.path.join(top, "root", "gate", "criteria", "backend.json"), scope)
        if leak:
            gone = void_root(S, top, a.name, "criteria expose the holdout scope: " + "; ".join(leak))
            sys.exit("provision refused: the learner-readable gate criteria expose the holdout scope (%s); the gate needs GATE-PRIV-1 "
                     "(#513). This provision is VOID (root %s)" % ("; ".join(leak), "deleted" if gone else "NOT deleted, halted: destroy it"))
    w = os.path.join(top, "root", "learner", a.name)
    shutil.copytree(os.path.join(top, "op", "clone"), os.path.join(w, "clone"))
    for dp, dns, fns in os.walk(w):
        os.chown(dp, LEARNER_UID, LEARNER_UID)
        for n in fns:
            os.chown(os.path.join(dp, n), LEARNER_UID, LEARNER_UID)
    src_sha, copy_sha = tree_sha(os.path.join(top, "op", "clone")), tree_sha(os.path.join(w, "clone"))
    if src_sha != copy_sha:
        sys.exit("provision refused: the learner copy %s differs from the scrubbed source %s" % (copy_sha[:16], src_sha[:16]))
    with open(os.path.join(top, "op", "%s_trees.json" % a.name), "w") as f:
        json.dump({"scrubbed_source": src_sha, "learner_copy_at_provision": copy_sha}, f, indent=1, sort_keys=True)
    mnt = mount_of(w)
    with open(os.path.join(top, "op", "%s_mount.json" % a.name), "w") as f:
        json.dump({"learner_work": w, "host_mount": mnt}, f, sort_keys=True)
    vis = visible_probe(S, a.gate, top, a.name)
    if vis["errors"]:
        sys.exit("provision refused: the learner's visible set is not the expected one (%d difference(s), first: %s; record %s)" % (
            len(vis["errors"]), vis["errors"][0], os.path.join(top, "op", "%s_visible.json" % a.name)))
    print(json.dumps({"forbidden_checked": len([x for x in forbid_list(a) if x.strip() and not x.startswith("#")]),
                      "scrub": scrub, "learner_work_mount": mnt, "pins": S.pins(os.path.join(top, "root"))}, default=str)[:3000])


def code_dirs_of(top):
    """The learner's read-only code dirs: one list for the visible-set probe and the run, so both get the same namespace."""
    return [os.path.join(top, "code")]


def visible_probe(S, gate, top, name, runner=None):
    """Run the visible-set probe as the learner (same wrap() call as the run) and write TOP/op/<name>_visible.json. Returns the
    record; record["errors"] empty = proven. A probe that fails, halts, times out or is truncated is an error, never a pass."""
    root, cds = os.path.join(top, "root"), code_dirs_of(top)
    cfg, cfg_sha = V.wrap_config(root, LEARNER_UID, "learner", cds, os.path.abspath(gate))
    run = runner or (lambda: S.run_as_learner(root, ["/usr/bin/python3", "-I", "-B", os.path.join(cds[0], "v8_visible.py")],
                                              timeout_s=3600.0, code_dirs=cds))
    res = run()
    errs = []
    if res.get("exit") != 0 or res.get("attempts") or res.get("halted") or res.get("timed_out") or res.get("tracer_failed"):
        errs.append("probe did not finish cleanly (exit %r, attempts %d, timed_out %r)" % (
            res.get("exit"), len(res.get("attempts") or []), res.get("timed_out")))
    mounts, ent, perr = V.parse_probe(res.get("stdout") or "")
    errs += perr
    exp = V.expected_set(root, cds)
    if not perr:
        errs += V.compare(exp, mounts, ent, root, cds)
    rec = {"wrap_config": cfg, "wrap_config_sha256": cfg_sha, "expected_sha256": V.digest(exp), "probe_sha256": V.digest(ent),
           "visible_set_py_sha256": V.sha256_file(V.__file__), "n_expected": len(exp), "n_probe": len(ent), "mounts": mounts,
           "errors": errs, "entries": sorted([k] + v for k, v in ent.items())}
    with open(os.path.join(top, "op", "%s_visible.json" % name), "w") as f:
        json.dump(rec, f, sort_keys=True)
    print(json.dumps({k: rec[k] for k in ("wrap_config_sha256", "expected_sha256", "probe_sha256", "n_expected", "n_probe")},
                     sort_keys=True) + " visible-set errors %d" % len(errs))
    return rec


def visible_gate(top, name, gate):
    """run: refuse unless provision's visible-set record passed, the run's wrap configuration equals the recorded one, and the
    expected set re-hashed now equals the one recorded at provision (nothing in it changed between probe and launch)."""
    p = os.path.join(top, "op", "%s_visible.json" % name)
    if not os.path.isfile(p):
        raise SystemExit("run refused: no visible-set record %s (provision did not prove the learner's view)" % p)
    with open(p) as f:
        rec = json.load(f)
    if rec.get("errors") or not rec.get("expected_sha256"):
        raise SystemExit("run refused: the visible-set record has %d error(s)" % len(rec.get("errors") or []) if rec.get("errors")
                         else "run refused: the visible-set record has no expected_sha256")
    root, cds = os.path.join(top, "root"), code_dirs_of(top)
    if V.wrap_config(root, LEARNER_UID, "learner", cds, os.path.abspath(gate))[1] != rec.get("wrap_config_sha256"):
        raise SystemExit("run refused: the run's namespace configuration differs from the one the visible set was proven in")
    if V.digest(V.expected_set(root, cds)) != rec["expected_sha256"]:
        raise SystemExit("run refused: the learner's expected visible set changed since provision")
    return rec


def rehearse_mounts(top, name, learner_stdout):
    """CF point 2 on H11: the mount table of a real learner launch (supervisor.run: learner_main.py, gate and broker running)
    must equal the one the visible-set probe saw at provision. Writes op/<name>_rehearse_mounts.json."""
    out = {"equal": False}
    try:
        got = json.loads(learner_stdout.strip().splitlines()[-1])["mounts"]
        with open(os.path.join(top, "op", "%s_visible.json" % name)) as f:
            want = json.load(f)["mounts"]
    except (OSError, ValueError, KeyError, IndexError) as e:
        out["error"] = "%s: %s" % (e.__class__.__name__, e)
    else:
        out.update(equal=got == want, n_launch=len(got), n_probe=len(want),
                   only_launch=[m for m in got if m not in want], only_probe=[m for m in want if m not in got])
    with open(os.path.join(top, "op", "%s_rehearse_mounts.json" % name), "w") as f:
        json.dump(out, f, sort_keys=True)
    return out


def tree_sha(root):
    """sha256 over the sorted (relative path, kind, sha256 of bytes or link target) of every entry under ROOT. Operator-side
    identity of the learner clone source and its copy (CF condition b on #483)."""
    import hashlib
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for n in sorted(fns + [d for d in dns if os.path.islink(os.path.join(dp, d))]):
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, root)
            if os.path.islink(p):
                h.update(b"L\0" + rel.encode() + b"\0" + os.readlink(p).encode() + b"\n")
            elif os.path.isfile(p):
                with open(p, "rb") as f:
                    h.update(b"F\0" + rel.encode() + b"\0" + hashlib.sha256(f.read()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def scrub_gate(top, name, dev_no_scrub, counted=False):
    """KH condition (a) on #483: `run` needs provision's scrub record. A passed SCRUB-1 report, or (dev rehearsal only) a
    --dev-no-scrub record AND --dev-no-scrub again at run time. A --counted run refuses a skipped scrub and --dev-no-scrub
    outright (CF condition a). Returns the record line."""
    if counted and dev_no_scrub:
        raise SystemExit("run refused: --counted with --dev-no-scrub")
    p = os.path.join(top, "op", "%s_scrub.txt" % name)
    if not os.path.isfile(p):
        raise SystemExit("run refused: no scrub record %s (provision did not pass)" % p)
    rec = open(p).read().strip()
    if rec.startswith("NOT RUN") and counted:
        raise SystemExit("run refused: --counted, but the scrub was skipped at provision")
    if rec.startswith("NOT RUN") and not dev_no_scrub:
        raise SystemExit("run refused: the scrub was skipped at provision (--dev-no-scrub); a run without it must say --dev-no-scrub too")
    return rec


def launch(a, probe):
    top = os.path.abspath(a.top)
    if os.path.exists(os.path.join(top, "op", "%s_VOID.txt" % a.name)):
        raise SystemExit("refused: this provision is VOID (op/%s_VOID.txt)" % a.name)
    if not probe:
        scrub_gate(top, a.name, a.dev_no_scrub, a.counted)
        trees = json.load(open(os.path.join(top, "op", "%s_trees.json" % a.name)))
        now = tree_sha(os.path.join(top, "root", "learner", a.name, "clone"))
        if now != trees["learner_copy_at_provision"]:
            raise SystemExit("run refused: the learner clone changed since provision (%s vs %s)" % (now[:16], trees["learner_copy_at_provision"][:16]))
        trees["learner_copy_at_run_start"] = now
        visible_gate(top, a.name, a.gate)
    S = gate_mod(a.gate)
    root, code = os.path.join(top, "root"), os.path.join(top, "code")
    argv = [os.path.join(code, "v8_probe.py"), a.name] if probe else run_argv(code, root, a.name, a)
    if not probe:
        line = "%s: gate wait %.1f s per request (measured worst case %.1f s); a timeout VOIDS the run; argv %s" % (
            a.name, a.gate_timeout_s, a.gate_worst_case_s, json.dumps(argv[1:]))
        print(line, flush=True)
        with open(os.path.join(top, "op", "%s_run.log" % a.name), "a") as f:
            f.write(line + "\n")
    res = S.run(root, argv, timeout_s=a.timeout, code_dirs=code_dirs_of(top))
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    if probe:
        cmp_ = rehearse_mounts(top, a.name, res.get("learner_stdout") or "")
        print(json.dumps(cmp_, sort_keys=True))
        if not cmp_["equal"]:
            sys.exit(1)
    if not probe:
        led = os.path.join(root, "learner", a.name, "run.jsonl")
        try:
            recs = [json.loads(x)["payload"] for x in open(led)]
            meta = (recs[0].get("adapter_meta") or {})
            print(json.dumps({"net_isolation": meta.get("net_isolation"), "no_unshare": meta.get("no_unshare"), "go_only": meta.get("go_only"),
                              "protocols_md_sha256": meta.get("protocols_md_sha256"), "gate_timeout_s": recs[0].get("gate_timeout_s"),
                              "run_end": recs[-1] if recs[-1].get("stage") == "run_end" else None}, sort_keys=True, default=str)[:4000])
            shutil.copyfile(led, os.path.join(top, "op", "%s.run.jsonl" % a.name))
            trees["admitted_in_run"] = (recs[-1].get("admitted") if recs[-1].get("stage") == "run_end" else None)
        except (OSError, ValueError, IndexError) as e:
            print("%s: ledger unreadable: %s" % (a.name, e))
        # after the run: an admission edits the learner's clone, so equality with the start is expected only with no admission
        trees["learner_copy_after_run"] = tree_sha(os.path.join(root, "learner", a.name, "clone"))
        trees["after_equals_start"] = trees["learner_copy_after_run"] == trees["learner_copy_at_run_start"]
        with open(os.path.join(top, "op", "%s_trees.json" % a.name), "w") as f:
            json.dump(trees, f, indent=1, sort_keys=True)
        print(json.dumps({"trees": trees}, sort_keys=True))
    sys.exit(1 if res.get("halted") else 0)


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["prepare", "provision", "rehearse", "visible", "run"])
    ap.add_argument("--top", default="/srv/edv0-v8")
    ap.add_argument("--name", default="v8")
    ap.add_argument("--edv0")
    ap.add_argument("--gate")
    ap.add_argument("--pd", default="/home/user/protocol-detector")
    ap.add_argument("--base", help="prepare and run: the pinned base commit of D0 (no default)")
    ap.add_argument("--patch", action="append", help="prepare: a knockout patch for D0 (repeatable); default the built-in dev knockouts")
    ap.add_argument("--traffic-file", help="prepare: the dev traffic the learner reads")
    ap.add_argument("--holdout-file", help="prepare: the gate-only holdout; copied to TOP/op only")
    ap.add_argument("--code-dir", action="append", help="prepare: an extra research/ directory copied read-only into the learner code")
    ap.add_argument("--forbid-clone-path", action="append", help="provision: a D0-relative path that must not be in the learner clone")
    ap.add_argument("--forbid-list", help="provision: a file of D0-relative paths, one per line (custody; not in git)")
    ap.add_argument("--scrub-config", help="provision: SCRUB-1 custody config (JSON); required unless --dev-no-scrub")
    ap.add_argument("--holdout-scope", help="provision: gate-scope v2 custody config (JSON, never in git); see the module doc")
    ap.add_argument("--dev-no-scrub", action="store_true", help="provision and run: dev rehearsal only, no removed family; skips the scrub "
                    "(logged); run then needs it too")
    ap.add_argument("--counted", action="store_true", help="run: a counted run; refuses a skipped scrub and --dev-no-scrub")
    ap.add_argument("--toolchain", default="/root/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64")
    ap.add_argument("--timeout", type=float, default=8 * 3600.0)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    ap.add_argument("--cand-cap", type=int, help="run: the registered per-gap cap (required, no default)")
    ap.add_argument("--expect-m1-arm", default="R-label")
    ap.add_argument("--run-arg", action="append", default=[], help="run: an option passed on to dev_run.py (write --run-arg=--flag)")
    ap.add_argument("--gate-worst-case-s", type=float, help="run: the gate lane's measured worst case per request (required)")
    ap.add_argument("--gate-timeout-s", type=float, help="run: the client wait, at least 2x the worst case (required)")
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "prepare":
        prepare(a)
    elif a.cmd == "provision":
        provision(a)
    elif a.cmd == "visible":
        rec = visible_probe(gate_mod(a.gate), a.gate, os.path.abspath(a.top), a.name)
        sys.exit(1 if rec["errors"] else 0)
    else:
        if a.cmd == "run":
            if not (a.gate_timeout_s and a.gate_worst_case_s and a.base):
                sys.exit("run needs --base, --gate-worst-case-s (the gate lane's measured worst case) and --gate-timeout-s (>= 2x it)")
            if a.gate_timeout_s < 2 * a.gate_worst_case_s:
                sys.exit("--gate-timeout-s must be at least 2x --gate-worst-case-s")
        launch(a, a.cmd == "rehearse")


if __name__ == "__main__":
    main()
