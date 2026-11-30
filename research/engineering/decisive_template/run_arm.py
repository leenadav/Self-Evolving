"""Arm driver for decisive runs (template, unpinned): M1 then M2 for one arm, LLM off, inside the harness jail.

  python3 -I -B {program}/decisive_template/run_arm.py ARM REFERENCE_ARM

ARM is A0, A1, A2, A2-P or A2-L. A1 is A0's M1 followed by m2_a1 (A0 M2 plus the fixed repair-template spaces). The program tree is research/engineering copied
through program_include, so m1_pipeline, a2_m1, m2_pipeline, m2_a1 and m2_a2 are the include-filtered siblings of this file
(never the raw directories with their tests/ and practice/). Environment from the harness: ARM_INTERFACE (the
interface manifest), ARM_OUT, ARM_SEED, ARM_SYSTEM_ID. M1 writes ARM_OUT/m1, M2 writes ARM_OUT/m2."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import hashlib
import json

FROZEN = {  # run.pipeline_sha256 each arm's M1 report and M2 spaces must carry (PI, contract falsifier's point 7)
    "A0": ("4d17b18bdc530ab831d34cb318c301962c8fe8c2f5b75a62b12059681ff4585d",
           "62abaf5f0103e1f6735df526b2be9caf030fc87d2195bc77b32f199b306a2ddc"),
    "A1": ("4d17b18bdc530ab831d34cb318c301962c8fe8c2f5b75a62b12059681ff4585d",
           "8246c7f9359051f1e60c7ad1c8359299f34af999bf0dbe4750956f787c905728"),
    "A2": ("703c685b426303e82d9cfde849c276cfe00d760ebdcb8789f8cd40832e06a8c1",
           "2c8ae3cfe7d1ad9a6e42a0f0d52c0047a5ce0956c5565fe231e14a524a91cd0d"),
}
FROZEN["A2-P"] = FROZEN["A2-L"] = FROZEN["A2"]
ARMS = {
    "A0": ("m1_pipeline/m1.py", [], "m2_pipeline/m2.py"),
    "A1": ("m1_pipeline/m1.py", [], "m2_a1/a1.py"),
    "A2": ("a2_m1/a2.py", [], "m2_a2/a2.py"),
    "A2-P": ("a2_m1/a2.py", ["--placebo", "P"], "m2_a2/a2.py"),
    "A2-L": ("a2_m1/a2.py", ["--placebo", "L"], "m2_a2/a2.py"),
}


def commands(arm, ref, iface, out, seed, system_id, workers):
    if arm not in ARMS:
        raise SystemExit("unknown arm %r" % arm)
    m1, extra, m2 = ARMS[arm]
    py = [sys.executable, "-I", "-B"]
    common = ["--interface", iface, "--run-id", "%s-s%s" % (system_id, seed), "--arm", ref, "--seed", str(seed)]
    script = os.path.join(ROOT, m1)
    if m1.startswith("a2_m1/"):
        # a2_m1/a2.py imports its siblings without adding its own directory to sys.path, and -I leaves the script's
        # directory off sys.path, so it is started through runpy with that directory (inside the jailed copy) first
        shim = ("import runpy, sys; d = %r; sys.path.insert(0, d); sys.argv = [%r] + sys.argv[1:]; "
                "runpy.run_path(%r, run_name='__main__')" % (os.path.dirname(script), script, script))
        c1 = py + ["-c", shim] + common + ["--out", os.path.join(out, "m1"), "--system-id", system_id] + extra
    else:
        c1 = py + [script] + common + ["--out", os.path.join(out, "m1"), "--system-id", system_id] + extra
    c2 = py + [os.path.join(ROOT, m2)] + common + ["--m1-report", os.path.join(out, "m1", "report.json"),
                                                  "--out", os.path.join(out, "m2"), "--system-id", system_id,
                                                  "--workers", str(workers)]
    return [c1, c2]


def check_record(arm, out):
    """The frozen hashes the arm actually ran with, read from its own outputs, plus this driver's own sha256.
    Returns (record, problems)."""
    m1_want, m2_want = FROZEN[arm]
    rec = {"arm": arm, "driver_sha256": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(),
           "m1_expected": m1_want, "m2_expected": m2_want, "m1": None, "m2": []}
    problems = []
    try:
        rec["m1"] = (json.load(open(os.path.join(out, "m1", "report.json"))).get("run") or {}).get("pipeline_sha256")
    except (OSError, ValueError):
        pass
    if rec["m1"] != m1_want:
        problems.append("M1 pipeline_sha256 %s != frozen %s" % (rec["m1"], m1_want))
    sp = os.path.join(out, "m2", "spaces")
    for fn in sorted(os.listdir(sp)) if os.path.isdir(sp) else []:
        if fn.endswith(".json"):
            try:
                h = (json.load(open(os.path.join(sp, fn))).get("run") or {}).get("pipeline_sha256")
            except (OSError, ValueError):
                h = None
            rec["m2"].append([fn, h])
            if h != m2_want:
                problems.append("M2 %s pipeline_sha256 %s != frozen %s" % (fn, h, m2_want))
    rec["problems"] = problems
    return rec, problems


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    arm, ref = argv[1], argv[2]
    env = os.environ
    for c in commands(arm, ref, env["ARM_INTERFACE"], env["ARM_OUT"], env.get("ARM_SEED", "0"),
                      env.get("ARM_SYSTEM_ID", arm), os.cpu_count() or 2):
        r = subprocess.run(c)
        if r.returncode:
            return r.returncode
    rec, problems = check_record(arm, env["ARM_OUT"])
    with open(os.path.join(env["ARM_OUT"], "driver_check.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    return 3 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
