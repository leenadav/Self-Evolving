"""Arm driver for decisive runs (template, unpinned): M1 then M2 for one arm, LLM off, inside the harness jail.

  python3 -I -B {program}/decisive_template/run_arm.py ARM REFERENCE_ARM

ARM is A0, A2, A2-P or A2-L (A1 is refused: no A1 system exists yet). The program tree is research/engineering copied
through program_include, so m1_pipeline, a2_m1, m2_pipeline and m2_a2 are the include-filtered siblings of this file
(never the raw directories with their tests/ and practice/). Environment from the harness: ARM_INTERFACE (the
interface manifest), ARM_OUT, ARM_SEED, ARM_SYSTEM_ID. M1 writes ARM_OUT/m1, M2 writes ARM_OUT/m2."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARMS = {
    "A0": ("m1_pipeline/m1.py", [], "m2_pipeline/m2.py"),
    "A2": ("a2_m1/a2.py", [], "m2_a2/a2.py"),
    "A2-P": ("a2_m1/a2.py", ["--placebo", "P"], "m2_a2/a2.py"),
    "A2-L": ("a2_m1/a2.py", ["--placebo", "L"], "m2_a2/a2.py"),
}


def commands(arm, ref, iface, out, seed, system_id, workers):
    if arm not in ARMS:
        raise SystemExit("unknown or unbuilt arm %r (A1 has no system yet)" % arm)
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
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
