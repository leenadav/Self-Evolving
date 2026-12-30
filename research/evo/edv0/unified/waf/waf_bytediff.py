"""Byte-diff of the WAF loop plug-in against the old scripts (UNI-WAF). python3 -B unified/waf/waf_bytediff.py NEWHOST_DIR
The plug-in (learners/waf/plugin.py) must hold top(), fit() and job() byte-for-byte as newhost/waf10/run.py (12b82309), the run the WAF
replay names. Their diffs against waf8/run.py (c0cdc9df) and waf12/run.py (e2d891e1) are printed in full: the loop is the same learner in all
three; the differences are listed so a reader can see they are docstrings, seed-tag strings and waf12's own job signature.
Exit 0 only if the plug-in equals waf10 on all three functions and the old files have their recorded sha256."""
import ast
import difflib
import hashlib
import os
import sys

FUNCS = ("top", "fit", "job")
OLD = {"waf8": "c0cdc9df", "waf10": "12b82309", "waf12": "e2d891e1"}
HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(HERE, "..", "..", "learners", "waf", "plugin.py"))


def segments(path):
    src = open(path, encoding="utf-8").read()
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in FUNCS}


def main(newhost):
    ok = True
    plug = segments(PLUGIN)
    print("plug-in", os.path.normpath(PLUGIN), hashlib.sha256(open(PLUGIN, "rb").read()).hexdigest()[:8])
    for name, want in OLD.items():
        path = os.path.join(newhost, name, "run.py")
        got = hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
        print("\n=== %s/run.py sha256 %s (recorded %s)%s" % (name, got, want, "" if got == want else "  MISMATCH"))
        ok &= got == want
        old = segments(path)
        for f in FUNCS:
            a, b = old.get(f, ""), plug.get(f, "")
            same = a == b
            print("--- %s(): %s (old %s, plug-in %s)" % (f, "IDENTICAL" if same else "differs", hashlib.sha256(a.encode()).hexdigest()[:8], hashlib.sha256(b.encode()).hexdigest()[:8]))
            if not same:
                sys.stdout.writelines(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "%s/run.py:%s" % (name, f), "plugin.py:%s" % f, n=0))
                print()
            if name == "waf10":
                ok &= same
    print("\nRESULT:", "plug-in == waf10 on top, fit, job" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/newhost"))
