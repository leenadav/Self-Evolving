#!/usr/bin/env python3
"""H5: the relations that public specifications define, on open lab sessions and M3 development tasks. Specified before the run (RFC 7296, RFC 5389, RFC 6347).
Each item names the dataset, an optional hand-given condition (the learner does not learn conditions; this isolates the relation algebra from the missing conditioning), and the expected relation."""
import json, sys
import adapters, relation_learner as R
from run_open import LAB_MANIFESTS, LAB_FAMS

STUN_FP = bytes.fromhex("80280004")
ITEMS = [
    # name, dataset, condition on the view's source message (None = all views), expected predicate
    dict(name="IKE length (RFC 7296: offset 24, 4 bytes = message length)", ds="IKE:c2s1", cond=lambda x: len(x) > 28 and x[17] == 0x20, plain=True,
         want=lambda s, c: s["type"] == "length" and s["target"] == {"offset": 24, "width": 4, "endian": "be"} and c == 0),
    dict(name="STUN length (RFC 5389: offset 2, 2 bytes = length - 20)", ds="STUN/TURN:c2s1", cond=None, plain=True,
         want=lambda s, c: s["type"] == "length" and s["target"] == {"offset": 2, "width": 2, "endian": "be"} and c == -20),
    dict(name="STUN fingerprint (RFC 5389: last 4 bytes = CRC-32 of the message before the attribute XOR 0x5354554E)", ds="STUN/TURN:c2s1", cond=lambda x: len(x) > 28 and x[-8:-4] == STUN_FP, plain=True,
         want=lambda s, c: s["type"] == "checksum" and s["family"] == "crc32" and s["target"]["offset"] == -4 and s["target"]["width"] == 4 and s["target"]["endian"] == "be" and c == 0x5354554E and s["span"]["start"] == 0 and s["span"]["end"] == "end-8"),
    dict(name="DTLS record length (RFC 6347: offset 11, 2 bytes = length - 13)", ds="DTLS:c2s1", cond=None, plain=True,
         want=lambda s, c: s["type"] == "length" and s["target"]["endian"] == "be" and s["target"]["offset"] <= 11 and s["target"]["offset"] + s["target"]["width"] >= 13 and c == -13,
         exact=lambda s, c: s["type"] == "length" and s["target"] == {"offset": 11, "width": 2, "endian": "be"} and c == -13),
    dict(name="STUN fingerprint, server side (same relation in the responses)", ds="STUN/TURN:s2c1", cond=lambda x: len(x) > 28 and x[-8:-4] == STUN_FP, plain=True,
         want=lambda s, c: s["type"] == "checksum" and s["family"] == "crc32" and s["target"]["offset"] == -4 and s["target"]["width"] == 4 and s["target"]["endian"] == "be" and c == 0x5354554E and s["span"]["start"] == 0 and s["span"]["end"] == "end-8"),
    dict(name="M3 L4 length byte (offset 0 = length - 1)", ds="m3-L4", cond=None, plain=True,
         want=lambda s, c: s["type"] == "length" and s["target"] == {"offset": 0, "width": 1, "endian": "be"} and c == -1),
]


def main():
    out = sys.argv[1]
    ds = adapters.m3_datasets(layouts=("L4",), tasks_per_layout=8)
    ds.update(adapters.lab_datasets(LAB_MANIFESTS, LAB_FAMS, cap=700))
    res = []
    for it in ITEMS:
        views, intra = ds[it["ds"]]
        n_all = len(views)
        sub = [v for v in views if it["cond"] is None or it["cond"](v[1])]
        sub = [(v[0], v[1], v[2], i) for i, v in enumerate(sub)]
        rels = R.mine(sub, intra, return_rejected=True)
        hit = [r for r in rels if r["status"] == "admitted" and it["want"](r["spec"], r["constant"])]
        weak = [r for r in rels if r["status"] == "weak" and it["want"](r["spec"], r["constant"])]
        wrong = [r for r in rels if r["status"] == "admitted" and not it["want"](r["spec"], r["constant"])]
        ex = it.get("exact")
        res.append(dict(name=it["name"], exact_window=bool(ex and any(ex(r["spec"], r["constant"]) for r in rels if r["status"] == "admitted")) if ex else None, found_status=[(r["status"], r["reasons"]) for r in rels if it["want"](r["spec"], r["constant"])][:2], dataset=it["ds"], views_all=n_all, views_used=len(sub), lineages=len(set(v[0] for v in sub)), conditioned=it["cond"] is not None,
                        recovered=bool(hit), recovered_weak_only=bool(weak) and not hit, admitted_other=[(r["spec"], r["constant"]) for r in wrong][:6], found=hit[:1]))
        print(it["name"], "views", len(sub), "of", n_all, "recovered", bool(hit), "weak-only", bool(weak) and not hit, flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
