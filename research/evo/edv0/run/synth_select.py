"""SYNTH-1 dev-A selection (dev-only, R, record-only; SYNTH0_DESIGN rev 0.6 section 6 a).

Reads ONE traffic file, the dev set 1 traffic (hard allowlist: path suffix and sha256 pinned below), and keeps only hex, transport
and label of each row. Cuts it into dev-A / dev-B, payload-grouped (identical hex never in both halves), with
seed = sha256 of the sorted message hashes of the pinned file (pinned as DEV_SPLIT_SEED). Scores each candidate profile/1 document on dev-A with the shared compiler's reference
semantics (profile1 compile.matches) and selects in the DECLARED order: the first candidate with FP = 0 and TP >= 1 on dev-A.
No other acceptance rule; the loop's dev_verify and the gate stay the only admission. dev-B is never scored here (see synth_devb.py).

Output: select.json (counts only: no bytes, no target token) and manifest.json (every file read, with sha256).
Every report carries: "Under R1a the label T is SUPPLIED." and "The catalog residue of the removed family is a known inflation."
"""
import hashlib
import json
import os
import sys

ALLOWED_SUFFIX = os.path.join("edv0", "dev_traffic", "traffic_dev.jsonl")
ALLOWED_SHA256 = "a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"
KEEP = ("hex", "transport", "label")
SENTENCES = ("Under R1a the label T is SUPPLIED.", "The catalog residue of the removed family is a known inflation.")


class Refused(Exception):
    pass


def _sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_dev_traffic(path):
    """Rows of the allowlisted dev traffic file, reduced to hex/transport/label. Any other file is refused."""
    real = os.path.realpath(path)
    if not real.endswith(os.sep + ALLOWED_SUFFIX):
        raise Refused("traffic file is not %s" % ALLOWED_SUFFIX)
    if _sha_file(real) != ALLOWED_SHA256:
        raise Refused("traffic file sha256 is not the pinned dev set 1 traffic")
    rows = []
    with open(real) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                rows.append({k: r[k] for k in KEEP})
    return rows


# seed = sha256 of the sorted unique message hashes of the pinned file (split_seed() recomputes it; a test checks the pin).
# Pinned so that a row's side depends on its own hex only: removing or changing dev-B rows never moves a dev-A row (CF (c)).
DEV_SPLIT_SEED = "d7e40d4ff0897fea7afa17dabdadfe53263891bc21b11914c7e9adfced801ca3"


def split_seed(rows):
    hashes = sorted({hashlib.sha256(r["hex"].encode()).hexdigest() for r in rows})
    return hashlib.sha256("".join(hashes).encode()).hexdigest()


def side(hex_, seed=DEV_SPLIT_SEED):
    """"A" or "B" for one payload: payload-grouped (identical hex, same side); uses the hex only (never ids, sources, labels)."""
    return "A" if hashlib.sha256((seed + hex_).encode()).digest()[0] % 2 == 0 else "B"


def dev_split(rows, seed=DEV_SPLIT_SEED):
    """(dev_a, dev_b)."""
    a = [r for r in rows if side(r["hex"], seed) == "A"]
    return a, [r for r in rows if side(r["hex"], seed) == "B"]


def score(prof, rows, target, matches):
    """Counts of the profile's matches against label == target on rows."""
    c = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for r in rows:
        hit = bool(matches(prof, r["transport"], bytes.fromhex(r["hex"])))
        pos = r["label"] == target
        c[("tp" if hit else "fn") if pos else ("fp" if hit else "tn")] += 1
    return c


def select(docs, rows_a, target, matches):
    """(chosen index or None, per-candidate dev-A counts): declared order, first with FP = 0 and TP >= 1."""
    counts = [score(d, rows_a, target, matches) for d in docs]
    for i, c in enumerate(counts):
        if c["fp"] == 0 and c["tp"] >= 1:
            return i, counts
    return None, counts


def _load_matches(profile1_dir):
    sys.path.insert(0, profile1_dir)
    import compile as p1  # the ONE shared compiler (profile/1), reference semantics
    return p1.matches, p1.canonical, p1.__file__


def run(target, traffic, profile_paths, out_dir, profile1_dir):
    matches, canonical, compiler = _load_matches(profile1_dir)
    rows = load_dev_traffic(traffic)
    a, b = dev_split(rows)
    docs = []
    for p in profile_paths:
        with open(p) as f:
            docs.append(canonical(json.load(f)))   # matches() takes the canonical form; refuses an invalid profile
    if any(d.get("label") != target for d in docs):
        raise Refused("a profile is for another label")
    chosen, counts = select(docs, a, target, matches)
    rep = {"tool": "run/synth_select.py", "status": "dev, R, record-only", "sentences": list(SENTENCES),
           "dev_a": {"rows": len(a), "pos": sum(r["label"] == target for r in a)},
           "dev_b_rows": len(b), "candidates_tried": len(docs), "chosen": chosen,
           "dev_a_counts": counts, "rule": "declared order; first with FP = 0 and TP >= 1 on dev-A"}
    man = {"tool": "run/synth_select.py", "tool_sha256": _sha_file(__file__), "compiler": compiler,
           "compiler_sha256": _sha_file(compiler),
           "read": [{"path": os.path.realpath(p), "sha256": _sha_file(p)} for p in [traffic] + list(profile_paths)]}
    os.makedirs(out_dir, exist_ok=True)
    for name, obj in (("select.json", rep), ("manifest.json", man)):
        with open(os.path.join(out_dir, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
            f.write("\n")
    return rep


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="SYNTH-1 dev-A selection over candidate profile/1 documents (dev-only)")
    ap.add_argument("--target", required=True)
    ap.add_argument("--traffic", required=True, help="the dev set 1 traffic file (allowlisted)")
    ap.add_argument("--profiles", required=True, nargs="+", help="candidate profile/1 files, in the declared order")
    ap.add_argument("--out", required=True)
    ap.add_argument("--profile1", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile1"),
                    help="directory of the shared compiler (compile.py)")
    a = ap.parse_args(argv)
    rep = run(a.target, a.traffic, a.profiles, a.out, a.profile1)
    print(json.dumps({"chosen": rep["chosen"], "candidates_tried": rep["candidates_tried"]}))


if __name__ == "__main__":
    main()
