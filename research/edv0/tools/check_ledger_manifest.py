#!/usr/bin/env python3
"""LEDGER-2: every run ledger that research/edv0/triage_records cites must be in the committed ledger manifest.

The manifest (research/edv0/triage_records/ledger_manifest.json, written by `ledger_index.py manifest`) lists sha256, byte size
and a set/kind label for each cited ledger held in the internal project-folder store. This check scans every .md/.json/.jsonl
under the records folder for cited ledger shas (the citation rules of ledger_index.py) and:
  FAILS  if a cited sha (full or a prefix of 8+ hex digits) matches no manifest entry;
  WARNS  if a manifest entry is cited nowhere.
Stdlib only; reads no ledger. The manifest file itself is skipped by the scan.

  check_ledger_manifest.py [--records DIR] [--manifest FILE]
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


def report(missing, unused, out=sys.stdout):
    for hx, files in missing:
        out.write("FAIL cited ledger %s is not in the manifest (cited in %s)\n" % (hx[:16], ", ".join(files[:3])))
    for lab in unused:
        out.write("warn manifest entry %s is cited nowhere\n" % lab)
    out.write("ledger manifest: %d missing, %d unused\n" % (len(missing), len(unused)))
    return 1 if missing else 0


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
        assert report([], [], io.StringIO()) == 0
    print("self-test ok: missing citation fails, uncited entry warns, prefix match, manifest file skipped")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--records", default=RECORDS)
    ap.add_argument("--manifest", default=MANIFEST)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    return report(*check(a.records, a.manifest))


if __name__ == "__main__":
    sys.exit(main())
