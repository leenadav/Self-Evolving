"""B-V11 v1: the fixed, non-decisive, traffic-only baseline of PREREG_M1_SYNTH section 8 item 7.

INPUTS (the only two this file reads): (1) the task's own traffic, `inputs/traffic.jsonl` (one {"id","hex"} per line);
(2) the task's V5 site list, `sites.json`: {"layout": "L1".."L4", "sites": [{"id": "k3.g0", "kind_i": 3, "types": [165]}, ...]}.
It never reads the engine source, the labels, the spec, any key or any arm output. Only the scorer knows the gap site.

RANKING (ascending is the primary; descending and random are labelled controls, never promoted; plain mass is not run):
  1. tag of a message = its byte at the layout's tag position (index 1 for L4, else index 0); its kind = the kind whose
     `types` holds that tag; a message with an unknown tag is kept for scoring but not for fitting.
  2. surface features of a message x, never the tag: body = x[2:]; len = min(len(x)//8, 15); hist_b (b = 0..7) = min(7,
     number of body bytes with byte>>5 == b); shape = bit pattern of which of the first 6 body bytes are zero (0..63).
  3. a naive Bayes with the kinds as classes is fitted on the messages with a known tag, smoothing ALPHA:
     P(k) = (n_k + ALPHA) / (N + ALPHA * K); P(v | k, feature j) = (c_kjv + ALPHA) / (n_k + ALPHA * V_j), V_j = domain size.
  4. score(kind k) = mean over ALL messages of P(k | surface features of the message).
  5. a site's score = the score of its kind; sites are ranked by score ascending (a rare, surface-distinct class is the
     likely gap, the only direction a traffic-only baseline can argue for); equal scores (sites of one kind) by
     sha256(SALT + site id) ascending. The share of tied sites is reported.
CONSTANTS are fixed a priori here and never tuned on any task; a later change is a new, separately named baseline.
  python3 b_v11.py --traffic traffic.jsonl --sites sites.json [--order asc|desc|random]
"""
import argparse
import hashlib
import json
import math

ALPHA = 1.0
LEN_CAP = 15            # length class = min(len // 8, LEN_CAP)
HIST_CAP = 7            # per-bucket count cap
SHAPE_BYTES = 6         # shape = zero pattern of the first 6 body bytes
SALT = "B-V11-v1|salt|2026-11-30|a4f1c07e"
DOMAIN = [LEN_CAP + 1] + [HIST_CAP + 1] * 8 + [2 ** SHAPE_BYTES]
TAG_POS = {"L1": 0, "L2": 0, "L3": 0, "L4": 1}


def surface(x):
    body = x[2:]
    f = [min(len(x) // 8, LEN_CAP)]
    f += [min(HIST_CAP, sum(1 for c in body if c >> 5 == b)) for b in range(8)]
    f.append(sum((1 << i) for i, c in enumerate(body[:SHAPE_BYTES]) if c == 0))
    return f


def rank(traffic, spec, order="asc"):
    pos = TAG_POS[spec["layout"]]
    kind_of_tag, sites = {}, spec["sites"]
    for s in sites:
        for t in s["types"]:
            kind_of_tag[t] = s["kind_i"]
    kinds = sorted({s["kind_i"] for s in sites})
    xs = [bytes.fromhex(r["hex"]) for r in traffic]
    tags = [kind_of_tag.get(x[pos]) if len(x) > pos else None for x in xs]
    feats = [surface(x) for x in xs]
    n = {k: 0 for k in kinds}
    cnt = {k: [dict() for _ in DOMAIN] for k in kinds}
    for f, k in zip(feats, tags):
        if k is None:
            continue
        n[k] += 1
        for j, v in enumerate(f):
            cnt[k][j][v] = cnt[k][j].get(v, 0) + 1
    N, K = sum(n.values()), len(kinds)
    logp = {k: math.log((n[k] + ALPHA) / (N + ALPHA * K)) for k in kinds}
    score = {k: 0.0 for k in kinds}
    for f in feats:
        ll = {k: logp[k] + sum(math.log((cnt[k][j].get(v, 0) + ALPHA) / (n[k] + ALPHA * DOMAIN[j])) for j, v in enumerate(f)) for k in kinds}
        m = max(ll.values())
        z = sum(math.exp(l - m) for l in ll.values())
        for k in kinds:
            score[k] += math.exp(ll[k] - m) / z
    score = {k: v / len(xs) for k, v in score.items()}
    tie = lambda sid: hashlib.sha256((SALT + sid).encode()).hexdigest()
    ids = [s["id"] for s in sites]
    by = {s["id"]: round(score[s["kind_i"]], 12) for s in sites}
    if order == "random":
        ranked = sorted(ids, key=tie)
    else:
        ranked = sorted(ids, key=lambda i: ((by[i] if order == "asc" else -by[i]), tie(i)))
    tied = sum(1 for i in ids if sum(1 for j in ids if by[j] == by[i]) > 1)
    return {"ranked": ranked, "tied_share": tied / float(len(ids)) if ids else 0.0, "unknown_tag_messages": sum(1 for k in tags if k is None), "messages": len(xs)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--sites", required=True)
    ap.add_argument("--order", default="asc", choices=["asc", "desc", "random"])
    a = ap.parse_args()
    traffic = [json.loads(x) for x in open(a.traffic) if x.strip()]
    print(json.dumps(rank(traffic, json.load(open(a.sites)), a.order), sort_keys=True))


if __name__ == "__main__":
    main()
