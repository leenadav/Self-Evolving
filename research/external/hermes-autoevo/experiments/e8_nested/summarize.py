#!/usr/bin/env python3
"""E8 Phase 1 summary + BER ground-truth validation (offline)."""
import json, collections, pathlib, sys

R = pathlib.Path(__file__).resolve().parents[2] / "results"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e1_probe"))
import analyze as A  # noqa: E402


def load():
    return [normalize(json.loads(l)) for l in open(R / "e8_nested.jsonl")]


def normalize(r):
    r["single"] = r["single"] or []
    r["edits"] = r["edits"] or []
    for e in r["edits"]:
        e["min"] = [s or [] for s in (e["min"] or [])]
    return r


def active_lengths(r):
    act = set()
    for e in r["edits"]:
        for s in e["min"] or []:
            act |= set(s or [])
    return act


def ber_lengths(p, start=0, end=None, out=None, depth=0):
    """Offsets of BER short-form length bytes (definite) of a well-formed TLV chain; long form records the last
    length byte. Returns None if not parseable."""
    out = set() if out is None else out
    end = len(p) if end is None else end
    i = start
    while i < end:
        if i + 1 >= len(p):
            return None
        tag = p[i]
        if tag & 0x1f == 0x1f:
            return None
        L = p[i + 1]
        h = 2
        if L & 0x80:
            nb = L & 0x7f
            if nb == 0 or nb > 3 or i + 2 + nb > len(p):
                return None
            L = int.from_bytes(p[i + 2:i + 2 + nb], "big")
            h = 2 + nb
        lo = i + h - 1
        out.add(lo)
        if i + h + L > end:
            return None
        if tag & 0x20 and depth < 12:  # constructed
            if ber_lengths(p, i + h, i + h + L, out, depth + 1) is None:
                return None
        i += h + L
    return out


def main():
    rows = load()
    P = A.payloads()
    fam = collections.defaultdict(lambda: [0, 0, 0, collections.Counter()])
    for r in rows:
        g = fam[r["family"]]
        g[0] += 1; g[1] += len(r["single"]); g[2] += len(active_lengths(r))
        for e in r["edits"]:
            g[3][e["size"]] += 1
    summ = {f: {"fixtures": g[0], "singletons_per_fx": round(g[1] / g[0], 1),
                "active_lengths_per_fx": round(g[2] / g[0], 1),
                "edit_repair_size_hist": dict(sorted(g[3].items()))} for f, g in sorted(fam.items())}
    # BER validation (kerberos, snmp; restricted to offsets < 64 that are singletons)
    val = {}
    for F in ("kerberos", "snmp"):
        tp = fp = fn = 0; parsed = 0
        for r in rows:
            if r["family"] != F:
                continue
            p = P[r["id"]]
            gt = ber_lengths(p)
            if gt is None:
                continue
            parsed += 1
            gt = {o for o in gt if o < 64}
            act = active_lengths(r)
            sing = set(r["single"])
            tp += len(act & gt); fp += len(act - gt); fn += len((gt & sing) - act)
        val[F] = {"parsed_fixtures": parsed, "tp": tp, "fp": fp, "fn_among_singletons": fn,
                  "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / max(1, tp + fn), 3)}
    out = {"per_family": summ, "ber_validation": val}
    json.dump(out, open(R / "e8_phase1_summary.json", "w"), indent=1)
    for f, s in summ.items():
        print(f, s)
    print(json.dumps(val, indent=1))


if __name__ == "__main__":
    main()
