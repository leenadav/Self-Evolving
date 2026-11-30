"""Detector introspection: what the current clone can identify and where that knowledge lives. Read-only, source and binary only.

  families        the families the built binary reports (`version`), in registry order
  stream_parsers  keys of the stream parser registry (`factories` in go/internal/engine/inspector.go)
  datagram        the datagram candidates named in go/internal/engine/datagram.go (string literals of its candidate lists)
  content         counts and release of the content pack (applications, protocol names, risks)
  family_sites    for each family, the non-test Go files under go/internal that carry its name as a string literal (where a gap in it
                  would be localised)
  exclusions      PROTOCOLS.md lines that state an exclusion, for triage's documented_exclusion feature (supplied knowledge)"""
import hashlib
import json
import os
import re
import subprocess

from adapter.protocol import build as B


def families(artifact):
    r = subprocess.run([artifact, "version"], capture_output=True, text=True, timeout=30)
    m = re.search(r"experimental families: (.*?); no production use", r.stdout)
    return [x.strip() for x in m.group(1).split(",")] if m else []


def _read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def stream_parsers(tree):
    src = _read(os.path.join(tree, "go", "internal", "engine", "inspector.go"))
    m = re.search(r"factories = map\[string\]func.*?\{(.*)\n\t\}\n", src, re.S)
    return sorted(set(re.findall(r'^\t\t"([a-z0-9_.\-/]+)": func', m.group(1) if m else src, re.M)))


def datagram_candidates(tree):
    src = _read(os.path.join(tree, "go", "internal", "engine", "datagram.go"))
    return sorted(set(re.findall(r'"([a-z][a-z0-9\-]+)"', src)))


def content_summary(tree):
    d = json.loads(_read(B.content_source(tree)))
    return {"applications": len(d.get("applications", [])), "protocol_names": len(d.get("protocol_names", [])), "risks": len(d.get("risks", [])),
            "release": d.get("release")}


def family_sites(tree, fams):
    root = os.path.join(tree, "go", "internal")
    files = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in ("testdata", "parsertest", "testframes"))
        for n in sorted(fns):
            if n.endswith(".go") and not n.endswith("_test.go"):
                files.append(os.path.join(dp, n))
    texts = {os.path.relpath(p, tree): _read(p) for p in files}
    out = {}
    for fam in fams:
        lit = '"%s' % fam
        out[fam] = sorted(rel for rel, t in texts.items() if lit + '"' in t or lit + "/" in t)
    return out


def exclusions(tree, fams=(), path=None):
    """Sentences of PROTOCOLS.md that state a limit, each with the families it names: [{"text", "families"}]. A heuristic text
    match over supplied documentation; triage decides what it means."""
    p = path if path is not None else os.path.join(tree, "PROTOCOLS.md")
    if not p or not os.path.exists(p):
        return []
    rx = re.compile(r"\b(exclud\w*|not (?:detected|identified|supported|inspected|read|selected)|out of scope|intentional\w*|only with the \S+ hint|never selects?)\b", re.I)
    text = re.sub(r"\s+", " ", _read(p))
    out = []
    for sent in re.split(r"(?<=[.;])\s+", text):
        if rx.search(sent):
            low = sent.lower()
            out.append({"text": sent.strip()[:400], "families": [f for f in fams if re.search(r"(?<![a-z0-9-])%s(?![a-z0-9-])" % re.escape(f), low)]})
    return out


def introspect(tree, artifact, protocols_md=None):
    fams = families(artifact)
    src_hash = hashlib.sha256(_read(os.path.join(tree, "go", "internal", "engine", "inspector.go")).encode()).hexdigest()
    return {"families": fams, "stream_parsers": stream_parsers(tree), "datagram": [d for d in datagram_candidates(tree) if d in fams], "content": content_summary(tree),
            "family_sites": family_sites(tree, fams), "exclusions": exclusions(tree, fams, protocols_md), "inspector_sha256": src_hash}
