#!/usr/bin/env python3
"""Data access, grouping and folds for the fable_dev few-groups learner.

Reads ONLY the traffic file passed on the command line (expected sha256 prefix a2e4836492fd). Reproduces the project's
NEAR+stem units and COVERAGE-1 folds exactly (struct0.near_groups / messages_sha semantics, re-implemented here so that this
folder is self-contained): NEAR = byte Levenshtein <= 2 union the case-id stem (source id minus its last "/variant" segment);
fold = sha256(seed + unit key) mod 5 with seed = messages_sha of the family's positives; all rows of a unit share a fold.

The "source" field is used ONLY to derive the stem for grouping (as COVERAGE-1 does). It is never given to a learner.
"""
import hashlib
import json

FOLDS = 5
NEAR = 2
TRAFFIC_SHA_PREFIX = "a2e4836492fd"
TARGET_TOKENS = ["0a12656f", "0fb4af4a", "14df4932", "1f744acf", "27db8e2f", "30bc3e44", "31e14d41", "5804d612",
                 "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d", "a478b456", "ba7bfb15", "cbe2275d",
                 "d3793acf", "d6f84577", "dcc94faf", "f07ca109", "f718933d", "fa10610a"]
# The 22 declared target families of the task, as opaque tokens (first 8 hex of sha256(label)); a label of the traffic
# file is a target when its token is listed. No label string is written in this folder, and no learner sees one.


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def within(a, b, k=NEAR):
    if abs(len(a) - len(b)) > k:
        return False
    if a == b:
        return True
    big = k + 1
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        lo, hi = max(1, i - k), min(len(b), i + k)
        cur = [big] * (len(b) + 1)
        cur[0] = i if i <= k else big
        for j in range(lo, hi + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        if min(cur[lo - 1:hi + 1]) > k:
            return False
        prev = cur
    return prev[len(b)] <= k


def near_groups(msgs):
    ms = sorted(set(msgs), key=lambda m: (len(m), m))
    parent = list(range(len(ms)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            if len(ms[j]) - len(ms[i]) > NEAR:
                break
            if find(i) != find(j) and within(ms[i], ms[j]):
                parent[find(j)] = find(i)
    members = {}
    for i, m in enumerate(ms):
        members.setdefault(find(i), []).append(m.hex())
    key = {r: min(v) for r, v in members.items()}
    return {m: key[find(i)] for i, m in enumerate(ms)}


def messages_sha(rows):
    return hashlib.sha256("\n".join(sorted("%s:%s" % (r["transport"], r["msg"].hex()) for r in rows)).encode()).hexdigest()


class Data:
    """rows: list of dicts {i, msg(bytes), transport, label, unit, bang(bool)}. permute_seed: shuffled-label control (the
    project's permuted-label null): the same rows and units, the labels shuffled with a fixed seed."""

    def __init__(self, path, check_sha=True, permute_seed=None):
        raw = open(path, "rb").read()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        if check_sha and not self.sha256.startswith(TRAFFIC_SHA_PREFIX):
            raise SystemExit("traffic file sha256 %s does not start with %s" % (self.sha256, TRAFFIC_SHA_PREFIX))
        rows = []
        for line in raw.decode("utf-8").split("\n"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            s = r["source"]
            rows.append({"i": len(rows), "msg": bytes.fromhex(r.get("hex") or ""), "transport": r["transport"],
                         "label": r["label"], "_stem": s.rsplit("/", 1)[0] if "id=" in s else s})
        near = near_groups([r["msg"] for r in rows])
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for r in rows:
            a, b = find("n:" + near[r["msg"]]), find("s:" + r["_stem"])
            if a != b:
                parent[max(a, b)] = min(a, b)
        for r in rows:
            r["unit"] = find("n:" + near[r["msg"]])
            r["bang"] = r["label"].startswith("!")
            del r["_stem"]
        if permute_seed is not None:
            import random
            order = sorted(range(len(rows)), key=lambda i: (rows[i]["transport"], rows[i]["msg"], rows[i]["label"]))
            labs = [rows[i]["label"] for i in order]
            random.Random(permute_seed).shuffle(labs)
            for i, lab in zip(order, labs):
                rows[i]["label"] = lab
                rows[i]["bang"] = lab.startswith("!")
        self.rows = rows
        self.labels = sorted({r["label"] for r in rows})
        self._folds = {}

    def positives(self, label):
        return [r for r in self.rows if r["label"] == label]

    def folds(self, label):
        """fold index per row for target `label` (COVERAGE-1 rule)."""
        if label not in self._folds:
            seed = messages_sha(self.positives(label))
            self._folds[label] = [int(hashlib.sha256((seed + r["unit"]).encode()).hexdigest(), 16) % FOLDS for r in self.rows]
        return self._folds[label]


if __name__ == "__main__":
    import sys
    d = Data(sys.argv[1])
    npos = nunits = 0
    for t in sorted((l for l in d.labels if tok(l) in TARGET_TOKENS), key=tok):
        p = d.positives(t)
        f = d.folds(t)
        u = {r["unit"] for r in p}
        npos += len(p)
        nunits += len(u)
        print(tok(t), "n_pos", len(p), "units", len(u), "pos per fold", [sum(1 for r in p if f[r["i"]] == k) for k in range(FOLDS)],
              "units per fold", [len({r["unit"] for r in p if f[r["i"]] == k}) for k in range(FOLDS)])
    print("rows", len(d.rows), "bang", sum(r["bang"] for r in d.rows), "pos22", npos, "units22", nunits)
