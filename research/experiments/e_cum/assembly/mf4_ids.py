#!/usr/bin/env python3
"""MF4 id values of a taskgen/1 task, for PREREG_E_CUM MF4 and the primset clarification section 2 (dated addendum). Python 3.9, standard library only.
ids(task_dir) -> a set of strings, exactly these, from the pool files only:
  eng:<sha256 of engine.py bytes>                           engine hash
  hid:<sha256 of probes_holdout.jsonl bytes>                hidden-set id
  site:<sha256 of "rule|tag|edit" (utf-8)>   one per entry of claims.json planted_sites   site ids (the generator's own site identity is the triple)
  gap:<sha256 of the diff BODY of engine.py -> oracle.py: the lines of difflib.unified_diff(n=0, splitlines(keepends=True)) that start with "+" or "-"
       and are not the "---"/"+++" file lines; no "@@" header (it carries line numbers), utf-8>   gap id
Nothing else is read. Two tasks that share any one of these strings are one unit (primset.assemble)."""
import difflib, hashlib, json, os, sys

def _h(b): return hashlib.sha256(b).hexdigest()

def ids(task_dir):
    e = open(os.path.join(task_dir, "engine.py"), "rb").read(); o = open(os.path.join(task_dir, "oracle.py"), "rb").read()
    hold = open(os.path.join(task_dir, "probes_holdout.jsonl"), "rb").read()
    sites = json.load(open(os.path.join(task_dir, "claims.json")))["planted_sites"]
    diff = "".join(l for l in difflib.unified_diff(e.decode().splitlines(True), o.decode().splitlines(True), n=0)
                   if l[:1] in "+-" and not l.startswith(("---", "+++")))
    out = {"eng:" + _h(e), "hid:" + _h(hold), "gap:" + _h(diff.encode())}
    out |= {"site:" + _h(("%s|%s|%s" % (s["rule"], s["tag"], s["edit"])).encode()) for s in sites}
    return out

def self_test():
    import tempfile
    d = tempfile.mkdtemp()
    for n, c in (("engine.py", "a\nb\n"), ("oracle.py", "a\nc\n"), ("probes_holdout.jsonl", "{}\n")): open(os.path.join(d, n), "w").write(c)
    json.dump({"planted_sites": [{"rule": "r", "tag": "t", "edit": "e"}, {"rule": "r2", "tag": "t", "edit": "e"}]}, open(os.path.join(d, "claims.json"), "w"))
    a = ids(d); assert len(a) == 5 and ids(d) == a and sum(1 for x in a if x.startswith("site:")) == 2
    open(os.path.join(d, "oracle.py"), "w").write("a\nd\n"); b = ids(d); assert b != a and {x for x in a if x.startswith(("eng:", "hid:", "site:"))} <= b
    # the same edit at a different position gets the same gap id
    open(os.path.join(d, "engine.py"), "w").write("a\nb\n"); open(os.path.join(d, "oracle.py"), "w").write("a\nc\n"); g1 = {x for x in ids(d) if x.startswith("gap:")}
    open(os.path.join(d, "engine.py"), "w").write("z\nz\na\nb\n"); open(os.path.join(d, "oracle.py"), "w").write("z\nz\na\nc\n"); g2 = {x for x in ids(d) if x.startswith("gap:")}
    assert g1 == g2
    print("mf4_ids self-test ok")

if __name__ == "__main__":
    if "--self-test" in sys.argv: self_test()
    else: print(sorted(ids(sys.argv[1])))
