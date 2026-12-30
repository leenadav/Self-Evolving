"""Rev 1.4 U5 and rev 1.2 point 2: an allowed-import test for adapters, and the narrowness checks for the core. python3 -B tests/test_unified_adapter.py
An adapter holds item reading, checker calls, copy makers and rule-kind definitions as pure functions. It may import only the modules below, and use
only the listed attributes of the restricted ones. Names that parse a field or run code (zipfile, tarfile, wave, mimetypes, email, importlib, exec, eval,
compile, __import__) are refused. A learner or core module may never be imported by an adapter."""
import ast
import os
import unittest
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
ALLOWED_FROM = {"core.questions": {"Checker", "SilentChecker"}, "adapter.waf.adapter": {"WafAdapter", "CheckerProcess", "read_item", "records", "value_text", "CONTROLS"}, "adapter.format.menu": {"build_menu", "ablated_menu"}, "adapter.format.config": {"CONTRADICTION"},
                "adapter.format.adapter": {"FormatAdapter", "mutate", "test_set", "read_item", "ParserOracle"}}
REFUSED_NAMES = {"exec", "eval", "compile", "__import__", "importlib", "zipfile", "tarfile", "wave", "mimetypes", "email", "plistlib", "gzip", "lzma", "bz2", "json", "pickle", "struct", "sklearn", "numpy",
                 "getattr", "setattr", "delattr", "globals", "locals", "vars", "__builtins__", "__dict__", "__class__", "__subclasses__"}
LEARNING_WORDS = ("search", "fit", "score", "threshold", "retry", "learn", "guess", "propose", "prune", "tune")   # no function in an adapter may have one of these in its name
OPEN_ONLY_IN = "read_item"    # the one place an adapter opens a file: an item, mode 'rb'. The checker binary is started with subprocess.Popen, never opened


# Per-field additions, each declared SUPPLIED in the field's declaration and read by the CF (UNI-WAF, 29 Dec): the WAF field's items are
# JSON-lines records with base64 values, so its adapter's segmentation (U3, SUPPLIED) needs json.loads/dumps and base64.b64decode.
FIELD_EXTRA = {"waf": {"json": {"loads", "dumps"}, "base64": {"b64decode"}},
               "filetype_uni": {"json": {"loads"}}}   # UNI-FT: the sample's rows.json (SUPPLIED reading, U3)

UNIFIED_FIELDS = ("format", "waf", "filetype_uni")   # adapters built for the unified engine. adapter/protocol predates it: it joins this list in step 2, with its own allowlist review


def adapter_files():
    out = []
    for d, _, fs in os.walk(os.path.join(ROOT, "adapter")):
        if os.path.basename(d) not in UNIFIED_FIELDS:
            continue
        out += [os.path.join(d, f) for f in fs if f.endswith(".py")]
    return sorted(out)


def check_file(path, field=None):
    extra = FIELD_EXTRA.get(field, {})
    allowed = dict(ALLOWED_IMPORTS, **extra); refused = REFUSED_NAMES - set(extra)
    src = open(path).read(); tree = ast.parse(src); problems = []
    parents = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parents[c] = n
    def enclosing(n):
        while n in parents:
            n = parents[n]
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return n.name
        return None
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for w in LEARNING_WORDS:
                if w in n.name.lower():
                    problems.append("name %s contains %r" % (n.name, w))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
            mode = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else None
            if enclosing(n) != OPEN_ONLY_IN or mode != "rb":
                problems.append("open() outside %s or not mode 'rb'" % OPEN_ONLY_IN)
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in allowed:
                    problems.append("import %s" % a.name)
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if mod not in ALLOWED_FROM:
                problems.append("from %s import ..." % mod)
            else:
                for a in n.names:
                    if a.name not in ALLOWED_FROM[mod]:
                        problems.append("from %s import %s" % (mod, a.name))
        elif isinstance(n, ast.Name) and n.id in refused:
            problems.append("name %s" % n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in allowed and allowed[n.value.id] is not None:
            if n.attr not in allowed[n.value.id]:
                problems.append("attribute %s.%s" % (n.value.id, n.attr))
    if "sklearn" in src:
        problems.append("sklearn")
    return problems


def test_adapters_import_only_the_allowlist():
    files = adapter_files(); assert files, "no adapter files found"
    for f in files:
        p = check_file(f, os.path.basename(os.path.dirname(f))); assert not p, (os.path.relpath(f, ROOT), p)


def test_the_check_catches_a_bad_adapter():
    import tempfile
    planted = ("import zipfile\n", "import importlib\n", "from learners.composition.byte_rules import ByteRuleLearner\n", "x = eval('1')\n", "import os\nos.system('x')\n", "def fit(self):\n    pass\n",
               "import os\ngetattr(os, 'sys' + 'tem')('x')\n", "open('/etc/passwd', 'rb')\n", "__builtins__['ev' + 'al']('1')\n", "def pick_threshold(scores):\n    return 1\n", "def search(rules):\n    return rules\n",
               "def read_item(p):\n    return open(p, 'r')\n", "def helper(p):\n    return open(p, 'rb')\n", "import hashlib\nhashlib.md5(b'')\n", "import struct\n")
    for bad in planted:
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



class UnifiedAdapterTests(unittest.TestCase):
    pass


for _name, _fn in sorted(list(globals().items())):
    if _name.startswith("test_") and callable(_fn):
        setattr(UnifiedAdapterTests, _name, lambda self, f=_fn: f())


if __name__ == "__main__":
    unittest.main()
