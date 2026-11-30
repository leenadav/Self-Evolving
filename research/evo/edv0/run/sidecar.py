"""Sidecar binding (Codex Phase IV integration decision §2.1, PI 21:20Z): translate one development-gap-evidence/1 record
into an m1-report/1 gap, only with full binding to the CURRENT run; otherwise UNAVAILABLE (routed to triage) or REJECTED.

Full binding means:
  - every witness id joins an input of the current interface (input id -> current input path);
  - every site maps into the exact editable tree of the pinned clone (clone_dir/<source_root>/<file>, an existing regular file,
    lines within the file), never through a symlink and never outside the tree.
Always REJECTED (never repaired, never guessed): historical paths (absolute, '..', lab/, a .patch file, a path outside
the editable tree) and patch line numbers (any site that carries patch coordinates). A historical record (expected/actual
from an archive, a release scope) may inform triage as data but never becomes a site.
Codex sidecars are never passed to M2: an m2_fragment is dropped and its presence logged.
Python 3.9, standard library only."""
import os

SCHEMA_IN = "development-gap-evidence/1"
SCHEMA_OUT = "m1-report/1"
UNAVAILABLE, REJECTED, BOUND = "UNAVAILABLE", "REJECTED", "BOUND"
PATCH_KEYS = ("patch", "patch_line", "patch_file", "hunk", "patch_start_line")
HISTORICAL_KEYS = ("release", "historical", "archive", "lab_run")


def _historical_path(f, source_root):
    if not isinstance(f, str) or not f:
        return "empty site path"
    if os.path.isabs(f) or f.startswith("~"):
        return "absolute path %r" % f
    parts = f.replace("\\", "/").split("/")
    if ".." in parts:
        return "path leaves the tree: %r" % f
    if f.endswith(".patch") or parts[0] in ("lab", "culvert") or "/lab/culvert/" in "/" + f:
        return "historical lab or patch path %r" % f
    if parts[0] == source_root.split("/")[0] and not f.startswith(source_root + "/"):
        return "path outside the editable tree %s: %r" % (source_root, f)
    return None


def translate(rec, inputs, clone_dir, source_root="go/internal"):
    """rec: a development-gap-evidence/1 record. inputs: {input_id: current input path}. Returns
    {"status": BOUND, "gap": <m1-report/1 gap>, "dropped": [...]} or {"status": UNAVAILABLE|REJECTED, "reason": str}."""
    if rec.get("schema") not in (SCHEMA_IN, None):
        return {"status": REJECTED, "reason": "schema %r is not %s" % (rec.get("schema"), SCHEMA_IN)}
    sites_in = rec.get("sites") or []
    for s in sites_in:
        pk = [k for k in PATCH_KEYS if k in s]
        if pk:
            return {"status": REJECTED, "reason": "patch line numbers in a site (%s)" % ",".join(pk)}
        why = _historical_path(s.get("file") or s.get("path"), source_root)
        if why:
            return {"status": REJECTED, "reason": why}
    ids = list(((rec.get("input_cluster") or {}).get("input_ids")) or [])
    if not ids:
        return {"status": UNAVAILABLE, "reason": "no witness ids"}
    missing = [i for i in ids if i not in inputs]
    if missing:
        return {"status": UNAVAILABLE, "reason": "%d witness id(s) not in the current interface, e.g. %s" % (len(missing), missing[0])}
    if not sites_in:
        return {"status": UNAVAILABLE, "reason": "no sites"}
    root = os.path.realpath(os.path.join(clone_dir, source_root))
    sites = []
    for s in sites_in:
        f = (s.get("file") or s.get("path")).replace("\\", "/")
        rel = f[len(source_root) + 1:] if f.startswith(source_root + "/") else f
        p = os.path.join(root, rel)
        if os.path.realpath(p) != os.path.normpath(p) or not os.path.realpath(p).startswith(root + os.sep):
            return {"status": REJECTED, "reason": "site resolves outside the editable tree or through a symlink: %r" % f}
        if not os.path.isfile(p):
            return {"status": UNAVAILABLE, "reason": "site file not in the pinned clone: %r" % f}
        try:
            a, b = int(s["start_line"]), int(s["end_line"])
        except (KeyError, TypeError, ValueError):
            return {"status": UNAVAILABLE, "reason": "site without integer start_line/end_line: %r" % f}
        with open(p, encoding="utf-8", errors="replace") as fh:
            n = sum(1 for _ in fh)
        if not 1 <= a <= b <= n:
            return {"status": UNAVAILABLE, "reason": "lines %d-%d outside %r (%d lines)" % (a, b, f, n)}
        sites.append({"file": rel, "path": source_root + "/" + rel, "start_line": a, "end_line": b, "confidence": 0.0,
                      "role": "other", "origin": "sidecar"})
    dropped = [k for k in ("m2_fragment",) + HISTORICAL_KEYS if k in rec]
    beh = (rec.get("gap") or {}).get("behaviour_now") if isinstance(rec.get("gap"), dict) else None
    gap = {"gap_id": "sc-" + str(rec.get("gap_id") or "?"), "input_cluster": {"input_ids": ids, "definition": "sidecar witness ids"},
           "sites": sites, "claimed_missing_capability": {"behaviour_now": beh or ""}, "confidence": 0.0,
           "evidence": [{"kind": "sidecar", "detail": "development-gap-evidence/1 bound to the current run", "inputs": {i: inputs[i] for i in ids}}],
           "provenance": "sidecar (Codex); sites ordered by the loop like any other; never passed to M2 as a fragment"}
    return {"status": BOUND, "gap": gap, "dropped": dropped, "schema": SCHEMA_OUT}
