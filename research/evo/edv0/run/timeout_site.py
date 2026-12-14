"""--timeout-site (HANG-2, dev-only opt-in, record-only): where a candidate edit whose dev replay hit the replay timeout sits
in the code, as static AST facts about the PRE-edit file. Nothing reads what this writes: it adds one key, "edit_site", to
the "replay_timeout" ledger row (not timeout_*: dev_gaps/ledger_norm.py dropped keys matching ^time until 14 Dec) and changes no ordering, pruning, budget, charge or verdict.

Facts per edited span (one per diff hunk): enclosing_func (innermost FuncDecl; func_lit true when a func literal is innermost),
region (loop_init / loop_cond / loop_post / range_expr / loop_body / loop_header_other / none, for the innermost loop of the
innermost function), loop_kind (three_clause / cond_only / bare / range / none), loop_depth, line. Function names and lines
are internal ledger data: they never go into a public record.

The Go AST pass is run/timeout_site_go/main.go (standard library only). It is built once per run, on first use, with the adapter's
pinned toolchain into a fresh temporary directory outside the adapter's work and clone directories, so it is never part of a
tree id, a candidate build or a replay input, and its time is not metered. Any failure (no toolchain, build error, a diff that
cannot be read, a parse error, a helper timeout) becomes {"error": reason}: site() never raises."""
import atexit
import json
import os
import re
import shutil
import subprocess
import tempfile

HELPER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timeout_site_go")
HELPER_TIMEOUT_S = 60
_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")


def _narrow(old, new):
    """[i, j) of `old` that differs from `new` (common prefix and suffix removed); i == j for a pure insertion."""
    i = 0
    while i < len(old) and i < len(new) and old[i] == new[i]:
        i += 1
    j, k = len(old), len(new)
    while j > i and k > i and old[j - 1] == new[k - 1]:
        j, k = j - 1, k - 1
    return i, j


def _unified_spans(diff):
    """(path, [(old_first_line, old_lines, new_lines)]) from a one-file unified diff: per hunk, the first changed old line
    (1-based) and the removed and added lines of its first change block. Several files in one diff are refused."""
    path, hunks, cur = None, [], None
    for ln in diff.splitlines():
        if ln.startswith("--- "):
            if path is not None:
                raise ValueError("diff touches more than one file")
            p = ln[4:].split("\t")[0].strip()
            path = p[2:] if p.startswith("a/") else p
            continue
        if ln.startswith("+++ "):
            continue
        m = _HUNK.match(ln)
        if m:
            cur = {"at": int(m.group(1)), "pos": int(m.group(1)), "first": None, "old": [], "new": [], "done": False}
            hunks.append(cur)
            continue
        if cur is None or cur["done"]:
            continue
        if ln.startswith(" "):
            if cur["first"] is not None:
                cur["done"] = True
            else:
                cur["pos"] += 1
        elif ln.startswith("-"):
            if cur["first"] is None:
                cur["first"] = cur["pos"]
            cur["old"].append(ln[1:])
        elif ln.startswith("+"):
            if cur["first"] is None:
                cur["first"] = cur["pos"]
            cur["new"].append(ln[1:])
    if path is None or not hunks:
        raise ValueError("not a unified diff")
    return path, [(h["first"] if h["first"] is not None else h["at"], h["old"], h["new"]) for h in hunks]


def spans(diff, file_text):
    """(path, [(start, end)]) byte offsets into the PRE-edit text of the edited file, narrowed to the changed characters.
    Accepts a unified diff (the real adapter) or a JSON {path, old, new} edit (the toy adapter of the tests)."""
    d = None
    if diff.lstrip().startswith("{"):
        try:
            d = json.loads(diff)
        except ValueError:
            d = None
    if isinstance(d, dict) and {"path", "old", "new"} <= set(d):
        text = file_text(d["path"])
        at = text.find(d["old"])
        if at < 0:
            raise ValueError("edit text not found in the file")
        i, j = _narrow(d["old"], d["new"])
        return d["path"], [(len(text[:at + i].encode("utf-8")), len(text[:at + j].encode("utf-8")))]
    path, hunks = _unified_spans(diff)
    text = file_text(path)
    lines = text.split("\n")
    starts, off = [], 0
    for ln in lines:
        starts.append(off)
        off += len(ln.encode("utf-8")) + 1
    out = []
    for first, old, new in hunks:
        if not 1 <= first <= len(lines) + 1:
            raise ValueError("hunk line %d outside the file" % first)
        base = starts[first - 1] if first <= len(lines) else off
        if old and lines[first - 1:first - 1 + len(old)] != old:
            raise ValueError("diff does not match the pre-edit file")
        o, n = "\n".join(old), "\n".join(new)
        i, j = _narrow(o, n)
        out.append((base + len(o[:i].encode("utf-8")), base + len(o[:j].encode("utf-8"))))
    return path, out


class Recorder(object):
    """Built lazily: a run with the flag on but no replay timeout never builds the helper."""

    def __init__(self, file_text, goroot=None):
        self.file_text = file_text
        self._goroot = goroot
        self.bin = None
        self.build_error = None
        self.tmp = None

    def _build(self):
        if self.bin or self.build_error:
            return
        try:
            gr = self._goroot() if callable(self._goroot) else self._goroot
            if gr is None:
                from adapter.protocol import build as B
                gr = B.goroot()
            self.tmp = tempfile.mkdtemp(prefix="edv0_timeout_site_")
            atexit.register(shutil.rmtree, self.tmp, True)
            for sub in ("gocache", "home", "gopath", "tmp"):
                os.makedirs(os.path.join(self.tmp, sub))
            env = {"PATH": os.path.join(gr, "bin") + ":/usr/bin:/bin", "GOROOT": gr, "GOTOOLCHAIN": "local", "GOPROXY": "off",
                   "GOFLAGS": "", "CGO_ENABLED": "0", "GOCACHE": os.path.join(self.tmp, "gocache"),
                   "HOME": os.path.join(self.tmp, "home"), "GOPATH": os.path.join(self.tmp, "gopath"),
                   "TMPDIR": os.path.join(self.tmp, "tmp"), "LC_ALL": "C"}
            out = os.path.join(self.tmp, "timeoutsite")
            r = subprocess.run([os.path.join(gr, "bin", "go"), "build", "-trimpath", "-buildvcs=false", "-o", out, "."], cwd=HELPER_DIR,
                               env=env, capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                raise RuntimeError("helper build failed: " + (r.stderr or r.stdout)[-300:])
            self.bin = out
        except Exception as e:  # noqa: BLE001 - recorded, never raised
            self.build_error = "%s: %s" % (type(e).__name__, str(e)[:300])

    def site(self, diff):
        """The edit_site record for one candidate diff. Never raises."""
        try:
            path, sp = spans(diff, self.file_text)
            src = self.file_text(path)
        except Exception as e:  # noqa: BLE001
            return {"error": "diff: %s: %s" % (type(e).__name__, str(e)[:300])}
        self._build()
        if self.build_error:
            return {"error": self.build_error}
        try:
            r = subprocess.run([self.bin], input=json.dumps({"src": src, "spans": [list(s) for s in sp]}), capture_output=True,
                               text=True, timeout=HELPER_TIMEOUT_S, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
            res = json.loads(r.stdout)
        except Exception as e:  # noqa: BLE001
            return {"error": "helper: %s: %s" % (type(e).__name__, str(e)[:300])}
        if "error" in res:
            return {"error": "helper: " + str(res["error"])[:300]}
        return {"sites": res["sites"]}
