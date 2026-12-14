#!/usr/bin/env python3
"""FREEZE-RECORD (record only): the file rows a SYSTEM freeze record needs, computed from one git revision.

Not a gate and not on any run path. It writes text a reviewer checks; it decides nothing.

  python3 -B freeze_record.py closure --rev REV [--prev FREEZE_SHAS.txt] [--extra PATH ...]
      Import closure of research/evo/edv0/run/dev_run.py at REV, plus the scripts its modules start as subprocesses, one
      row per file: "<sha256 of git show REV:path> <path>[ (subprocess)][ CHANGED|NEW]", in the format of the earlier
      freeze_<head>_shas.txt records. With --prev, CHANGED / NEW mark a difference from that record, and every path of the
      previous record that is no longer in the closure is listed in a trailing "# DROPPED" line.
  python3 -B freeze_record.py trees --rev REV
      git tree ids of the trees a freeze names (edv0, arms, research/engineering, the gate) at REV.
  python3 -B freeze_record.py flags --rev REV [--prev REV]
      Every option of run/dev_run.py at REV, read from the source (ast, nothing is run): its default, action, choices and
      whether it is OPT-IN (a store_true flag, a default of None, 0, "off" or "none"). With --prev, NEW marks an option that
      the previous revision does not have. Exit 1 when a NEW option is not opt-in (a reviewer must then look at it: a new
      default-on behaviour moves every run).

How the closure is found: the tree at REV is extracted with git archive into a temporary directory, and a separate
`python3 -I -B` process loads run/dev_run.py from it under a module name other than __main__ (so main() does not run) and
prints every loaded module whose file lies in the extracted tree. "<name>.json" literals that name a file next to a loaded
module are rows too (data, e.g. pins.json). Every other .py file of the edv0 tree that the import did not load is listed in
a "# NOT LOADED" line (flag-gated lazy imports). Subprocess scripts are the string literals "<name>.py" in
those modules that resolve to a file in the module's own directory or in research/engineering/<pipeline>/; anything else
(a launcher, a Go helper directory) must be given with --extra. Limits, stated: a module imported only lazily inside a
function that the import does not run is NOT in the closure (the arms' check_setup records the closure at the END of a
run for that reason: compare with it); a subprocess named by a computed string is not found.
Python 3.9, standard library only."""
import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
EDV0 = "research/evo/edv0"
DEV_RUN = EDV0 + "/run/dev_run.py"
TREES = (("edv0", EDV0), ("arms", "research/baselines/agent_authored/e2e1_arms"),
         ("engineering", "research/engineering"), ("gate", "research/evo/gate"))
OFF_DEFAULTS = (None, 0, False, "off", "none")
PY_LITERAL = re.compile(r"""["']([A-Za-z0-9_]+\.py)["']""")
DATA_LITERAL = re.compile(r"""["']([A-Za-z0-9_]+\.json)["']""")   # a data file the module opens next to itself (pins.json)
LOADER = r'''
import importlib.util, json, os, sys
root, script = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("freeze_record_dev_run", script)
mod = importlib.util.module_from_spec(spec)
sys.modules["freeze_record_dev_run"] = mod
spec.loader.exec_module(mod)
out = []
for name, m in sorted(sys.modules.items()):
    f = getattr(m, "__file__", None)
    if f and os.path.isfile(f) and os.path.realpath(f).startswith(root + os.sep):
        out.append(os.path.relpath(os.path.realpath(f), root))
print(json.dumps(sorted(set(out))))
'''


def git(*args, repo=REPO):
    return subprocess.run(("git", "-C", repo) + args, check=True, capture_output=True).stdout


def show(rev, path, repo=REPO):
    return git("show", "%s:%s" % (rev, path), repo=repo)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def extract(rev, dest, repo=REPO):
    """git archive REV research/ into DEST; returns DEST's realpath."""
    with tempfile.TemporaryFile() as fh:
        fh.write(git("archive", "--format=tar", rev, "research", repo=repo))
        fh.seek(0)
        with tarfile.open(fileobj=fh) as t:
            for m in t.getmembers():
                if m.name.startswith("/") or ".." in m.name.split("/") or not (m.isfile() or m.isdir()):
                    continue   # only plain files and directories from our own tree; nothing outside DEST
                t.extract(m, dest)
    return os.path.realpath(dest)


def import_closure(root):
    """Paths (relative to ROOT) of every module file the import of run/dev_run.py loads from ROOT."""
    r = subprocess.run([sys.executable, "-I", "-B", "-c", LOADER, root, os.path.join(root, DEV_RUN)],
                       capture_output=True, text=True, cwd=root)
    if r.returncode:
        raise SystemExit("loading %s failed:\n%s" % (DEV_RUN, r.stderr[-4000:]))
    return json.loads(r.stdout.strip().splitlines()[-1])


def data_files(root, modules):
    """Data files named as "<name>.json" literals in MODULES that exist next to the module (e.g. the adapter's pins.json)."""
    found = set()
    for rel in modules:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
            for n in set(DATA_LITERAL.findall(f.read())):
                h = os.path.join(os.path.dirname(rel), n)
                if os.path.isfile(os.path.join(root, h)):
                    found.add(h)
    return sorted(found)


def unloaded_tree_modules(root, modules):
    """.py files of the edv0 tree (outside tests/ and study/) that the import did NOT load: lazy imports behind a flag,
    or unused files. Listed so a reviewer sees them; a module on a counted path must be in the closure or in --extra."""
    out = []
    base = os.path.join(root, EDV0)
    for dp, dns, fns in os.walk(base):
        dns[:] = sorted(d for d in dns if d not in ("tests", "study", "__pycache__"))
        for n in sorted(fns):
            rel = os.path.relpath(os.path.join(dp, n), root)
            if n.endswith(".py") and rel not in modules:
                out.append(rel)
    return sorted(out)


def subprocess_scripts(root, modules):
    """Scripts named as "<name>.py" literals in MODULES that exist next to the module or in research/engineering/*/."""
    found = set()
    eng = os.path.join(root, "research", "engineering")
    pipes = sorted(d for d in os.listdir(eng) if os.path.isdir(os.path.join(eng, d))) if os.path.isdir(eng) else []
    for rel in modules:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
            names = set(PY_LITERAL.findall(f.read()))
        for n in sorted(names):
            hits = [os.path.join(os.path.dirname(rel), n)] + ["research/engineering/%s/%s" % (p, n) for p in pipes]
            for h in hits:
                if os.path.isfile(os.path.join(root, h)) and h not in modules:
                    found.add(h)
    return sorted(found)


def read_prev(path):
    rows = {}
    for line in open(path):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2 and re.fullmatch(r"[0-9a-f]{64}", parts[0]):
            rows[parts[1]] = parts[0]
    return rows


def closure_rows(rev, extra=(), prev=None, repo=REPO):
    with tempfile.TemporaryDirectory() as td:
        root = extract(rev, td, repo=repo)
        mods = import_closure(root)
        subs = subprocess_scripts(root, mods)
        data = [d for d in data_files(root, mods) if d not in mods and d not in subs]
        unloaded = [u for u in unloaded_tree_modules(root, mods) if u not in subs and u not in extra]
    rows = []
    for p in mods + data + subs + sorted(set(extra) - set(mods) - set(subs) - set(data)):
        h = sha(show(rev, p, repo=repo))
        tag = " (subprocess)" if p in subs else (" (data)" if p in data else (" (extra)" if p not in mods else ""))
        mark = ""
        if prev is not None:
            mark = "" if prev.get(p) == h else (" CHANGED" if p in prev else " NEW")
        rows.append((h, p, tag, mark))
    dropped = sorted(set(prev or {}) - {r[1] for r in rows})
    return rows, dropped, unloaded


def cmd_closure(a):
    full = git("rev-parse", a.rev).decode().strip()
    prev = read_prev(a.prev) if a.prev else None
    rows, dropped, unloaded = closure_rows(full, a.extra, prev)
    print("# SYSTEM freeze rows at %s (git %s): import closure of %s + subprocess scripts%s; sha256 of git show %s:path; "
          "edv0 tree %s. Generated by research/edv0/tools/freeze_record.py (record only; the CF recomputes)."
          % (a.rev, full, DEV_RUN, " + --extra" if a.extra else "", full, git("rev-parse", "%s:%s" % (full, EDV0)).decode().strip()))
    if a.prev:
        print("# CHANGED / NEW versus %s (sha256 %s)" % (a.prev, sha(open(a.prev, "rb").read())))
    for h, p, tag, mark in rows:
        print("%s %s%s%s" % (h, p, tag, mark))
    if prev is not None:
        print("# DROPPED (in the previous record, not in this closure): %s" % (", ".join(dropped) or "none"))
    print("# NOT LOADED by the import (lazy behind a flag, or unused; a module on a counted path must be added with --extra): %s"
          % (", ".join(unloaded) or "none"))
    print("# rows %d (modules %d, data %d, subprocess %d, extra %d)" % (len(rows), sum(1 for r in rows if not r[2]),
          sum(1 for r in rows if r[2] == " (data)"), sum(1 for r in rows if r[2] == " (subprocess)"),
          sum(1 for r in rows if r[2] == " (extra)")))


def trees(rev, repo=REPO):
    out = {}
    for name, path in TREES:
        try:
            out[name] = {"path": path, "tree": git("rev-parse", "%s:%s" % (rev, path), repo=repo).decode().strip()}
        except subprocess.CalledProcessError:
            out[name] = {"path": path, "tree": None}
    return out


def _literal(node):
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError):
        return "<expr: %s>" % ast.dump(node)[:80]


def parse_flags(src):
    """Every add_argument(...) call in SRC: {option: {default, action, choices, required, type, opt_in}}."""
    out = {}
    for node in ast.walk(ast.parse(src)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"):
            continue
        names = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        opts = [n for n in names if n.startswith("--")] or names
        if not opts:
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        action = _literal(kw["action"]) if "action" in kw else None
        default = _literal(kw["default"]) if "default" in kw else (False if action == "store_true" else
                                                                  ([] if action == "append" else None))
        required = bool(_literal(kw["required"])) if "required" in kw else not opts[0].startswith("--")
        info = {"default": default, "action": action, "required": required,
                "choices": _literal(kw["choices"]) if "choices" in kw else None,
                "type": kw["type"].id if isinstance(kw.get("type"), ast.Name) else None}
        info["opt_in"] = (not required) and (action == "store_true" or default in OFF_DEFAULTS or default == [])
        out[opts[0]] = info
    return out


def cmd_flags(a):
    cur = parse_flags(show(a.rev, DEV_RUN).decode())
    prev = parse_flags(show(a.prev, DEV_RUN).decode()) if a.prev else None
    bad = []
    rows = []
    for opt, info in sorted(cur.items()):
        new = prev is not None and opt not in prev
        changed = prev is not None and not new and prev[opt]["default"] != info["default"]
        if (new and not info["opt_in"] and not info["required"]) or changed:
            bad.append(opt)
        rows.append(dict(info, option=opt, new=new, default_changed=changed))
    res = {"rev": git("rev-parse", a.rev).decode().strip(), "prev": git("rev-parse", a.prev).decode().strip() if a.prev else None,
           "n_options": len(rows), "opt_in": sorted(r["option"] for r in rows if r["opt_in"]),
           "required": sorted(r["option"] for r in rows if r["required"]),
           "default_on_or_valued": {r["option"]: r["default"] for r in rows if not r["opt_in"] and not r["required"]},
           "new": sorted(r["option"] for r in rows if r["new"]),
           "removed": sorted(set(prev) - set(cur)) if prev is not None else None,
           "needs_review": bad, "options": rows}
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    return 1 if bad else 0


def self_test():
    src = ("import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--work', required=True)\n"
           "ap.add_argument('--x', action='store_true')\nap.add_argument('--mode', choices=['off', 'a'], default='off')\n"
           "ap.add_argument('--n', type=int, default=None)\nap.add_argument('--on', default='add')\n"
           "ap.add_argument('--k', action='append', default=[])\n")
    f = parse_flags(src)
    assert f["--work"]["required"] and not f["--work"]["opt_in"], f["--work"]
    assert f["--x"]["opt_in"] and f["--x"]["default"] is False
    assert f["--mode"]["opt_in"] and f["--mode"]["choices"] == ["off", "a"]
    assert f["--n"]["opt_in"] and f["--n"]["type"] == "int"
    assert not f["--on"]["opt_in"] and f["--on"]["default"] == "add"
    assert f["--k"]["opt_in"]
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write("# header\n" + "a" * 64 + " research/x.py\n" + "b" * 64 + " research/y.py (subprocess)\nnot a row\n")
    try:
        assert read_prev(fh.name) == {"research/x.py": "a" * 64, "research/y.py": "b" * 64}
    finally:
        os.unlink(fh.name)
    assert PY_LITERAL.findall('x = "m1.py"; y = \'lo_up.py\'; z = "a.pyc"') == ["m1.py", "lo_up.py"]
    assert DATA_LITERAL.findall('open(os.path.join(HERE, "pins.json"))') == ["pins.json"]
    print("freeze_record self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("closure")
    c.add_argument("--rev", required=True)
    c.add_argument("--prev", help="an earlier freeze_<head>_shas.txt record")
    c.add_argument("--extra", action="append", default=[], help="a repository path to add as a row (launcher, helper)")
    t = sub.add_parser("trees")
    t.add_argument("--rev", required=True)
    f = sub.add_parser("flags")
    f.add_argument("--rev", required=True)
    f.add_argument("--prev")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.cmd == "closure":
        cmd_closure(a)
        return 0
    if a.cmd == "trees":
        print(json.dumps({"rev": git("rev-parse", a.rev).decode().strip(), "trees": trees(a.rev)}, indent=1, sort_keys=True))
        return 0
    if a.cmd == "flags":
        return cmd_flags(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
