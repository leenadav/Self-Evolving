#!/usr/bin/env python3
"""Which test suites a change touches, so a pull request runs only those (CI minutes are a fixed monthly quota on a
private repository). Pushes to main and the nightly run still run every suite; this tool only narrows a PR run.

A suite's home is the package directory that holds it: the first three parts of its directory
(research/<area>/<package>), or the whole directory when it is shorter. A suite depends on its home and on every
other package whose directory name appears as a word in the Python sources under its home (an import, a sys.path
insert, a path string): an over-approximation, so a dependency is never missed by being written unusually. A
package named like a standard-library module (research/theory/math) counts only where its path (theory/math)
appears, since `import math` names the standard library.

Any file under research/ci/, research/contracts/ or .github/ runs every suite, a document too (only a PREREG
.md or .sha256 there is treated as a document). Sources and configs (.py, .json, .toml) are scanned for names.
A change of only documents (every changed file is *.md or *.sha256, PREREG files included) runs just the suites
whose Python sources name a changed file (its basename, or the name without the suffix); the static job still
checks the pins and sidecars. Otherwise a change runs every suite (full) when any changed file:
  - is protected: a basename holding PREREG, or a path under research/experiments/, research/falsification/,
    research/contracts/, research/ci/ or .github/;
  - lies in a shared library: a package that the suites of at least SHARED other packages depend on;
  - lies under research/ but in no package (a file directly in research/ or research/<area>/).
Otherwise a suite runs when a changed file lies in its home or in a package it depends on. A change outside
research/ (a top-level README) runs no suite. Standard library only, Python 3.9 syntax.

Usage: affected.py --base REV [--head REV]   (prints the selected suite ids, or "full")
       affected.py --self-test
"""
import argparse
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROTECTED_PREFIXES = ("research/experiments/", "research/falsification/", "research/contracts/", "research/ci/",
                      ".github/")
SHARED = 2
# A package named like a standard-library module is a dependency only where its path (area/name) appears.
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"math", "random", "json", "re", "os", "io", "string", "types",
                                                         "test", "tests", "statistics", "array", "queue"}


SCAN_SUFFIXES = (".py", ".json", ".toml")
FULL_ANY = ("research/ci/", "research/contracts/", ".github/")


def scan_files(root):
    """Tracked .py, .json and .toml files under research/: the sources and configs a dependency is read from."""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", "research"], check=True,
                         stdout=subprocess.PIPE).stdout.decode()
    return sorted(f for f in out.split("\0") if f.endswith(SCAN_SUFFIXES) and "/__pycache__/" not in f)


def suite_dir(s):
    if s.get("kind") == "unittest":
        return posixpath.normpath(s.get("cwd") or ".")
    return posixpath.dirname(posixpath.normpath(s["path"]))


def package_of(path):
    """research/<area>/<package> for a path under research/, else None (a file in no package)."""
    parts = path.split("/")
    if len(parts) < 4 or parts[0] != "research":
        return None
    return "/".join(parts[:3])


def home(s):
    d = suite_dir(s)
    parts = d.split("/")
    return "/".join(parts[:3]) if len(parts) >= 3 else d


def packages(py_files):
    return sorted({p for p in (package_of(f) for f in py_files) if p})


def dependencies(suites, py_files, read):
    """{suite id: set of packages it depends on, its home included}. read(path) gives a file's text."""
    pkgs = packages(py_files)
    names = {}
    for p in pkgs:
        names.setdefault(posixpath.basename(p), []).append(p)
    text_by_home = {}
    out = {}
    for s in suites:
        h = home(s)
        if h not in text_by_home:
            src = "\n".join(read(f) for f in py_files if f.startswith(h + "/"))
            words = set(re.findall(r"[A-Za-z0-9_.-]+", src))
            words |= {w for x in list(words) for w in re.split(r"[.]", x)}
            dep = {h}
            for n, ps in names.items():
                if n in STDLIB:   # `import math` is not research/theory/math: only its path counts
                    dep.update(p for p in ps if p.split("/", 1)[1] in src)
                elif n in words:
                    dep.update(ps)
            text_by_home[h] = dep
        out[s["id"]] = text_by_home[h]
    return out


def shared_libraries(suites, deps):
    users = {}
    for s in suites:
        for p in deps[s["id"]]:
            if p != home(s):
                users.setdefault(p, set()).add(home(s))
    return {p for p, hs in users.items() if len(hs) >= SHARED}


def is_protected(path):
    return "PREREG" in posixpath.basename(path).upper() or path.startswith(PROTECTED_PREFIXES)


DOC_SUFFIXES = (".md", ".sha256")


def sources(suites, py_files, read):
    """{suite id: the Python source text under the suite's home}."""
    by_home, out = {}, {}
    for s in suites:
        h = home(s)
        if h not in by_home:
            by_home[h] = "\n".join(read(f) for f in py_files if f.startswith(h + "/"))
        out[s["id"]] = by_home[h]
    return out


def select(suites, changed, deps, srcs=None):
    """(full, reason, ids): full is True when every suite must run; ids are the selected suite ids otherwise.
    A change of only documents (*.md, *.sha256, PREREG files included) runs just the suites whose sources name a
    changed file (its basename, or its name without the suffix); the static job checks pins and sidecars."""
    for f in changed:   # CI, contracts and workflows: every file runs everything, documents too (CF, 30 Nov)
        if f.startswith(FULL_ANY) and not ("PREREG" in posixpath.basename(f).upper() and f.endswith(DOC_SUFFIXES)):
            return True, "CI, contract or workflow file %s" % f, [s["id"] for s in suites]
    if changed and all(f.endswith(DOC_SUFFIXES) for f in changed):
        names = set()
        for f in changed:
            b = posixpath.basename(f)
            names.update({b, posixpath.splitext(b)[0]})
            if b.endswith(".md.sha256"):
                names.add(b[: -len(".md.sha256")])
        names.discard("")
        pat = re.compile(r"(?<![A-Za-z0-9_])(%s)(?![A-Za-z0-9_])" % "|".join(re.escape(n) for n in sorted(names)))
        srcs = srcs or {}
        ids = [s["id"] for s in suites if pat.search(srcs.get(s["id"], ""))]
        return False, "documents only (%d files); %d suites name one" % (len(changed), len(ids)), ids
    shared = shared_libraries(suites, deps)
    for f in changed:
        if is_protected(f):
            return True, "protected path %s" % f, [s["id"] for s in suites]
        if f.startswith("research/"):
            p = package_of(f)
            if p is None:
                return True, "%s is in no package" % f, [s["id"] for s in suites]
            if p in shared:
                return True, "shared library %s (%s)" % (p, f), [s["id"] for s in suites]
    pk = {package_of(f) for f in changed if f.startswith("research/")}
    ids = [s["id"] for s in suites if deps[s["id"]] & pk]
    return False, "%d changed files in %d packages" % (len(changed), len(pk)), ids


def changed_files(root, base, head="HEAD"):
    out = subprocess.run(["git", "-C", str(root), "diff", "--name-only", "--no-renames", "%s...%s" % (base, head)],
                         check=True, stdout=subprocess.PIPE).stdout.decode()
    return [p for p in out.splitlines() if p]


def self_test():
    import run_suites as R
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        files = {
            "research/engineering/lib/core.py": "X = 1\n",
            "research/engineering/lib/tests/test_core.py": "import unittest\n",
            "research/engineering/app/app.py": "sys.path.insert(0, '../lib')\nimport core  # lib\n",
            "research/engineering/app/tests/test_app.py": "import unittest\n",
            "research/engineering/tool/tool.py": "from lib import core\nif '--self-test' in sys.argv: pass\n",
            "research/theory/alone/alone.py": "if '--self-test' in sys.argv: pass\n",
            "research/theory/libby/x.py": "if '--self-test' in sys.argv: pass  # libby2 libbyx: no whole-word match\n",
            "research/theory/math/m.py": "if '--self-test' in sys.argv: pass\n",
            "research/theory/user/u.py": "import math\nsys.path.insert(0, '../../theory/math')\nif '--self-test': pass\n",
            "research/theory/plain/p.py": "import math\nif '--self-test' in sys.argv: pass\n",
            "research/experiments/e/check.py": "SPEC = 'PREREG_E.md'\nif '--self-test' in sys.argv: pass\n",
            "research/theory/cfg/run.py": "if '--self-test' in sys.argv: pass\n",
            "research/theory/cfg/run.json": "{\"program_dir\": \"research/theory/alone\"}\n",
        }
        for f, t in files.items():
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(t)
        suites = [
            {"id": "lib", "kind": "unittest", "cwd": "research/engineering/lib", "start": "tests"},
            {"id": "app", "kind": "unittest", "cwd": "research/engineering/app", "start": "tests"},
            {"id": "tool", "kind": "selftest", "path": "research/engineering/tool/tool.py"},
            {"id": "alone", "kind": "selftest", "path": "research/theory/alone/alone.py"},
            {"id": "libby", "kind": "selftest", "path": "research/theory/libby/x.py"},
            {"id": "math", "kind": "selftest", "path": "research/theory/math/m.py"},
            {"id": "user", "kind": "selftest", "path": "research/theory/user/u.py"},
            {"id": "plain", "kind": "selftest", "path": "research/theory/plain/p.py"},
            {"id": "e", "kind": "selftest", "path": "research/experiments/e/check.py"},
            {"id": "cfg", "kind": "selftest", "path": "research/theory/cfg/run.py"},
        ]
        py = sorted(files)

        def read(f):
            return (root / f).read_text()

        deps = dependencies(suites, py, read)
        assert deps["app"] == {"research/engineering/app", "research/engineering/lib"}, deps["app"]
        assert deps["alone"] == {"research/theory/alone"}
        assert deps["libby"] == {"research/theory/libby"}, deps["libby"]
        assert "research/theory/math" in deps["user"] and "research/theory/math" not in deps["plain"]
        assert "research/theory/alone" in deps["cfg"], deps["cfg"]   # named only in a .json config
        assert select(suites, ["research/theory/alone/alone.py"], deps)[2] == ["alone", "cfg"]
        assert shared_libraries(suites, deps) == {"research/engineering/lib"}
        # each suite is selected by its own paths, and only by them (when the package is not shared)
        for s, f in (("app", "research/engineering/app/app.py"), ("tool", "research/engineering/tool/tool.py"),
                     ("alone", "research/theory/alone/alone.py"), ("libby", "research/theory/libby/data.json"),
                     ("plain", "research/theory/plain/p.py")):
            full, _, ids = select(suites, [f], deps)
            assert not full and ids == ([s, "cfg"] if s == "alone" else [s]), (s, ids)
        # CI, contracts and workflows: documents there run everything too, except a PREREG document
        for f in ("research/ci/README.md", "research/contracts/x/LOCK.sha256", ".github/notes.md"):
            assert select(suites, [f], deps, {})[0], f
        assert not select(suites, ["research/contracts/x/PREREG_C.md"], deps, {})[0]
        assert select(suites, ["research/theory/math/m.py"], deps)[2] == ["math", "user"]
        srcs = sources(suites, py, read)
        # documents only: just the suites that name a changed file, even under a protected path
        assert select(suites, ["research/experiments/e/PREREG_E.md"], deps, srcs) [:1] == (False,)
        assert select(suites, ["research/experiments/e/PREREG_E.md"], deps, srcs)[2] == ["e"]
        assert select(suites, ["research/experiments/e/PREREG_E.md.sha256"], deps, srcs)[2] == ["e"]
        assert select(suites, ["research/experiments/e/PREREG_E2.md"], deps, srcs)[2] == []   # whole name only
        assert select(suites, ["research/theory/notes.md", "README.md"], deps, srcs)[2] == []
        # code or data beside a document still decides by the rules below
        assert select(suites, ["research/experiments/e/PREREG_E.md", "research/experiments/e/check.py"], deps)[0]
        assert select(suites, ["research/experiments/e/PREREG_E.md", "research/experiments/e/cfg.json"], deps)[0]
        # a shared library, a protected path, a file in no package: full
        for f in ("research/engineering/lib/core.py", "research/experiments/e/run.py", "research/ci/suites.json",
                  ".github/workflows/ci.yml", "research/theory/alone/PREREG_X.json", "research/falsification/a/b.go",
                  "research/README.txt", "research/theory/data.csv"):
            full, why, ids = select(suites, [f], deps)
            assert full and len(ids) == len(suites), (f, why)
        # outside research/: nothing
        assert select(suites, ["README.md"], deps)[:1] == (False,) and select(suites, ["README.md"], deps)[2] == []
        assert select(suites, ["LICENSE"], deps) == (False, "1 changed files in 0 packages", [])
        assert select(suites, [], deps)[2] == []
    # every suite of the real registry is selected by a file in its own home
    reg = R.load(R.REGISTRY)
    all_suites = reg["suites"] + R.auto_suites(reg, ROOT)
    py = scan_files(ROOT)
    deps = dependencies(all_suites, py, lambda f: (ROOT / f).read_text("utf-8", "replace"))
    shared = shared_libraries(all_suites, deps)
    for s in all_suites:
        h = home(s)
        own = next((f for f in py if f.startswith(h + "/")), None)
        assert own is not None, s["id"]
        full, why, ids = select(all_suites, [own], deps)
        assert full or s["id"] in ids, (s["id"], own, why)
        assert full == (h in shared or is_protected(own) or own.startswith(FULL_ANY) or package_of(own) is None), \
            (s["id"], why)
    print("affected self-test: ok (%d suites, %d shared libraries)" % (len(all_suites), len(shared)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(HERE))
    if a.self_test:
        return self_test()
    if not a.base:
        ap.error("give --base or --self-test")
    import run_suites as R
    reg = R.load(R.REGISTRY)
    suites = reg["suites"] + R.auto_suites(reg, ROOT)
    deps = dependencies(suites, scan_files(ROOT), lambda f: (ROOT / f).read_text("utf-8", "replace"))
    srcs = sources(suites, scan_files(ROOT), lambda f: (ROOT / f).read_text("utf-8", "replace"))
    full, why, ids = select(suites, changed_files(ROOT, a.base, a.head), deps, srcs)
    print("full (%s)" % why if full else "\n".join(ids) or "(no suite)")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
