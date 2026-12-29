"""Traffic adapter (UNI-1 step 2): reading only. Reads the registered dev traffic rows, refuses every row of a SEL-FINAL family, checks the split file's token
lists. It holds no learning code, asks no checker, and does not write files (the runner writes). Origin: fable_b0.py 772bf462 (check_split, filter_traffic, scan's
needle list), moved here as pure functions on bytes/text."""
import hashlib
import json

from adapter.traffic.config import SEL_FINAL, SEL_DESIGN, TRAFFIC_SHA256


def read_item(path):
    with open(path, "rb") as f:
        return f.read()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def check_split(text):
    """The token lists must be the ones SPLIT.md names (both lists, in its §1 lines). Returns nothing; raises SystemExit on a mismatch."""
    for name, toks in (("SEL-FINAL", SEL_FINAL), ("SEL-DESIGN", SEL_DESIGN)):
        line = next((ln for ln in text.splitlines() if ln.startswith("**%s (" % name)), None)
        if line is None:
            raise SystemExit("split file has no %s line: refused" % name)
        i = text.index(line)
        para = text[i:text.find("\n\n", i)]
        missing = [t for t in toks if t not in para]
        if missing:
            raise SystemExit("split file %s lacks %s: refused" % (name, missing))
    if set(SEL_FINAL) & set(SEL_DESIGN) or len(SEL_FINAL) + len(SEL_DESIGN) != 22:
        raise SystemExit("split lists overlap or do not cover 22 families: refused")


def filter_rows(raw):
    """The traffic bytes without the rows of every SEL-FINAL family (line bytes kept, order kept). There is no argument that keeps one: this adapter cannot be used to read SEL-FINAL rows.
    Returns (data, rows kept, rows refused). The registered sha of the input is checked first."""
    if digest(raw) != TRAFFIC_SHA256:
        raise SystemExit("traffic file sha256 is not the registered dev traffic: refused")
    refuse = set(SEL_FINAL)
    out, kept, refused = [], 0, 0
    for line in raw.split(b"\n"):
        if not line.strip():
            continue
        if tok(json.loads(line)["label"]) in refuse:
            refused += 1
            continue
        out.append(line)
        kept += 1
    return b"\n".join(out) + b"\n", kept, refused


def refused_needles(raw):
    """What must not appear in any design output (SPLIT.md §2.6): SEL-FINAL tokens, payload hex, payload sha256, source ids of the refused rows."""
    needles = set(SEL_FINAL)
    for line in raw.split(b"\n"):
        if not line.strip():
            continue
        r = json.loads(line)
        if tok(r["label"]) in SEL_FINAL:
            h = r.get("hex") or ""
            if len(h) >= 16:
                needles.add(h)
            if h:
                needles.add(digest(bytes.fromhex(h)))
            needles.add(r["source"])
    return needles
