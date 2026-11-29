#!/usr/bin/env python3
"""Builds the harness-format bundle directories for cycle 2 from the converter's output (theory/prior_export/
cycle2_bundle, MANIFEST.json sha256 aab3c462..., D-079T), without changing any file.

The converter's MANIFEST lists every file by sha256; the harness's materialise() expects
{"items": {ITEM: {"files": {path: sha256}}}} and checks the canonical hash of that object. For K this takes the
top-level k2/k3/k5 prior files; for each placebo Pj the files under Pj/. Each file is checked against the converter's
manifest before it is copied, and each harness manifest records the converter manifest's hash it came from.

  python3 -B make_bundles.py SRC_DIR OUT_DIR        # writes OUT_DIR/{K,P0..P4}/ and prints the bundle hashes
  python3 -B make_bundles.py --self-test
"""
import hashlib, json, os, shutil, sys, tempfile

SRC_MANIFEST_SHA256 = "aab3c46291b1bd5d8e807e311eb079ffef0a38be71ae05491de62bf69bebbefa"
ITEMS = {"K2": "k2_prior.json", "K3": "k3_prior.json", "K5": "k5_prior.json"}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()


def build(src, out, want=SRC_MANIFEST_SHA256):
    raw = open(os.path.join(src, "MANIFEST.json"), "rb").read()
    if sha(raw) != want:
        raise SystemExit("converter MANIFEST.json hash %s != %s" % (sha(raw), want))
    listed = json.loads(raw)["files"]
    hashes = {}
    for arm, prefix in [("K", "")] + [("P%d" % j, "P%d/" % j) for j in range(5)]:
        d = os.path.join(out, arm)
        os.makedirs(d)
        items = {}
        for item, fn in sorted(ITEMS.items()):
            rel = prefix + fn
            data = open(os.path.join(src, rel), "rb").read()
            if listed.get(rel) != sha(data):
                raise SystemExit("%s does not match the converter manifest" % rel)
            with open(os.path.join(d, fn), "wb") as f:
                f.write(data)
            items[item] = {"files": {fn: sha(data)}}
        m = {"arm": arm, "items": items, "source_manifest_sha256": want,
             "source": "theory/prior_export/cycle2_bundle (k_to_prior.py d286ed18..., D-079T)"}
        with open(os.path.join(d, "MANIFEST.json"), "wb") as f:
            f.write(canonical(m) + b"\n")
        hashes[arm] = sha(canonical(m))
    return hashes


def self_test():
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, "src")
        files = {}
        for prefix in [""] + ["P%d/" % j for j in range(5)]:
            for fn in ITEMS.values():
                p = os.path.join(src, prefix + fn)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                b = ('{"schema":"proposer-prior/1","feature_weights":{},"candidate_weights":{},"x":"%s"}' % (prefix + fn)).encode()
                open(p, "wb").write(b)
                files[prefix + fn] = sha(b)
        raw = json.dumps({"files": files}).encode()
        open(os.path.join(src, "MANIFEST.json"), "wb").write(raw)
        h = build(src, os.path.join(tmp, "out"), sha(raw))
        assert sorted(h) == ["K", "P0", "P1", "P2", "P3", "P4"] and len(set(h.values())) == 6
        assert open(os.path.join(tmp, "out", "P3", "k2_prior.json")).read().endswith('"P3/k2_prior.json"}')
        open(os.path.join(src, "P1", "k3_prior.json"), "ab").write(b" ")
        try:
            build(src, os.path.join(tmp, "out2"), sha(raw))
            raise AssertionError("changed file accepted")
        except SystemExit:
            pass
        print("make_bundles self-test: ok")
        return 0
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    print(json.dumps(build(sys.argv[1], sys.argv[2]), indent=1, sort_keys=True))
