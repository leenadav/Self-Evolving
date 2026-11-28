#!/usr/bin/env python3
"""The space's template-and-slot tagger (TAXONOMY_FREEZE rule 2). Usage: tagger.py CANDIDATE_FILE  ->  JSON list of tags.
The candidate text is the file's exact content (no trailing newline). A text that is not a candidate of space.json
prints [] (outside the space). space.json is read from this file's directory and its sha256 is checked.
Independent of build_space.py: it re-enumerates the space from space.json only."""
import hashlib, itertools, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPACE_SHA = "1e6bee8068baf3d064455ffcc770bf094cdf1543576fc0efbb5c4f7b8c35731a"


def table(path):
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != SPACE_SHA:
        raise SystemExit("space.json hash differs")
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


def main(argv):
    text = open(argv[1], encoding="utf-8", errors="replace").read()
    print(json.dumps(table(os.path.join(HERE, "space.json")).get(text, [])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
