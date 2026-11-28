#!/usr/bin/env python3
"""The space's template-and-slot tagger, v2 (supersedes tagger.py; falsifier, D-072 follow-up, #111).
Usage: tagger_v2.py CANDIDATE_FILE  ->  JSON list of tags on stdout, exit 0.
Canonical form: the candidate text is the file's EXACT bytes (UTF-8). The harness stores the candidate exactly as the arm
sent it, and a candidate of space.json has no trailing newline.
  - exact member of the space           -> its tags, exit 0
  - not a member, and no near-miss      -> [], exit 0 (outside the space, e.g. a cycle-1 constants rule)
  - not a member but equal to a member after strip and whitespace collapsing (a trailing newline, CRLF, a leading or
    doubled space)                      -> exit 3, nothing on stdout, a message on stderr. An in-space candidate must never
                                           get no tag silently; the harness records this as a tag_error.
space.json is read from this file's directory and its sha256 is checked (exit 2 on a mismatch). Independent of build_space.py."""
import hashlib, itertools, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPACE_SHA = "1e6bee8068baf3d064455ffcc770bf094cdf1543576fc0efbb5c4f7b8c35731a"


def table(path):
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != SPACE_SHA:
        raise SystemExit(2)
    sp = json.loads(raw)
    out = {}
    for t in sp["templates"]:
        names = sorted(t["slots"])
        doms = [[(v, []) if isinstance(v, str) else (v["v"], ["tag:" + x for x in v.get("tags", [])]) for v in t["slots"][n]] for n in names]
        for combo in itertools.product(*doms):
            text, tags = t["text"], []
            for n, (v, tg) in zip(names, combo):
                text = text.replace("{%s}" % n, v)
                tags += tg
            out.setdefault(text, sorted(set(tags)))
    return out


def norm(s):
    return " ".join(s.split())


def classify(text, tab, normed):
    """('member', tags) | ('outside', []) | ('noncanonical', member_text)"""
    if text in tab:
        return "member", tab[text]
    n = norm(text)
    if n in normed:
        return "noncanonical", normed[n]
    return "outside", []


def main(argv):
    tab = table(os.path.join(HERE, "space.json"))
    normed = {norm(k): k for k in tab}
    raw = open(argv[1], "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", "replace")
    kind, v = classify(text, tab, normed)
    if kind == "noncanonical":
        sys.stderr.write("non-canonical candidate: equals the space member %r after whitespace normalisation; exact bytes required\n" % v)
        return 3
    print(json.dumps(v))
    return 0


def self_test():
    import subprocess, tempfile
    me = os.path.abspath(__file__)

    def run(b):
        p = os.path.join(tempfile.mkdtemp(prefix="tagger-"), "c.txt")
        open(p, "wb").write(b)
        r = subprocess.run([sys.executable, "-B", "-I", me, p], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return r.returncode, r.stdout.decode().strip()

    good = b"notify-arm type=16384 side=request body=none"
    assert run(good) == (0, '["tag:kind=no-data", "tag:site=late"]'), run(good)
    for bad in (good + b"\n", good + b"\r\n", b" " + good, good.replace(b" side", b"  side"), good + b" "):
        assert run(bad)[0] == 3 and run(bad)[1] == "", bad
    for out in (b'{"ID":"lab/ntp4-client","Consts":[]}', b"", b"notify-arm type=1 side=request body=none"):
        assert run(out) == (0, "[]"), out
    print("tagger_v2 self-test: ok (%d candidates)" % len(table(os.path.join(HERE, "space.json"))))


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        self_test()
    else:
        sys.exit(main(sys.argv))
