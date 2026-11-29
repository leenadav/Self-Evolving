"""Stage 1, extract: run the executor on every interface input; byte features; abstention statistics; a constant inventory of the source.
Target-free: the abstention value is found from the projection description and the value distribution, never from a list."""
import collections, math, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from m1_common import read_jsonl, read_logged

ABSTAIN_WORDS = re.compile(r"\b(unknown|unclassified|none|no[ _-]?match|abstain\w*|undetermined|other|unrecognised|unrecognized|n/?a)\b", re.I)
SRC_EXT = (".go", ".py", ".c", ".h", ".cc", ".cpp", ".rs", ".java", ".js", ".ts")


def load_inputs(iface):
    idx = os.path.join(os.path.dirname(iface["_path"]), iface["inputs"]) if not os.path.isabs(iface["inputs"]) else iface["inputs"]
    rows = read_jsonl(idx)
    base = os.path.dirname(idx)
    out = []
    for r in rows:
        p = r["path"] if os.path.isabs(r["path"]) else os.path.join(base, r["path"])
        out.append((str(r["input_id"]), p))
    return out


def run_executor(argv, path, timeout=10):
    cmd = [a.replace("{input}", path) for a in argv]
    if not any("{input}" in a for a in argv):
        cmd = list(argv) + [path]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        out = r.stdout.decode("utf-8", "replace").strip()
        return (out if r.returncode == 0 else "!exit:%d" % r.returncode), r.returncode
    except subprocess.TimeoutExpired:
        return "!timeout", -1


def project_all(iface, inputs, budget, workers=8):
    res = {}

    def one(item):
        return item[0], run_executor(iface["executor"], item[1])[0]

    with ThreadPoolExecutor(workers) as ex:
        for iid, val in ex.map(one, inputs):
            res[iid] = val
            budget.exec_calls += 1
    return res


def features(data):
    """Generic byte features: length bucket, and (position, value) for the first 16 bytes, plus 2-byte prefix."""
    f = {("len", int(math.log2(len(data) + 1)))}
    for i, b in enumerate(data[:16]):
        f.add(("b", i, b))
    if len(data) >= 2:
        f.add(("p2", data[0], data[1]))
    return f


def abstention_values(iface, proj):
    """Candidate abstention values: ones whose text looks like an abstention word, or the value with the most feature-diverse inputs
    when nothing looks like one."""
    vals = collections.Counter(proj.values())
    named = [v for v in vals if ABSTAIN_WORDS.search(v) or v.startswith("!")]
    return named, vals


def source_constants(src_dir):
    """Inventory of numeric literals per line: {file: [(line_no, [ints], text)]}, plus the lines' comparison-like context."""
    inv = {}
    lit = re.compile(r"\b0[xX][0-9a-fA-F]+\b|\b\d+\b")
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d not in (".git", "vendor", "node_modules", "testdata", "tests", "test")]
        for fn in files:
            if not fn.endswith(SRC_EXT) or fn.endswith(("_test.go", "_test.py")):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, src_dir)
            lines = read_logged(p, "r").splitlines()
            rows = []
            for n, line in enumerate(lines, 1):
                vals = []
                for m in lit.finditer(line):
                    try:
                        vals.append(int(m.group(0), 0) if m.group(0).lower().startswith("0x") else int(m.group(0)))
                    except ValueError:
                        pass
                if vals:
                    rows.append((n, vals, line))
            inv[rel] = rows
    return inv
