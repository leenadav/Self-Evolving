#!/usr/bin/env python3
"""LSK-1 RULE §3.2 validator (dev only). The KH runs it on the vocabulary files; M1 never opens them.

For every <token>.json in --vocab-dir it applies the hook's own lsk-vocab/2 check (lsk_hook.check_vocab, the same code
the run uses) and prints, per token, either the refusal or the item counts by coverage class: binary width 1, width 2,
width 4 (no coverage), text token_position 0, token_position > 0, header_name, open. It prints counts and refusal
reasons only, never a value, keyword, name or URL. Exit 0 only if every file passes.

  python3 lsk_validate.py --vocab-dir DIR [--out FILE]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsk_hook as H  # noqa: E402


def validate(vocab_dir):
    out = {}
    for name in sorted(os.listdir(vocab_dir)):
        if not name.endswith(".json"):
            out[name] = {"refused": "not a <token>.json file"}
            continue
        tok = name[:-5]
        try:
            with open(os.path.join(vocab_dir, name)) as f:
                d = json.load(f)
            items = H.check_vocab(d, tok)
        except (ValueError, SystemExit) as e:
            out[tok] = {"refused": str(e)}
            continue
        counts = {c: 0 for c in H.COVERAGE_CLASSES}
        for it in items:
            counts[H.coverage_class(it)] += 1
        out[tok] = {"items": len(items), "classes": counts, "kind": H.file_kind(items) if items else None}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vocab-dir", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = validate(a.vocab_dir)
    text = json.dumps({"schema": H.SCHEMA, "files": res}, indent=1, sort_keys=True)
    if a.out:
        if os.path.exists(a.out):
            raise SystemExit("--out exists: refused")
        with open(a.out, "w") as f:
            f.write(text + "\n")
    print(text)
    return 1 if any("refused" in v for v in res.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
