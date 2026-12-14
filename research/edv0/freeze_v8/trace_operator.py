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
  --name            the learner work-dir name (default v8); the ledger is copied to TOP/op/<name>.run.jsonl
Nothing in research/evo/gate or the edv0 tree changes. The operator files (launcher, probe) are outside the import closure.

  python3 -B trace_operator.py prepare   --edv0 EDV0 --gate GATE --top /srv/edv0-v8 --base COMMIT --traffic-file F --holdout-file H [...]
  python3 -B trace_operator.py provision --gate GATE --top /srv/edv0-v8 [--forbid-clone-path P ...]
  python3 -B trace_operator.py rehearse  --gate GATE --top /srv/edv0-v8      # probe learner: paths, toolchain, clone, what it sees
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


def forbid_list(a):
    out = list(a.forbid_clone_path or [])
    if a.forbid_list:
        with open(a.forbid_list) as f:
            out += [x.rstrip("\n") for x in f]
    return out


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
    S = gate_mod(a.gate)
    S.provision_edv0(os.path.join(top, "root"), os.path.join(top, "d0"), a.toolchain, os.path.join(top, "op", "traffic_holdout.jsonl"),
                     quota_mb=2048, tmp_mb=1024)
    w = os.path.join(top, "root", "learner", a.name)
    shutil.copytree(os.path.join(top, "op", "clone"), os.path.join(w, "clone"))
    for dp, dns, fns in os.walk(w):
        os.chown(dp, LEARNER_UID, LEARNER_UID)
        for n in fns:
            os.chown(os.path.join(dp, n), LEARNER_UID, LEARNER_UID)
    print(json.dumps({"forbidden_checked": len([x for x in forbid_list(a) if x.strip() and not x.startswith("#")]),
                      "pins": S.pins(os.path.join(top, "root"))}, default=str)[:2000])


def launch(a, probe):
    S = gate_mod(a.gate)
    top = os.path.abspath(a.top)
    root, code = os.path.join(top, "root"), os.path.join(top, "code")
    argv = [os.path.join(code, "v8_probe.py"), a.name] if probe else run_argv(code, root, a.name, a)
    if not probe:
        line = "%s: gate wait %.1f s per request (measured worst case %.1f s); a timeout VOIDS the run; argv %s" % (
            a.name, a.gate_timeout_s, a.gate_worst_case_s, json.dumps(argv[1:]))
        print(line, flush=True)
        with open(os.path.join(top, "op", "%s_run.log" % a.name), "a") as f:
            f.write(line + "\n")
    res = S.run(root, argv, timeout_s=a.timeout, code_dirs=[code])
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    if not probe:
        led = os.path.join(root, "learner", a.name, "run.jsonl")
        try:
            recs = [json.loads(x)["payload"] for x in open(led)]
            meta = (recs[0].get("adapter_meta") or {})
            print(json.dumps({"net_isolation": meta.get("net_isolation"), "no_unshare": meta.get("no_unshare"), "go_only": meta.get("go_only"),
                              "protocols_md_sha256": meta.get("protocols_md_sha256"), "gate_timeout_s": recs[0].get("gate_timeout_s"),
                              "run_end": recs[-1] if recs[-1].get("stage") == "run_end" else None}, sort_keys=True, default=str)[:4000])
            shutil.copyfile(led, os.path.join(top, "op", "%s.run.jsonl" % a.name))
        except (OSError, ValueError, IndexError) as e:
            print("%s: ledger unreadable: %s" % (a.name, e))
    sys.exit(1 if res.get("halted") else 0)


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["prepare", "provision", "rehearse", "run"])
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
    else:
        if a.cmd == "run":
            if not (a.gate_timeout_s and a.gate_worst_case_s and a.base):
                sys.exit("run needs --base, --gate-worst-case-s (the gate lane's measured worst case) and --gate-timeout-s (>= 2x it)")
            if a.gate_timeout_s < 2 * a.gate_worst_case_s:
                sys.exit("--gate-timeout-s must be at least 2x --gate-worst-case-s")
        launch(a, a.cmd == "rehearse")


if __name__ == "__main__":
    main()
