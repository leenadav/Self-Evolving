"""Engine-family fixtures (read-only) and the falsifier's lineage cluster map."""
import collections
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CLUSTER_MAP = os.path.join(HERE, "..", "config", "cluster_map_v1.json")
MIN_DISTINCT = 10
W_TEXT = 24


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _printable(b):
    return 0x20 <= b <= 0x7E or b in (9, 10, 13)


def _is_text(msgs, w):
    tot = pr = 0
    for m in msgs:
        for b in m[:w]:
            tot += 1
            pr += _printable(b)
    return tot > 0 and pr / tot >= 0.90


def load_families(cases_path, min_distinct=MIN_DISTINCT):
    """Distinct initial messages per engine family, binary families only.

    Same inclusion rule as the pre-registered step 0 (stream cases, no hint or
    config, identified, >= 10 distinct messages, not >= 90 % printable).
    """
    with open(cases_path) as f:
        d = json.load(f)
    fam = collections.defaultdict(set)
    for c in d["cases"]:
        if c["kind"] != "stream" or c.get("hint") or c.get("config"):
            continue
        fin = c["expected"]["final"]
        ap = fin.get("application_protocol")
        if fin.get("status") != "identified" or not ap:
            continue
        fam[ap.split("/")[0]].add(bytes.fromhex("".join(c["chunks"])))
    out = {}
    for k, v in fam.items():
        if len(v) < min_distinct:
            continue
        msgs = sorted(v)
        w = min(W_TEXT, min(len(m) for m in msgs))
        if w < 4 or _is_text(msgs, w):
            continue
        out[k] = msgs
    return out


def load_clusters(path=CLUSTER_MAP):
    with open(path) as f:
        cm = json.load(f)
    fam2c = {}
    for c, fams in cm["clusters"].items():
        for f in fams:
            fam2c[f] = c
    return cm, fam2c
