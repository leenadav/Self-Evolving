#!/usr/bin/env python3
"""Operator side (root) of ONE baseline arm against the permission-isolated EDv0 gate, laid out as SYSTEM's f4 run
(/mnt/project-files/edv0/f4/f4_operator.py): dev set 1 only, a DRY RUN until the gate head is cleared (PI 12:26Z).

  python3 -B arm_operator.py prepare   --edv0 EDV0_DIR --arms ARMS_DIR --gate GATE_DIR --top /srv/e2e1-arm \\
                                       --protocols-md PROTOCOLS.md [--state FILE ...]
  python3 -B arm_operator.py provision --gate GATE_DIR --top /srv/e2e1-arm --arm CONVENTIONAL
  python3 -B arm_operator.py rehearse  --gate GATE_DIR --top /srv/e2e1-arm --arm CONVENTIONAL     # a probe learner only
  python3 -B arm_operator.py run       --gate GATE_DIR --top /srv/e2e1-arm --arm CONVENTIONAL \\
                                       --gate-worst-case-s W --gate-timeout-s T [-- extra dev_run.py args]

Layout (TOP outside the gate root; nothing under /mnt or /tmp, which the learner namespace replaces):
  TOP/code/research/evo/edv0                 SYSTEM's tree at its freeze head (adapter, core triage, gate client)
  TOP/code/research/engineering/{m1,m2}_pipeline   M1 and M2, run by the adapter as subprocesses
  TOP/code/research/baselines/agent_authored/e2e1_arms   the frozen arms
  TOP/code/data/                             traffic_dev.jsonl, the supplied PROTOCOLS.md and the arm's dev state (--state)
  TOP/code/arm_entry.py                      launcher: EVO_GOROOT=<root>/toolchain, EVO_NO_UNSHARE=1, then the arms' dev_run.py
  TOP/d0                                     D0: the pinned base + the dev knockouts, exactly as SYSTEM's f4
  TOP/op/                                    the held-out traffic (gate only) and the operator's copies of the run outputs
  TOP/root                                   the gate root (supervisor.provision_edv0); TOP/root/learner/<arm>/clone = D0
The learner never sees the repository, /mnt/project-files or the held-out traffic."""
import argparse
import hashlib
import json
import os
import shutil
import sys

LEARNER_UID = 62200
ENTRY = '''import os, runpy, sys
root = os.environ["EDV0_ROOT"]
os.environ["EVO_GOROOT"] = os.path.join(root, "toolchain")
os.environ["EVO_NO_UNSHARE"] = "1"
here = os.path.dirname(os.path.abspath(__file__))
script = os.path.join(here, "research", "baselines", "agent_authored", "e2e1_arms", "dev_run.py")
sys.argv = [script] + sys.argv[1:]
runpy.run_path(script, run_name="__main__")
'''
PROBE = '''import json, os, subprocess, sys
root = os.environ["EDV0_ROOT"]; here = os.path.dirname(os.path.abspath(__file__)); out = {}
gr = os.path.join(root, "toolchain")
out["go_version"] = subprocess.run([os.path.join(gr, "bin", "go"), "version"], capture_output=True, text=True,
                                   env={"GOROOT": gr, "GOTOOLCHAIN": "local", "HOME": os.path.join(root, "learner")}).stdout.strip()
arm = sys.argv[1]
clone = os.path.join(root, "learner", arm, "clone")
out["clone_go"] = os.path.isdir(os.path.join(clone, "go"))
out["dev_run"] = os.path.isfile(os.path.join(here, "research", "baselines", "agent_authored", "e2e1_arms", "dev_run.py"))
out["m1"] = os.path.isfile(os.path.join(here, "research", "engineering", "m1_pipeline", "m1.py"))
out["data"] = sorted(os.listdir(os.path.join(here, "data")))
for p in ("/home/user/protocol-detector", "/home/user/Self-Evolving", "/mnt/project-files", os.path.join(root, "gate", "private")):
    out["sees " + p] = os.path.exists(p)
print(json.dumps(out, sort_keys=True))
'''


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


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
    code = os.path.join(top, "code")
    os.makedirs(os.path.join(code, "data"))
    os.chmod(top, 0o755)
    ign = shutil.ignore_patterns("__pycache__", "*.pyc", "tests")
    shutil.copytree(a.edv0, os.path.join(code, "research", "evo", "edv0"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    eng = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(a.edv0))), "engineering")
    for n in ("m1_pipeline", "m2_pipeline"):
        shutil.copytree(os.path.join(eng, n), os.path.join(code, "research", "engineering", n), ignore=ign)
    shutil.copytree(a.arms, os.path.join(code, "research", "baselines", "agent_authored", "e2e1_arms"), ignore=ign)
    with open(os.path.join(code, "arm_entry.py"), "w") as f:
        f.write(ENTRY)
    with open(os.path.join(code, "arm_probe.py"), "w") as f:
        f.write(PROBE)
    data = os.path.join(code, "data")
    shutil.copyfile(os.path.join(a.traffic_dir, "traffic_dev.jsonl"), os.path.join(data, "traffic_dev.jsonl"))
    shutil.copyfile(a.protocols_md, os.path.join(data, os.path.basename(a.protocols_md)))
    for p in a.state:
        shutil.copyfile(p, os.path.join(data, os.path.basename(p)))
    os.makedirs(os.path.join(top, "op"))
    shutil.copyfile(os.path.join(a.traffic_dir, "traffic_holdout.jsonl"), os.path.join(top, "op", "traffic_holdout.jsonl"))
    chmod_ro(code)
    sys.path.insert(0, a.edv0)
    from adapter.protocol import clone as CL
    from dev_gaps.knockouts import KNOCKOUTS
    d0 = os.path.join(top, "op", "clone")
    CL.materialize(d0, a.pd, a.base)
    for ko, k in sorted(KNOCKOUTS.items()):
        p = os.path.join(d0, k["file"])
        with open(p) as f:
            s = f.read()
        if s.count(k["old"]) != 1:
            sys.exit("%s does not apply" % ko)
        with open(p, "w") as f:
            f.write(s.replace(k["old"], k["new"]))
    shutil.copytree(d0, os.path.join(top, "d0"), ignore=shutil.ignore_patterns(".evo_*"))
    rec = {"top": top, "d0_tree": CL.tree_id(d0), "data": {n: sha_file(os.path.join(data, n)) for n in sorted(os.listdir(data))}}
    with open(os.path.join(top, "op", "prepare.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    print(json.dumps(rec, sort_keys=True))


def provision(a):
    S = gate_mod(a.gate)
    top = os.path.abspath(a.top)
    S.provision_edv0(os.path.join(top, "root"), os.path.join(top, "d0"), a.toolchain, os.path.join(top, "op", "traffic_holdout.jsonl"),
                     quota_mb=2048, tmp_mb=1024)   # backend timeout and release pad: the gate's defaults
    w = os.path.join(top, "root", "learner", a.arm)
    shutil.copytree(os.path.join(top, "op", "clone"), os.path.join(w, "clone"))
    for dp, dns, fns in os.walk(w):
        os.chown(dp, LEARNER_UID, LEARNER_UID)
        for n in fns:
            os.chown(os.path.join(dp, n), LEARNER_UID, LEARNER_UID)
    print(json.dumps(S.pins(os.path.join(top, "root")), default=str)[:2000])


def run_argv(a, top):
    """The learner's dev_run.py arguments: the counted setting (the operator's --cap, --cand-cap and --m2-max-candidates, given
    explicitly and never defaulted (prereg section 5); localize both; the supplied PROTOCOLS.md), the arm's
    dev state from TOP/code/data, and the isolated gate. Paths are the learner's view of TOP/code."""
    code, root = os.path.join(top, "code"), os.path.join(top, "root")
    data = os.path.join(code, "data")
    argv = [os.path.join(code, "arm_entry.py"), "--arm", a.arm, "--edv0", os.path.join(code, "research", "evo", "edv0"),
            "--traffic", os.path.join(data, "traffic_dev.jsonl"), "--work", os.path.join(root, "learner", a.arm),
            "--cap", str(a.cap), "--cand-cap", str(a.cand_cap), "--m2-max-candidates", str(a.m2_max_candidates), "--salt", a.salt, "--seed", "0", "--labels", "supplied", "--arm-localize", "both",
            "--e2e1-protocols-md", os.path.join(data, os.path.basename(a.protocols_md)),
            "--gate", "isolated", "--gate-root", root, "--gate-timeout-s", str(a.gate_timeout_s),
            "--gate-worst-case-s", str(a.gate_worst_case_s), "--out", os.path.join(root, "learner", a.arm, "out.json")]
    st = sorted(os.listdir(data))
    if "dev_logs.json" in st:
        argv += ["--dev-logs", os.path.join(data, "dev_logs.json")]
    if "witnesses.json" in st:
        argv += ["--witnesses", os.path.join(data, "witnesses.json")]
    led = [os.path.join(data, n) for n in st if n.endswith(".ledger.json")]
    if led:
        argv += ["--dev-ledgers"] + led
    return argv + list(a.extra or [])


def used_root_errors(root):
    """One arm run per gate root (CF via PI, 14:49Z): the same request ids recur across arms ("rid used before"), and a
    used root's admitted diffs change the parent. A run refuses a root whose gate ledger has any verdict, or whose view,
    spool or admitted directory is not empty. The rehearsal's start/stop ledger records are allowed."""
    errs = []
    led = os.path.join(root, "gate", "state", "ledger.jsonl")
    if os.path.exists(led):
        with open(led) as f:
            kinds = [json.loads(x).get("kind") for x in f if x.strip()]
        if any(k not in ("start", "stop") for k in kinds):
            errs.append("gate ledger %s has %d records beyond start/stop: use a fresh gate root" % (
                led, sum(1 for k in kinds if k not in ("start", "stop"))))
    for d in ("view", "spool", "admitted"):
        p = os.path.join(root, d)
        if os.path.isdir(p) and [n for n in os.listdir(p) if not n.startswith(".")]:
            errs.append("%s is not empty: use a fresh gate root" % p)
    return errs


def launch(a, probe):
    S = gate_mod(a.gate)
    top = os.path.abspath(a.top)
    root, code = os.path.join(top, "root"), os.path.join(top, "code")
    if not probe:
        errs = used_root_errors(root)
        if errs:
            sys.exit("; ".join(errs))
    argv = [os.path.join(code, "arm_probe.py"), a.arm] if probe else run_argv(a, top)
    if not probe:
        line = "%s: gate wait %.1f s per request (measured worst case %.1f s); a timeout VOIDS the run" % (
            a.arm, a.gate_timeout_s, a.gate_worst_case_s)
        print(line, flush=True)
        with open(os.path.join(top, "op", "arm_run.log"), "a") as f:
            f.write(line + "\n" + json.dumps(argv) + "\n")
    res = S.run(root, argv, timeout_s=a.timeout, code_dirs=[code])
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    if not probe:
        out = os.path.join(root, "learner", a.arm, "out.json")
        if os.path.exists(out):
            shutil.copyfile(out, os.path.join(top, "op", "%s.out.json" % a.arm))
            print(json.dumps({"out_sha256": sha_file(out)}))
        else:
            print("%s: no out.json" % a.arm)
    sys.exit(1 if res.get("halted") else 0)


def run_args_errors(a):
    """A counted run needs the three budget values given explicitly (no defaults: prereg section 5 forbids a fixed 40) and a
    gate wait of at least twice the gate lane's worst case."""
    errs = ["run needs --%s (no default)" % k.replace("_", "-") for k in ("cap", "cand_cap", "m2_max_candidates")
            if getattr(a, k) is None]
    if not (a.gate_timeout_s and a.gate_worst_case_s and a.gate_timeout_s >= 2 * a.gate_worst_case_s):
        errs.append("run needs --gate-worst-case-s and --gate-timeout-s >= 2x it")
    return errs


def parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "provision", "rehearse", "run"])
    ap.add_argument("--top", default="/srv/e2e1-arm")
    ap.add_argument("--arm", default="CONVENTIONAL")
    ap.add_argument("--edv0")
    ap.add_argument("--arms", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--gate")
    ap.add_argument("--pd", default="/home/user/protocol-detector")
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--traffic-dir", default="/mnt/project-files/edv0/dev_traffic")
    ap.add_argument("--protocols-md", default="/mnt/project-files/cf_specs/supplied/PROTOCOLS_e5c0f90.md")
    ap.add_argument("--state", nargs="*", default=[], help="prepare: the arm's dev state (dev_logs.json, witnesses.json, *.ledger.json)")
    ap.add_argument("--salt", default="e2e1-dev-salt-0")
    ap.add_argument("--toolchain", default="/root/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64")
    ap.add_argument("--timeout", type=float, default=12 * 3600.0)
    ap.add_argument("--gate-worst-case-s", type=float, help="run: the gate lane's worst case per request (required)")
    ap.add_argument("--gate-timeout-s", type=float, help="run: the client wait, at least 2x the worst case (required)")
    ap.add_argument("--cap", type=int, help="run: the per-gap check cap of the prereg (required, no default)")
    ap.add_argument("--cand-cap", type=int, help="run: SYSTEM's CAND_CAP of the prereg (required, no default)")
    ap.add_argument("--m2-max-candidates", type=int, help="run: the M2 list cap of the prereg (required, no default)")
    ap.add_argument("extra", nargs="*", help="run: extra dev_run.py arguments after --")
    return ap


def main():
    a = parser().parse_args()
    if a.cmd == "prepare":
        prepare(a)
    elif a.cmd == "provision":
        provision(a)
    else:
        errs = run_args_errors(a) if a.cmd == "run" else []
        if errs:
            sys.exit("; ".join(errs))
        launch(a, a.cmd == "rehearse")


if __name__ == "__main__":
    main()
