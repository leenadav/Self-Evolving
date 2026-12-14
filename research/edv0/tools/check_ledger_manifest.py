#!/usr/bin/env python3
"""LEDGER-2: every run ledger that research/edv0/triage_records cites must be in the committed ledger manifest.

The manifest (research/edv0/triage_records/ledger_manifest.json, written by `ledger_index.py manifest`) lists sha256, byte size
and a set/kind label for each cited ledger held in the internal project-folder store. This check scans every .md/.json/.jsonl
under the records folder for cited ledger shas (the citation rules of ledger_index.py) and:
  FAILS  if a cited sha (full or a prefix of 8+ hex digits) matches no manifest entry;
  WARNS  if a manifest entry is cited nowhere.
Citation mode (default, what CI runs) reads no ledger and matches cited shas by prefix: it catches a missing or mistyped
citation, not a wrong ledger. It says so on its last line ("content not verified").
Content mode (--store DIR, opt-in, where the internal ledger store is present) also recomputes sha256 and byte size of each
manifest entry's stored file (DIR/<sha8>/run.jsonl or ledger.jsonl) and FAILS on a mismatch or a missing file. A --store that
does not exist is an error, never a silent pass. The manifest file itself is skipped by the scan.

  check_ledger_manifest.py [--records DIR] [--manifest FILE] [--store DIR]
  check_ledger_manifest.py --self-test
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger_index as L   # noqa: E402

RECORDS = os.path.join(os.path.dirname(HERE), "triage_records")
MANIFEST = os.path.join(RECORDS, "ledger_manifest.json")


def check(records=RECORDS, manifest=MANIFEST):
    """(missing [(hex, [files])], unused [label]) ."""
    with open(manifest) as f:
        man = json.load(f)
    shas = [e["sha256"] for e in man["entries"]]
    cites = L.citations([records])
    mname = os.path.relpath(os.path.abspath(manifest), os.path.abspath(records))
    missing, used = [], set()
    for hx, where in sorted(cites.items()):
        files = sorted({w[0] for w in where if w[0] != mname})
        if not files:
            continue
        hit = [s for s in shas if s.startswith(hx)]
        if hit:
            used.update(hit)
        else:
            missing.append((hx, files))
    unused = [e["label"] for e in man["entries"] if e["sha256"] not in used]
    return missing, unused


def check_content(store, manifest=MANIFEST):
    """[(label, problem)] for each manifest entry whose stored file is missing or differs in sha256 or size."""
    if not os.path.isdir(store):
        raise SystemExit("--store %s does not exist: content not verified" % store)
    with open(manifest) as f:
        man = json.load(f)
    bad = []
    for e in man["entries"]:
        p = L.entry_file(store, e["sha256"][:8])
        if p is None:
            bad.append((e["label"], "no stored file"))
            continue
        real, size = L.sha256_file(p), os.path.getsize(p)
        if real != e["sha256"]:
            bad.append((e["label"], "sha256 differs"))
        elif size != e["bytes"]:
            bad.append((e["label"], "size differs (%d vs %d)" % (size, e["bytes"])))
    return bad


def report(missing, unused, out=sys.stdout, content=None):
    """content: None (citation mode) or a list of (label, problem) from check_content."""
    for hx, files in missing:
        out.write("FAIL cited ledger %s is not in the manifest (cited in %s)\n" % (hx[:16], ", ".join(files[:3])))
    for lab in unused:
        out.write("warn manifest entry %s is cited nowhere\n" % lab)
    out.write("ledger manifest: %d missing, %d unused\n" % (len(missing), len(unused)))
    if content is None:
        out.write("content not verified (citation mode; run with --store DIR where the ledger store is present)\n")
    else:
        for lab, why in content:
            out.write("FAIL stored ledger %s: %s\n" % (lab, why))
        out.write("content verified: %d mismatched\n" % len(content))
    return 1 if (missing or content) else 0


def self_test():
    with tempfile.TemporaryDirectory() as t:
        rec = os.path.join(t, "rec")
        os.makedirs(rec)
        a, b, c = "aa" * 32, "bb" * 32, "cc" * 32
        with open(os.path.join(rec, "R.md"), "w") as f:
            f.write("source ledger %s; and ledger_sha256 %s\n" % (a[:8], b))
        man = os.path.join(rec, "ledger_manifest.json")
        with open(man, "w") as f:
            json.dump({"entries": [{"sha256": a, "bytes": 1, "label": "dk3:run:aaaaaaaa"},
                                   {"sha256": c, "bytes": 1, "label": "dk5:run:cccccccc"}]}, f)
        missing, unused = check(rec, man)
        assert [m[0] for m in missing] == [b], missing           # the synthetic missing citation is caught
        assert unused == ["dk5:run:cccccccc"], unused           # an uncited entry only warns
        import io
        assert report(missing, unused, io.StringIO()) == 1
        with open(man, "w") as f:
            json.dump({"entries": [{"sha256": a, "bytes": 1, "label": "x"}, {"sha256": b, "bytes": 1, "label": "y"}]}, f)
        assert check(rec, man) == ([], [])
        buf = io.StringIO()
        assert report([], [], buf) == 0 and "content not verified" in buf.getvalue()
        # content mode: a synthetic store with one good file and one tampered file
        store = os.path.join(t, "store")
        good, bad = b"good ledger\n", b"orig ledger\n"
        import hashlib
        sg, sb = hashlib.sha256(good).hexdigest(), hashlib.sha256(bad).hexdigest()
        for sh, data in ((sg, good), (sb, b"tampered\n")):
            os.makedirs(os.path.join(store, sh[:8]))
            with open(os.path.join(store, sh[:8], "run.jsonl"), "wb") as f:
                f.write(data)
        with open(man, "w") as f:
            json.dump({"entries": [{"sha256": sg, "bytes": len(good), "label": "dk3:run:g"},
                                   {"sha256": sb, "bytes": len(bad), "label": "dk5:run:b"},
                                   {"sha256": "ee" * 32, "bytes": 1, "label": "set1:run:e"}]}, f)
        cbad = check_content(store, man)
        assert cbad == [("dk5:run:b", "sha256 differs"), ("set1:run:e", "no stored file")], cbad
        buf = io.StringIO()
        assert report([], [], buf, cbad) == 1 and "content verified: 2 mismatched" in buf.getvalue()
        try:
            check_content(os.path.join(t, "absent"), man)
            raise AssertionError("absent store passed")
        except SystemExit:
            pass
    print("self-test ok: missing citation fails, uncited entry warns, prefix match, manifest file skipped, content mode catches a tampered and a missing file, absent store refused")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records", default=RECORDS)
    ap.add_argument("--manifest", default=MANIFEST)
    ap.add_argument("--store", help="opt-in content mode: the internal ledger store directory")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    content = check_content(a.store, a.manifest) if a.store else None
    return report(*check(a.records, a.manifest), content=content)


if __name__ == "__main__":
    sys.exit(main())
