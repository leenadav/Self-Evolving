"""Run by hand (needs the project files): lsk_hook's copies of closed_slots (gt_lock.py 67e675e3) and _rng/hull_atom
(hull.py 4b619763) are verbatim, function by function (ast source segments compared after the file sha check)."""
import ast
import hashlib
import inspect
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lsk_hook as H  # noqa: E402

PF = "/mnt/project-files/edv0"
PINS = ((PF + "/synth_b/gt_lock1/code/gt_lock.py", "67e675e3", ("closed_slots",)),
        (PF + "/structure/tlv_nest1/code/hull.py", "4b619763", ("_rng", "hull_atom")))


def segments(path):
    src = open(path).read()
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}


for path, pin, names in PINS:
    assert hashlib.sha256(open(path, "rb").read()).hexdigest().startswith(pin), path
    seg = segments(path)
    for n in names:
        assert seg[n] == inspect.getsource(getattr(H, n)).rstrip("\n"), n
print("verbatim ok")
