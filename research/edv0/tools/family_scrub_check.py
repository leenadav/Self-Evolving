#!/usr/bin/env python3
"""SCRUB-1: does a learner-visible D0 tree still hold traces of a removed family's expected outputs?

For the unfamiliar-protocol run (week goal, 14 Dec): the key holder (KH) removes the drawn family F entirely and exports the D0
tree that the learner sees. This check runs IN KH CUSTODY on that exported tree. It reads the frozen cases file, takes F's
cases (the --label values) and searches every file of the tree for five kinds of trace:

  name        a spelling of F's label or family name (case-insensitive; '-', '_', ' ', '.', '+', '/' or nothing between parts;
              names shorter than 5 characters must stand alone, not inside a longer word), in file paths and file contents
  case_id     an F case id from the frozen cases file
  payload     any WINDOW-byte run of an F frozen input (stream chunks, datagram payload, session frames) that no non-F frozen
              input contains and that has at least 4 distinct byte values. It is searched as raw bytes, as hex text (any case),
              and as runs of Go/C byte literals (0x1f, 0x2a ... or \\x1f\\x2a ...)
  answer_text a string from F's frozen expected answers (reason sentences, evidence values) of 12+ characters that no non-F
              frozen answer contains, case-sensitive
  (gzip files are scanned compressed and decompressed)
  structure   a .git directory, or a symlink that points outside the tree (the learner could reach history or other files)

Output. Stdout carries COUNTS ONLY (per kind: needles built, files hit, hits), never a matched term, path or family name, so it
can go in a public record. The detailed hit list (kind, path, offset; no term text) goes to --out, which stays in custody.
Exit 0: no trace outside the allowlist, and the positive control found traces. Exit 1: traces found. Exit 2: usage error or an
INVALID run (no F case, a required needle kind empty, no positive control, or a positive control that found nothing).

Positive control (MANDATORY, CF condition 14 Dec): --control-tree points at the same tree BEFORE the removal. The check must find
name and answer_text or payload traces there, else the run is INVALID (a scrub check that finds nothing anywhere proves nothing).
The control's counts are part of the stdout record.

Shared-code allowlist (CF condition): --allowlist FILE, a JSON object {relative path: sha256 of the file's bytes}, fixed and
hashed BEFORE the draw (its sha256 is in the stdout record). A hit in a listed file whose bytes still have that sha256 is
counted as "allowlisted" and does not fail the run; a listed file whose bytes changed is scanned like any other. A structure hit
is never allowlisted. Without --allowlist every hit counts.

The detailed hit list (--out, required) stays in custody: hits are never listed anywhere else.

This tool only reports. It decides nothing about the gate. It never prints family names, so no family name enters a public
record through it.

  family_scrub_check.py --tree D0 --control-tree BASE --cases cases.json --label L [--label L2] [--term T]
                        [--allowlist allow.json] [--window 16] --out hits.json
  family_scrub_check.py --self-test
"""
import argparse
import binascii
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import zlib

KINDS = ("name", "case_id", "payload", "answer_text", "structure")
SEPS = r"[-_ ./+]?"
LIT_RE = re.compile(rb"(?:0x|\\x)([0-9a-fA-F]{2})")
MIN_TEXT = 12


def family_of(label):
    return str(label).split("/", 1)[0]


def is_f(case, labels):
    lab = case.get("label") or ""
    return lab in labels or family_of(lab) in labels


def case_inputs(case):
    """Every input byte string of one frozen case (the shapes of the protocol-detector cases file, schema 1)."""
    out = list(case.get("chunks") or [])
    if case.get("payload"):
        out.append(case["payload"])
    for p in case.get("packets") or []:
        if isinstance(p, dict) and p.get("frame"):
            out.append(p["frame"])
    res = []
    for h in out:
        try:
            res.append(binascii.unhexlify(h))
        except (binascii.Error, TypeError, ValueError):
            pass
    return res


def answer_strings(value, acc):
    """All string leaves of an expected answer, except the bare label values themselves (those are the name kind)."""
    if isinstance(value, str):
        acc.add(value)
    elif isinstance(value, dict):
        for v in value.values():
            answer_strings(v, acc)
    elif isinstance(value, list):
        for v in value:
            answer_strings(v, acc)
    return acc


def windows(data, w):
    return {data[i:i + w] for i in range(len(data) - w + 1)}


def name_patterns(labels, terms):
    names = set()
    for x in list(labels) + list(terms):
        names.add(x)
        names.add(family_of(x))
    pats = []
    for n in sorted(names):
        parts = [p for p in re.split(r"[^A-Za-z0-9]+", n) if p]
        if not parts:
            continue
        body = SEPS.join(re.escape(p) for p in parts)
        if len("".join(parts)) < 5:
            body = r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])"
        pats.append(re.compile(body.encode(), re.IGNORECASE))
    return pats


def build_needles(cases_doc, labels, terms, w):
    fcases = [c for c in cases_doc["cases"] if is_f(c, labels)]
    other = [c for c in cases_doc["cases"] if not is_f(c, labels)]
    other_win = set()
    for c in other:
        for b in case_inputs(c):
            other_win |= windows(b, w)
    pay = set()
    for c in fcases:
        for b in case_inputs(c):
            pay |= {x for x in windows(b, w) if len(set(x)) >= 4}
    pay -= other_win
    other_text = set()
    for c in other:
        answer_strings(c.get("expected"), other_text)
    ftext = set()
    for c in fcases:
        answer_strings(c.get("expected"), ftext)
    vocab = set(labels) | {family_of(x) for x in labels}
    text = {s for s in ftext if len(s) >= MIN_TEXT and s not in vocab
            and not any(s in o for o in other_text)}
    return {"fcases": len(fcases), "name": name_patterns(labels, terms), "case_id": {c["id"] for c in fcases},
            "payload": pay, "answer_text": text}


def scan(tree, nd, w):
    """Returns (hits: [{kind, path, offset}], files_scanned). Paths are relative to the tree."""
    hits = []
    nfiles = 0
    tree = os.path.abspath(tree)
    pay_hex = {binascii.hexlify(x) for x in nd["payload"]}
    ids = sorted(nd["case_id"])
    texts = sorted(nd["answer_text"])
    for dp, dns, fns in os.walk(tree):
        dns.sort()
        if ".git" in dns:
            hits.append({"kind": "structure", "path": os.path.relpath(os.path.join(dp, ".git"), tree), "offset": None})
            dns.remove(".git")
        for n in sorted(fns) + [d for d in dns if os.path.islink(os.path.join(dp, d))]:
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, tree)
            if os.path.islink(p):
                real = os.path.realpath(p)
                if os.path.commonpath([real, tree]) != tree:
                    hits.append({"kind": "structure", "path": rel, "offset": None})
                continue
            nfiles += 1
            with open(p, "rb") as f:
                data = f.read()
            fsha = hashlib.sha256(data).hexdigest()  # before ANY hit of this file, the path hit included (KH blocker, 14 Dec)
            first = len(hits)
            for pat in nd["name"]:
                if pat.search(rel.encode()):
                    hits.append({"kind": "name", "path": rel, "offset": "path"})
                    break
            if data[:2] == b"\x1f\x8b":  # gzip (golden/*.json.gz, requirements.json.gz): scan the decompressed bytes too
                try:
                    data = data + b"\n" + gzip.decompress(data)
                except (OSError, EOFError, zlib.error):
                    pass
            for pat in nd["name"]:
                m = pat.search(data)
                if m:
                    hits.append({"kind": "name", "path": rel, "offset": m.start()})
                    break
            for cid in ids:
                i = data.find(cid.encode())
                if i >= 0:
                    hits.append({"kind": "case_id", "path": rel, "offset": i})
                    break
            for t in texts:
                i = data.find(t.encode())
                if i >= 0:
                    hits.append({"kind": "answer_text", "path": rel, "offset": i})
                    break
            off = None
            for i in range(len(data) - w + 1):
                if data[i:i + w] in nd["payload"]:
                    off = ("raw", i)
                    break
            if off is None and pay_hex:
                low = data.lower()
                hw = 2 * w
                for i in range(len(low) - hw + 1):
                    if low[i:i + hw] in pay_hex:
                        off = ("hex", i)
                        break
            if off is None and pay_hex:
                lits = binascii.unhexlify(b"".join(m.group(1) for m in LIT_RE.finditer(data)).lower()) \
                    if LIT_RE.search(data) else b""
                for i in range(len(lits) - w + 1):
                    if lits[i:i + w] in nd["payload"]:
                        off = ("literal", i)
                        break
            if off is not None:
                hits.append({"kind": "payload", "path": rel, "offset": "{}:{}".format(*off)})
            for h in hits[first:]:
                h["sha256"] = fsha
    return hits, nfiles


def allowed(h, allow):
    """A hit is excused only by an allowlist entry for its exact path whose sha256 equals the file's bytes (never None == None)."""
    sha = h.get("sha256")
    return (h["kind"] != "structure" and bool(allow) and isinstance(sha, str) and h["path"] in allow
            and allow[h["path"]] == sha)


def summarize(hits, nd, nfiles, allow=None):
    s = {"files_scanned": nfiles, "f_cases": nd["fcases"], "kinds": {},
         "allowlisted_hits": sum(1 for h in hits if allowed(h, allow))}
    hits = [h for h in hits if not allowed(h, allow)]
    for k in KINDS:
        kh = [h for h in hits if h["kind"] == k]
        needles = {"name": len(nd["name"]), "case_id": len(nd["case_id"]), "payload": len(nd["payload"]),
                   "answer_text": len(nd["answer_text"]), "structure": None}[k]
        s["kinds"][k] = {"needles": needles, "hits": len(kh), "files_hit": len({h["path"] for h in kh})}
    s["total_hits"] = len(hits)
    return s


def run(tree, cases_doc, labels, terms, w, control=None, allow=None, allow_sha=None):
    nd = build_needles(cases_doc, labels, terms, w)
    if nd["fcases"] == 0:
        return 2, {"invalid": "no frozen case has the given label"}, []
    empty = [k for k in ("name", "case_id", "payload", "answer_text") if not (nd[k])]
    hits, nfiles = scan(tree, nd, w)
    summary = summarize(hits, nd, nfiles, allow)
    summary["empty_needle_kinds"] = empty
    summary["allowlist_sha256"] = allow_sha
    if not control:
        summary["invalid"] = "no positive control (--control-tree is mandatory)"
        return 2, summary, hits
    chits, cfiles = scan(control, nd, w)
    cs = summarize(chits, nd, cfiles)
    summary["control"] = {k: v["hits"] for k, v in cs["kinds"].items()}
    summary["control"]["files_scanned"] = cfiles
    if not cs["kinds"]["name"]["hits"] or not (cs["kinds"]["answer_text"]["hits"] or cs["kinds"]["payload"]["hits"]):
        summary["invalid"] = "positive control found no name or no answer_text/payload trace"
        return 2, summary, hits
    if "case_id" in empty or "name" in empty:
        summary["invalid"] = "a required needle kind is empty: " + ",".join(empty)
        return 2, summary, hits
    return (1 if summary["total_hits"] else 0), summary, hits


def self_test():
    w = 8
    cases = {"cases": [
        {"id": "stream/001-zorblink/whole", "kind": "stream", "label": "zorblink/2", "chunks": ["5a4f52423a0102030405060708"],
         "expected": {"final": {"application_protocol": "zorblink/2", "reason": "Zorblink hello frame validated, body unread",
                                "evidence": [["zorblink_op", "hello-request", "wire", "structural"]]}}},
        {"id": "datagram/zorblink-00/half", "kind": "datagram", "label": "zorblink/2", "payload": "5a4f52423a99887766",
         "expected": {"observation": {"application_protocol": None, "reason": "No supported datagram structure selected"}}},
        {"id": "stream/002-other/whole", "kind": "stream", "label": "other", "chunks": ["0000000000000000aabbccdd"],
         "expected": {"final": {"application_protocol": "other", "reason": "Other frame validated, body unread"}}},
        {"id": "datagram/other-00/half", "kind": "datagram", "label": "other", "payload": "00000000",
         "expected": {"observation": {"application_protocol": None, "reason": "No supported datagram structure selected"}}},
    ]}
    with tempfile.TemporaryDirectory() as td:
        clean = os.path.join(td, "clean")
        dirty = os.path.join(td, "dirty")
        for d in (clean, dirty):
            os.makedirs(os.path.join(d, "internal"))
            with open(os.path.join(d, "internal", "engine.go"), "w") as f:
                f.write("package engine\n// No supported datagram structure selected\nvar x = []byte{0x00, 0x01}\n")
        # dirty: each kind planted once, in its own file
        plants = {"a.go": "// ZorbLink parser removed\n", "b.json": '{"id": "stream/001-zorblink/whole"}\n',
                  "c.go": "var p = []byte{0x3a, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07}\n",
                  "d.txt": "FIXTURE 3A01020304050607\n", "e.go": 'const r = "Zorblink hello frame validated, body unread"\n'}
        for n, t in plants.items():
            with open(os.path.join(dirty, n), "w") as f:
                f.write(t)
        with open(os.path.join(dirty, "g.json.gz"), "wb") as f:
            f.write(gzip.compress(b'{"x": "datagram/zorblink-00/half"}'))
        with open(os.path.join(dirty, "f.bin"), "wb") as f:
            f.write(b"\x00" + binascii.unhexlify("3a0102030405060708"))
        os.symlink("/etc", os.path.join(dirty, "esc"))
        os.makedirs(os.path.join(dirty, ".git"))
        code, s, hits = run(clean, cases, ["zorblink/2"], [], w, control=dirty)
        assert code == 0, (code, s)
        assert s["total_hits"] == 0 and s["control"]["name"] >= 1, s
        code, s, hits = run(dirty, cases, ["zorblink/2"], [], w, control=dirty)
        assert code == 1, (code, s)
        k = s["kinds"]
        assert k["name"]["files_hit"] >= 2 and k["case_id"]["hits"] == 2 and k["answer_text"]["hits"] == 1, k
        assert k["payload"]["files_hit"] == 3, (k, [h for h in hits if h["kind"] == "payload"])
        assert k["structure"]["hits"] == 2, k
        # the shared reason sentence and the all-zero window are not F-specific: never needles
        nd = build_needles(cases, ["zorblink/2"], [], w)
        assert "No supported datagram structure selected" not in nd["answer_text"]
        assert not any(len(set(x)) < 4 for x in nd["payload"])
        # stdout summary never carries a term, a path or the family name
        blob = json.dumps(s)
        assert "zorb" not in blob.lower() and "a.go" not in blob, blob
        # short names stand alone only: "rip" must not hit "description"
        pats = name_patterns(["rip"], [])
        assert not pats[0].search(b"description") and pats[0].search(b"the RIP parser")
        # an empty F set is an invalid run, never a pass
        code, s, _ = run(clean, cases, ["nosuch"], [], w)
        assert code == 2, s
        # a control with no trace makes the run invalid; so does a missing control
        code, s, _ = run(clean, cases, ["zorblink/2"], [], w, control=clean)
        assert code == 2 and "invalid" in s, s
        code, s, _ = run(clean, cases, ["zorblink/2"], [], w)
        assert code == 2 and "mandatory" in s["invalid"], s
        # allowlist: a hit in a listed file with the listed sha is allowlisted; a changed file or a structure hit is not
        with open(os.path.join(clean, "shared.go"), "w") as f:
            f.write("// ZorbLink shared dispatch slot\n")
        with open(os.path.join(clean, "shared.go"), "rb") as f:
            good = hashlib.sha256(f.read()).hexdigest()
        code, s, _ = run(clean, cases, ["zorblink/2"], [], w, control=dirty)
        assert code == 1, s
        code, s, _ = run(clean, cases, ["zorblink/2"], [], w, control=dirty, allow={"shared.go": good}, allow_sha="x")
        assert code == 0 and s["allowlisted_hits"] == 1 and s["allowlist_sha256"] == "x", s
        code, s, _ = run(clean, cases, ["zorblink/2"], [], w, control=dirty, allow={"shared.go": "0" * 64})
        assert code == 1 and s["allowlisted_hits"] == 0, s
        code, s, _ = run(dirty, cases, ["zorblink/2"], [], w, control=dirty, allow={".git": None, "esc": None})
        assert s["kinds"]["structure"]["hits"] == 2, s
        # KH blocker 14 Dec: a path-only name hit with an unrelated allowlist entry must still fail
        os.makedirs(os.path.join(td, "pathonly", "zorblink"))
        with open(os.path.join(td, "pathonly", "zorblink", "x.go"), "w") as f:
            f.write("package x\n")
        code, s, hits = run(os.path.join(td, "pathonly"), cases, ["zorblink/2"], [], w, control=dirty,
                            allow={"other.go": "0" * 64})
        assert code == 1 and s["allowlisted_hits"] == 0 and s["kinds"]["name"]["hits"] == 1, s
        assert all(isinstance(h.get("sha256"), str) for h in hits), hits
    print("family_scrub_check self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tree")
    ap.add_argument("--cases")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--term", action="append", default=[], help="an extra name spelling to search (KH-held)")
    ap.add_argument("--control-tree", help="the same tree before the removal (mandatory)")
    ap.add_argument("--allowlist", help="JSON {relative path: sha256}, fixed and hashed before the draw")
    ap.add_argument("--window", type=int, default=16)
    ap.add_argument("--out", help="detailed hit list (custody only)")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if not (a.tree and a.cases and a.label and a.control_tree and a.out) or a.window < 8:
        ap.error("--tree, --control-tree, --cases, --out and at least one --label are required; --window must be 8 or more")
    with open(a.cases) as f:
        doc = json.load(f)
    allow = allow_sha = None
    if a.allowlist:
        with open(a.allowlist, "rb") as f:
            raw = f.read()
        allow, allow_sha = json.loads(raw), hashlib.sha256(raw).hexdigest()
        if not isinstance(allow, dict) or not all(isinstance(v, str) and len(v) == 64 for v in allow.values()):
            ap.error("--allowlist must be a JSON object {relative path: sha256 hex}")
    code, summary, hits = run(a.tree, doc, a.label, a.term, a.window, control=a.control_tree, allow=allow, allow_sha=allow_sha)
    with open(a.out, "w") as f:
        json.dump({"summary": summary, "hits": hits}, f, indent=1, sort_keys=True)
    print(json.dumps(summary, sort_keys=True))
    print("family scrub: " + {0: "clean", 1: "TRACES FOUND", 2: "INVALID"}[code])
    return code


if __name__ == "__main__":
    sys.exit(main())
