#!/usr/bin/env python3
"""Builds space.json (proposer-space/1) for the cycle-2 candidate space from the IANA IKEv2 notify status-type registry
(a primary source; Path B check 4). Deterministic: the only input is the CSV, whose sha256 is checked. Python 3.9, stdlib.
  python3 -B -I build_space.py [--check]      writes space.json (or, with --check, verifies the file on disk is identical)
Candidate text (one line, no trailing newline):  notify-arm type=<value> side=<request|response|both> body=<body>
Body: none | fixed:<n> | max:<n> | list:<n> (a body of n-byte items, any count). Tags come from the slot values:
  tag:site=late on every type value, tag:kind=<kind of the body>, tag:field=length on every body but none. Reason and
  field=enum/pointer/flag describe a failure site, not a candidate, so no candidate carries them.
Nothing here reads lab data, a protocol-detector file or a result."""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "iana_ikev2_notify_status_types.csv")
CSV_SHA = "9534da2b52e70e5cc779b37867bc49edcea1d41cc1e1941ab494e364534aadd9"
SIDES = ["request", "response", "both"]
BODIES = [("none", "no-data", False)] + [("fixed:%d" % n, "fixed-length", True) for n in (1, 2, 4, 8, 16, 32)] \
    + [("max:%d" % n, "bounded-opaque", True) for n in (16, 64, 256, 1024)] + [("list:%d" % n, "list", True) for n in (2, 4)]


def types():
    raw = open(CSV, "rb").read()
    if hashlib.sha256(raw).hexdigest() != CSV_SHA:
        raise SystemExit("registry csv hash differs")
    out = []
    for row in csv.DictReader(raw.decode().splitlines()):
        v = row["Value"]
        if v.isdigit() and row["Notify Message Status Type"] not in ("Reserved", "Unassigned"):
            out.append(v)
    return out


def space():
    bodies = [{"v": b, "tags": (["kind=" + k] + (["field=length"] if ln else []))} for b, k, ln in BODIES]
    return {"schema": "proposer-space/1", "submit": False, "max_checks": 5000, "initial_weights": {},
            "templates": [{"id": "N1", "text": "notify-arm type={type} side={side} body={body}",
                           "slots": {"type": [{"v": t, "tags": ["site=late"]} for t in types()],
                                     "side": list(SIDES), "body": bodies}}]}


def render(sp):
    return json.dumps(sp, sort_keys=True, indent=1) + "\n"


if __name__ == "__main__":
    text = render(space())
    p = os.path.join(HERE, "space.json")
    if "--check" in sys.argv:
        assert open(p).read() == text, "space.json differs from the build"
        print("space.json matches the build (%d types)" % len(types()))
    else:
        open(p, "w").write(text)
        print("wrote space.json sha256", hashlib.sha256(text.encode()).hexdigest(), "types", len(types()))
