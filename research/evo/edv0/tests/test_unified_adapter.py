"""Rev 1.4 U5 and rev 1.2 point 2: an allowed-import test for adapters, and the narrowness checks for the core. python3 -B tests/test_unified_adapter.py
An adapter holds item reading, checker calls, copy makers and rule-kind definitions as pure functions. It may import only the modules below, and use
only the listed attributes of the restricted ones. Names that parse a field or run code (zipfile, tarfile, wave, mimetypes, email, importlib, exec, eval,
compile, __import__) are refused. A learner or core module may never be imported by an adapter."""
import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

# module -> None (whole module allowed) or the set of attributes that may be used
ALLOWED_IMPORTS = {
    "hashlib": {"sha256"},
    "os": {"environ"},
    "resource": {"setrlimit", "RLIMIT_AS"},
    "subprocess": {"Popen", "PIPE", "DEVNULL"},
    "zlib": {"crc32", "adler32"},
}
ALLOWED_FROM = {"core.questions": {"Checker", "SilentChecker"}, "adapter.format.menu": {"build_menu", "ablated_menu"}, "adapter.format.adapter": {"FormatAdapter", "mutate", "test_set", "read_item", "ParserOracle"}}
REFUSED_NAMES = {"exec", "eval", "compile", "__import__", "importlib", "zipfile", "tarfile", "wave", "mimetypes", "email", "plistlib", "gzip", "lzma", "bz2", "json", "pickle", "struct", "sklearn", "numpy"}
LEARNING_WORDS = ("def fit", "def guess", "def propose", "def learn", "def prune", "sklearn")


UNIFIED_FIELDS = ("format",)   # adapters built for the unified engine. adapter/protocol predates it: it joins this list in step 2, with its own allowlist review


def adapter_files():
    out = []
    for d, _, fs in os.walk(os.path.join(ROOT, "adapter")):
        if os.path.basename(d) not in UNIFIED_FIELDS:
            continue
        out += [os.path.join(d, f) for f in fs if f.endswith(".py") and f != "__init__.py"]
    return sorted(out)


def check_file(path):
    src = open(path).read(); tree = ast.parse(src); problems = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    problems.append("import %s" % a.name)
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if mod not in ALLOWED_FROM:
                problems.append("from %s import ..." % mod)
            else:
                for a in n.names:
                    if a.name not in ALLOWED_FROM[mod]:
                        problems.append("from %s import %s" % (mod, a.name))
        elif isinstance(n, ast.Name) and n.id in REFUSED_NAMES:
            problems.append("name %s" % n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ALLOWED_IMPORTS and ALLOWED_IMPORTS[n.value.id] is not None:
            if n.attr not in ALLOWED_IMPORTS[n.value.id]:
                problems.append("attribute %s.%s" % (n.value.id, n.attr))
    for w in LEARNING_WORDS:
        if w in src:
            problems.append("learning code: %r" % w)
    return problems


def test_adapters_import_only_the_allowlist():
    files = adapter_files(); assert files, "no adapter files found"
    for f in files:
        p = check_file(f); assert not p, (os.path.relpath(f, ROOT), p)


def test_the_check_catches_a_bad_adapter():
    import tempfile
    for bad in ("import zipfile\n", "import importlib\n", "from learners.composition.byte_rules import ByteRuleLearner\n", "x = eval('1')\n", "import os\nos.system('x')\n", "def fit(self):\n    pass\n"):
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as t:
            t.write(bad)
        try:
            assert check_file(t.name), "not caught: %r" % bad
        finally:
            os.unlink(t.name)


def test_core_modules_have_no_field_knowledge():
    banned_mod = {"adapter", "learners", "zlib", "struct", "subprocess", "resource", "numpy", "sklearn", "PIL"}
    banned_name = ("byte", "mutate", "oracle", "parser", "format", "fold", "chain", "crc")
    for f in ("questions.py", "contradict.py", "scoring.py", "learners.py", "engine.py"):
        tree = ast.parse(open(os.path.join(ROOT, "core", f)).read())
        for n in ast.walk(tree):
            mods = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else [(n.module or "").split(".")[0]] if isinstance(n, ast.ImportFrom) else []
            assert not set(mods) & banned_mod, (f, mods)
            names = [n.id] if isinstance(n, ast.Name) else [n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else [n.attr] if isinstance(n, ast.Attribute) else []
            for nm in names:
                assert not any(w in nm.lower() for w in banned_name), (f, nm)


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_"):
            v(); n += 1; print("ok", k)
    print("%d tests ok" % n)
