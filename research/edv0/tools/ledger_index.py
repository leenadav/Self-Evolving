#!/usr/bin/env python3
"""LEDGER-1: find every recorded run ledger a records folder cites and check it against the ledger store.

Reproducibility hygiene (PI, 12 Dec 13:24Z). Records cite run ledgers (run.jsonl) by sha256, or by its first 8+ hex digits, but
the ledgers themselves lived in session scratch space. This tool lists the citations, checks each against a store kept in the
project folder (never the repository), and adds ledgers to that store. Report only: it changes no core, loop, harness or adapter
code and imports none of it. Python 3.9, standard library only.

Store: /mnt/project-files/edv0/ledger_store/ (project folder only; it NEVER goes into the repository). Ledgers are not
name-scanned, so they stay INTERNAL: no content of a ledger goes into any record or message; outputs carry shas and counts.
Layout: STORE/<sha8>/run.jsonl (kind run) or STORE/<sha8>/ledger.jsonl (kind wrapper: a one-line-per-run wrapper ledger),
and STORE/INDEX.json = {"entries": {sha256: {"set", "run_label", "head", "source_path", "bytes", "kind", "cited_by", ...}}}.
A store entry's directory name is the first 8 hex digits of its file's sha256; a file is never stored under another sha.
Only dev sets are accepted (DEV_SETS); ledgers of hidden or holdout runs are never stored (the key holder holds those).
cited_by "sha": added to match a cited sha (--expect-sha). cited_by "label": the record names the run by label only; INDEX
then says "cited by label, sha taken at add time; not matched to any cited sha", and such an entry is never reported as present
for a citation unless that citation's own sha matches the file. A wrapper that grew after it was cited is added with
--grown-from CITED_HEX: it is stored under its new sha and that citation is reported as sha-mismatch (grown).

Citations found (in .json/.jsonl by key, in .md/.txt by text):
  JSON  any key whose name contains "ledger" and "sha" (ledger_sha256, ledger_sha8, ...) with a hex value of 8 to 64 digits
  text  "ledger_sha256 <hex>", "ledger sha8 <hex>", "ledger <hex>" and the like: the word ledger, optional sha tag, then hex
Each citation is reported as present (the store holds a file whose sha256 starts with the cited hex), missing (no store entry
with that prefix) or sha-mismatch (a store directory named for the prefix holds a file whose sha256 does not start with it,
or a stored wrapper records that it grew from the cited sha: detail "grown").

Walk rules: directories named void_* or __pycache__ and holdout files (*_h.jsonl, *holdout*) are skipped and never opened, and the walk refuses any path that names a hidden, sealed or
custody location (HIDDEN_RE); the tool never follows symlinks. The output holds shas, counts and record-relative file names only:
no ledger contents.

  ledger_index.py scan RECORDS_DIR [RECORDS_DIR ...] --store STORE [--json]
  ledger_index.py add LEDGER --store STORE --set {dk2,dk3,dk4,dk5,set1} --run-label LABEL --head HEAD [--kind {run,wrapper}]
                  (--expect-sha HEX | --cited-by-label | --grown-from HEX)
  ledger_index.py verify --store STORE
  ledger_index.py manifest RECORDS_DIR [RECORDS_DIR ...] --store STORE --out MANIFEST.json
     (the public manifest for check_ledger_manifest.py: sha256, byte size and a label "<set>:<kind>:<sha8>" for each cited
      ledger the store holds; no paths, no run labels, no contents)
  ledger_index.py --self-test
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

HEX = re.compile(r"^[0-9a-f]{8,64}$")
TEXT_RE = re.compile(r"\bledger(?:[ _-]?sha(?:256|8)?)?[\s:=\"'`(]+([0-9a-f]{8,64})\b", re.I)
HIDDEN_RE = re.compile(r"(e2e1_hidden|hidden[_-]?gaps|custody|task_source_sealed|m5_selection_sealed|baseline_prompts_)", re.I)
SKIP_DIRS = re.compile(r"^(void_.*|__pycache__|\.git)$")
SKIP_FILES = re.compile(r"(_h\.jsonl$|holdout)", re.I)   # holdout traffic is passed by path only, never opened
EXTS_JSON = (".json", ".jsonl")
DEV_SETS = ("dk2", "dk3", "dk4", "dk5", "set1")
KINDS = {"run": "run.jsonl", "wrapper": "ledger.jsonl"}
LABEL_NOTE = "cited by label, sha taken at add time; not matched to any cited sha"
EXTS_TEXT = (".md", ".txt")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def refuse(p):
    if HIDDEN_RE.search(os.path.abspath(p)):
        raise SystemExit("refusing a hidden, sealed or custody path: %s" % p)


# ---------------------------------------------------------------- citations
def json_cites(obj, out, where=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            if "ledger" in kl and "sha" in kl and isinstance(v, str) and HEX.match(v.lower()):
                out.append((v.lower(), "%s.%s" % (where, k) if where else str(k)))
            else:
                json_cites(v, out, "%s.%s" % (where, k) if where else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            json_cites(v, out, "%s[%d]" % (where, i))


def file_cites(path):
    """[(hex, locator)] for one file; a JSON file that does not parse is read as text."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    out = []
    if path.endswith(EXTS_JSON):
        docs = []
        try:
            docs = [json.loads(text)]
        except ValueError:
            try:
                docs = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
            except ValueError:
                docs = None
        if docs is not None:
            for i, d in enumerate(docs):
                json_cites(d, out, "" if len(docs) == 1 else "line%d" % (i + 1))
            return out
    for n, ln in enumerate(text.splitlines(), 1):
        for m in TEXT_RE.finditer(ln):
            out.append((m.group(1).lower(), "line %d" % n))
    return out


def walk(root):
    refuse(root)
    if os.path.isfile(root):
        yield root
        return
    for d, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(x for x in dirs if not SKIP_DIRS.match(x) and not HIDDEN_RE.search(x))
        for f in sorted(files):
            if f.endswith(EXTS_JSON + EXTS_TEXT) and not SKIP_FILES.search(f) and not os.path.islink(os.path.join(d, f)):
                yield os.path.join(d, f)


def citations(roots):
    """{hex: [(file relative to its root, locator)]}; a shorter hex that prefixes a longer one is kept apart (both reported)."""
    out = {}
    for r in roots:
        base = r if os.path.isdir(r) else os.path.dirname(r)
        for p in walk(r):
            for hx, loc in file_cites(p):
                out.setdefault(hx, []).append((os.path.relpath(p, base), loc))
    return out


# ---------------------------------------------------------------- store
def load_index(store):
    p = os.path.join(store, "INDEX.json")
    if not os.path.exists(p):
        return {"entries": {}}
    with open(p) as f:
        return json.load(f)


def save_index(store, idx):
    p = os.path.join(store, "INDEX.json")
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        json.dump(idx, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, p)


def entry_file(store, sha8):
    for name in KINDS.values():
        p = os.path.join(store, sha8, name)
        if os.path.exists(p):
            return p
    return None


def status(store, hx, idx=None):
    """(present / missing / sha-mismatch, full sha256 or None, detail) for one cited hex."""
    idx = idx or load_index(store)
    p = entry_file(store, hx[:8])
    if p:
        real = sha256_file(p)
        if real.startswith(hx):
            return "present", real, None
        return "sha-mismatch", real, "different file under the cited prefix"
    for s, e in sorted(idx["entries"].items()):
        if e.get("grown_from") and (e["grown_from"].startswith(hx) or hx.startswith(e["grown_from"])):
            return "sha-mismatch", s, "grown"
    if any(s.startswith(hx) for s in idx["entries"]):
        return "sha-mismatch", None, "indexed but the file is gone"
    return "missing", None, None


def scan(roots, store):
    idx = load_index(store)
    cites = citations(roots)
    rows = []
    for hx in sorted(cites):
        st, real, detail = status(store, hx, idx)
        ent = idx["entries"].get(real or "", {})
        rows.append({"cited": hx, "status": st, "detail": detail, "n_citations": len(cites[hx]), "cited_in": sorted({c[0] for c in cites[hx]}),
                     "set": ent.get("set"), "run_label": ent.get("run_label"), "kind": ent.get("kind")})
    counts = {"cited": len(rows), "present": sum(1 for r in rows if r["status"] == "present"),
              "missing": sum(1 for r in rows if r["status"] == "missing"),
              "mismatched": sum(1 for r in rows if r["status"] == "sha-mismatch")}
    labels = [{"sha8": k[:8], "set": e.get("set"), "run_label": e.get("run_label"), "kind": e.get("kind")}
              for k, e in sorted(idx["entries"].items()) if e.get("cited_by") == "label" and not any(k.startswith(h) for h in cites)]
    counts["label_only_entries"] = len(labels)
    return {"counts": counts, "rows": rows, "label_only_entries": labels}


def add(ledger, store, set_name, run_label, head, expect=None, kind="run", cited_by_label=False, grown_from=None):
    refuse(ledger)
    if set_name not in DEV_SETS:
        raise SystemExit("refusing set %r: only dev sets %s are stored (hidden and holdout ledgers never)" % (set_name, ", ".join(DEV_SETS)))
    if kind not in KINDS:
        raise SystemExit("kind must be one of %s" % ", ".join(KINDS))
    if sum(bool(x) for x in (expect, cited_by_label, grown_from)) != 1:
        raise SystemExit("give exactly one of --expect-sha, --cited-by-label, --grown-from")
    if grown_from and kind != "wrapper":
        raise SystemExit("--grown-from is for wrapper ledgers only")
    real = sha256_file(ledger)
    if expect and not real.startswith(expect.lower()):
        raise SystemExit("sha mismatch: %s is %s, expected %s" % (ledger, real[:16], expect))
    if grown_from and real.startswith(grown_from.lower()):
        raise SystemExit("the file still has the cited sha %s: add it with --expect-sha" % grown_from)
    d = os.path.join(store, real[:8])
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, KINDS[kind])
    other = entry_file(store, real[:8])
    if other and other != dst:
        raise SystemExit("%s already holds a ledger of another kind" % d)
    if os.path.exists(dst):
        if sha256_file(dst) != real:
            raise SystemExit("%s exists with other content" % dst)
    else:
        shutil.copyfile(ledger, dst + ".tmp")
        os.replace(dst + ".tmp", dst)
    idx = load_index(store)
    e = {"set": set_name, "run_label": run_label, "head": head, "source_path": os.path.abspath(ledger),
         "bytes": os.path.getsize(dst), "kind": kind, "cited_by": "label" if cited_by_label else "sha"}
    if cited_by_label:
        e["note"] = LABEL_NOTE
    if grown_from:
        e["grown_from"] = grown_from.lower()
        e["note"] = "wrapper grew after it was cited at %s; stored under its own sha" % grown_from.lower()[:8]
    idx["entries"][real] = e
    save_index(store, idx)
    return real


def verify(store):
    """Every INDEX entry: its file exists under <sha8>/, hashes to its key; every <sha8>/run.jsonl is indexed."""
    idx = load_index(store)
    problems = []
    for s in sorted(idx["entries"]):
        p = os.path.join(store, s[:8], KINDS.get(idx["entries"][s].get("kind", "run"), "run.jsonl"))
        if not os.path.exists(p):
            problems.append("missing file for %s" % s[:8])
        elif sha256_file(p) != s:
            problems.append("hash differs for %s" % s[:8])
    for d in sorted(os.listdir(store)) if os.path.isdir(store) else []:
        if entry_file(store, d) and not any(s.startswith(d) for s in idx["entries"]):
            problems.append("unindexed entry %s" % d)
    return {"entries": len(idx["entries"]), "problems": problems}


def manifest(roots, store):
    """Public manifest of the cited ledgers the store holds. Raises if a cited sha is not present in the store."""
    idx = load_index(store)
    cites = citations(roots)
    out = {}
    for hx in sorted(cites):
        st, real, _ = status(store, hx, idx)
        if st != "present":
            raise SystemExit("cited ledger %s is %s in the store: fix the store first" % (hx[:8], st))
        e = idx["entries"].get(real, {})
        out[real] = {"sha256": real, "bytes": e.get("bytes"), "label": "%s:%s:%s" % (e.get("set"), e.get("kind"), real[:8])}
    return {"generated_by": "research/edv0/tools/ledger_index.py manifest",
            "note": "hashes, sizes and set/kind labels only; the ledgers live in the internal project-folder store",
            "entries": [out[k] for k in sorted(out)]}


# ---------------------------------------------------------------- self-test (synthetic only)
def self_test():
    with tempfile.TemporaryDirectory() as t:
        store, rec = os.path.join(t, "store"), os.path.join(t, "rec")
        os.makedirs(os.path.join(rec, "sub"))
        os.makedirs(os.path.join(rec, "void_run1"))
        led = os.path.join(t, "a.jsonl")
        with open(led, "w") as f:
            f.write('{"payload": {"stage": "run_start"}}\n')
        sa = sha256_file(led)
        with open(os.path.join(rec, "out.json"), "w") as f:
            json.dump({"ledger_sha256": sa, "x": {"ledger_sha8": "deadbeef"}, "other_sha256": "ab" * 32}, f)
        with open(os.path.join(rec, "sub", "R.md"), "w") as f:
            f.write("source: ledger %s, and ledger_sha8 `cafef00d`; a commit 1234abcd is not a ledger\n" % sa[:8])
        with open(os.path.join(rec, "void_run1", "v.json"), "w") as f:
            json.dump({"ledger_sha256": "11" * 32}, f)
        with open(os.path.join(rec, "set_h.jsonl"), "w") as f:
            f.write(json.dumps({"ledger_sha256": "22" * 32}) + "\n")
        c = citations([rec])
        assert set(c) == {sa, sa[:8], "deadbeef", "cafef00d"}, sorted(c)   # void_* and holdout skipped, non-ledger shas ignored
        r = scan([rec], store)
        assert r["counts"] == {"cited": 4, "present": 0, "missing": 4, "mismatched": 0, "label_only_entries": 0}, r["counts"]
        try:
            add(led, store, "e2e1", "run 1", "abc12345", expect=sa[:8])
            raise AssertionError("an unlisted set was stored")
        except SystemExit:
            pass
        assert add(led, store, "dk3", "run 1", "abc12345", expect=sa[:8]) == sa
        r = scan([rec], store)
        assert r["counts"] == {"cited": 4, "present": 2, "missing": 2, "mismatched": 0, "label_only_entries": 0}, r["counts"]
        os.makedirs(os.path.join(store, "deadbeef"))
        with open(os.path.join(store, "deadbeef", "run.jsonl"), "w") as f:
            f.write("not it\n")
        assert status(store, "deadbeef")[:1] == ("sha-mismatch",)
        v = verify(store)
        assert v["entries"] == 1 and v["problems"] == ["unindexed entry deadbeef"], v
        try:
            add(led, store, "dk3", "run 1", "abc", expect="00000000")
            raise AssertionError("expect-sha not enforced")
        except SystemExit:
            pass
        for bad in (os.path.join(t, "e2e1_hidden_x"), os.path.join(t, "custody")):
            try:
                refuse(bad)
                raise AssertionError("hidden path not refused")
            except SystemExit:
                pass
        assert "{" not in json.dumps(r["rows"][0]["cited_in"])   # file names only
    print("self-test ok: dev-set allowlist, JSON and text citations, void_* skipped, present/missing/sha-mismatch, add with expect-sha, verify, refusal")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv == ["--self-test"]:
        self_test()
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("roots", nargs="+")
    s.add_argument("--store", required=True)
    s.add_argument("--json", action="store_true")
    a = sub.add_parser("add")
    a.add_argument("ledger")
    a.add_argument("--store", required=True)
    a.add_argument("--set", required=True, choices=DEV_SETS)
    a.add_argument("--run-label", required=True)
    a.add_argument("--head", required=True)
    a.add_argument("--kind", default="run", choices=sorted(KINDS))
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--expect-sha")
    g.add_argument("--cited-by-label", action="store_true")
    g.add_argument("--grown-from")
    m = sub.add_parser("manifest")
    m.add_argument("roots", nargs="+")
    m.add_argument("--store", required=True)
    m.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--store", required=True)
    o = ap.parse_args(argv)
    if o.cmd == "scan":
        r = scan(o.roots, o.store)
        if o.json:
            print(json.dumps(r, indent=1, sort_keys=True))
        else:
            for row in r["rows"]:
                st = row["status"] + (" (%s)" % row["detail"] if row["detail"] else "")
                print("%-12s %s  (%d citation(s): %s)" % (st, row["cited"][:16], row["n_citations"], ", ".join(row["cited_in"][:3])))
            print("cited %(cited)d, present %(present)d, missing %(missing)d, mismatched %(mismatched)d; label-only store entries %(label_only_entries)d" % r["counts"])
        return 0
    if o.cmd == "add":
        print(add(o.ledger, o.store, o.set, o.run_label, o.head, o.expect_sha, o.kind, o.cited_by_label, o.grown_from))
        return 0
    if o.cmd == "manifest":
        r = manifest(o.roots, o.store)
        with open(o.out, "w") as f:
            json.dump(r, f, indent=1, sort_keys=True)
            f.write("\n")
        print("manifest: %d entries -> %s" % (len(r["entries"]), o.out))
        return 0
    r = verify(o.store)
    print(json.dumps(r, indent=1))
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
