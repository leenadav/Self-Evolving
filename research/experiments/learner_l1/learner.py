#!/usr/bin/env python3
"""L1 learner (LEARNER_L1_SPEC rev 2, D-032/D-034): a mechanical, deterministic proposer of likely zero-hit candidates.
Experimental code only (no authoritative path, Python 3 stdlib). Usage:
  learner.py --labelled labelled.jsonl --descriptions-module make_descriptions.py --out OUTDIR [--nreq 60] [--cap 30]
Reads ONLY S_learn units (frozen partition: sha256("cgate-v1\\0" + unit)[0] even) for atoms' nulls, hits, near misses and the risk score.
V units (odd) are used for ONE thing: the stratum's certification-unit COUNT for the reach cap (counts only, no content), as the spec says.
Never reads F_S, F_V, spec-negatives test half, or any hit data. Output: candidates, weights, and a list hash committed before any blind unit."""
import json, sys, os, math, hashlib, argparse, collections, importlib.util

SALT = "cgate-v1"
def in_s(unit): return hashlib.sha256((SALT + "\x00" + unit).encode()).digest()[0] & 1 == 0
FREQ = 2 ** -8

# ---------------- atoms ----------------
class Atom:
    def __init__(self, kind, off, w, spec): self.kind, self.off, self.w, self.spec = kind, off, w, spec
    @property
    def ext(self): return self.off + self.w
    def match(self, m):
        if self.ext > len(m): return False
        k, s = self.kind, self.spec
        if k == "const": return m[self.off:self.ext] == s["bytes"]
        v = int.from_bytes(m[self.off:self.ext], "little" if s.get("endian") == "le" else "big")
        if k == "enum": return v in s["values"]
        if k == "mask": return (v & s["mask"]) == s["value"]
        if k == "range": return s["lo"] <= v <= s["hi"]
        if k == "length_of": return len(m) == v + s["c"]
        return False
    def key(self): return json.dumps([self.kind, self.off, self.w, {k: (v.hex() if isinstance(v, bytes) else sorted(v) if isinstance(v, set) else v) for k, v in self.spec.items()}], sort_keys=True)

def atoms_of(message):
    """Typed atoms of one message description. 'any' and from_end atoms constrain nothing a first-message rule can read at a fixed offset: skipped (and counted)."""
    out, skipped, pos = [], 0, 0
    for f in message["fields"]:
        k = f["kind"]
        if k == "any":
            pos = f.get("offset", pos) + f["length"]; continue
        if f.get("from_end"): skipped += 1; continue
        if k == "const":
            b = bytes.fromhex(f["hex"]); off = f.get("offset", pos); out.append(Atom("const", off, len(b), {"bytes": b})); pos = off + len(b)
        elif k in ("enum", "mask", "range", "length_of"):
            spec = {"endian": f.get("endian", "be")}
            if k == "enum": spec["values"] = set(f["values"])
            if k == "mask": spec.update(mask=f["mask"], value=f["value"])
            if k == "range": spec.update(lo=f["lo"], hi=f["hi"])
            if k == "length_of": spec["c"] = f["c"]
            out.append(Atom(k, f["offset"], f["width"], spec)); pos = f["offset"] + f["width"]
        elif k == "window": skipped += 1  # window atoms float; not a fixed-offset rung
    return out, skipped

THIN_N = 30

def wilson_upper(k, n, z=1.959964):
    if n <= 0: return 1.0
    p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return min(1.0, (c + r) / d)

# ---------------- corpus ----------------
def load(lab):
    flows = []
    for l in open(lab):
        f = json.loads(l)
        if not f.get("c2s") or not f.get("confidence", "").startswith("DPI"): continue  # labelled negatives only where the labeller is DPI
        flows.append(dict(unit=f["pcap"], tr=f["proto"], msg=bytes.fromhex(f["c2s"]), label=f["label"]))
    return flows

def run(args):
    spec = importlib.util.spec_from_file_location("md", args.descriptions_module); md = importlib.util.module_from_spec(spec); spec.loader.exec_module(md)
    flows = load(args.labelled)
    S = [f for f in flows if in_s(f["unit"])]
    certN = collections.Counter()
    for tr in ("tcp", "udp"): certN[tr] = len({f["unit"] for f in flows if f["tr"] == tr and not in_s(f["unit"])})  # counts only
    if args.ncert_tcp: certN["tcp"] = args.ncert_tcp   # real run: falsifier cluster units eligible for the extent (D-036 item 3)
    if args.ncert_udp: certN["udp"] = args.ncert_udp
    cfg = dict(nreq=args.nreq, cap=args.cap, freq_floor=FREQ, near_miss_max=1, frequent_cell_share=0.5, header_bytes=4, header_values=16, header_rare_blocks=2, salt=SALT)
    stats = collections.defaultdict(collections.Counter)
    cands = collections.defaultdict(list)   # stratum -> candidates
    ablate = {}
    for (label, tr), entries in sorted(md.build(md.P).items()):
        stratum = f"{tr}-c2s"
        neg = [f for f in S if f["tr"] == tr and f["label"] != label]          # own-family excluded
        units = {f["unit"] for f in S if f["tr"] == tr}
        n = len(neg)
        stats[stratum]["protocols_described"] += 1
        best = None
        for conf, source, msgs in entries:
            for mi, message in enumerate(msgs):
                atoms, skipped = atoms_of(message)
                if not atoms: stats[stratum]["messages_without_fixed_atoms"] += 1; continue
                fa = []; qa = []; thin = []
                for a in atoms:
                    elig = [f for f in neg if len(f["msg"]) >= a.ext]        # D-036 item 2: negatives that reach the atom's position
                    k = sum(a.match(f["msg"]) for f in elig); fa.append(k); ne = len(elig)
                    is_thin = ne < THIN_N; thin.append(is_thin)
                    qa.append(wilson_upper(k, ne) if is_thin else k / ne)  # thin: Wilson upper limit, rung flagged
                order = sorted(range(len(atoms)), key=lambda i: (qa[i], atoms[i].off, i))   # rarest first, ties by offset
                reach_units = lambda e: len({f["unit"] for f in S if f["tr"] == tr and len(f["msg"]) >= e}) / max(len(units), 1)
                rungs = []
                for j in range(1, len(order) + 1):
                    ra = [atoms[i] for i in order[:j]]; ext = max(a.ext for a in ra)
                    rungs.append((j, ra, ext))
                kept = []
                for j, ra, ext in rungs:
                    R = reach_units(ext)
                    if R * certN[tr] < args.nreq: stats[stratum]["rungs_cut_reach"] += 1; continue
                    hits = [f for f in neg if all(a.match(f["msg"]) for a in ra)]
                    if hits: stats[stratum]["rungs_cut_hits"] += 1; continue
                    nm_units = set()      # D-036 item 4: distinct units (clusters/lineages), not flows
                    cu = sum(len(a.spec["bytes"]) if a.kind == "const" else 1 for a in ra)
                    for f in neg:
                        mism = 0
                        for a in ra:
                            if a.kind == "const":
                                seg = f["msg"][a.off:a.ext]
                                if len(seg) < a.w: mism += a.w; 
                                else: mism += sum(x != y for x, y in zip(seg, a.spec["bytes"]))
                            else: mism += 0 if a.match(f["msg"]) else 1
                            if mism > 1: break
                        if mism == 1: nm_units.add(f["unit"])
                    nm = len(nm_units)
                    if nm > 1: stats[stratum]["rungs_cut_near_miss"] += 1; continue
                    cells = [qa[atoms.index(a)] for a in ra]
                    if sum(c >= FREQ for c in cells) / len(cells) >= 0.5: stats[stratum]["rungs_cut_frequent_cell"] += 1; continue
                    hdr = [a for a in ra if a.ext <= cfg["header_bytes"]]
                    if hdr:
                        vals = {tuple(f["msg"][a.off:a.ext] for a in hdr) for f in neg if len(f["msg"]) >= max(a.ext for a in hdr)}
                        rare_out = sum(1 for a in ra if a.ext > cfg["header_bytes"] and qa[atoms.index(a)] < FREQ)
                        if len(vals) <= cfg["header_values"] and rare_out < cfg["header_rare_blocks"]: stats[stratum]["rungs_cut_header"] += 1; continue
                    # risk score: merge adjacent atoms into one cell (joint frequency, no double count), Wilson upper, floors
                    ras = sorted(ra, key=lambda a: a.off); groups = [[ras[0]]]
                    for a in ras[1:]:
                        (groups[-1].append(a) if a.off == groups[-1][-1].ext else groups.append([a]))
                    prod = 1.0
                    for g in groups:
                        el = [f for f in neg if len(f["msg"]) >= g[-1].ext]; ng = len(el)   # eligible negatives for the cell
                        k = sum(all(a.match(f["msg"]) for a in g) for f in el); q = wilson_upper(k, ng)
                        if any(a.ext <= cfg["header_bytes"] for a in g): q = max(q, FREQ)
                        else:
                            pos_vals = collections.Counter(f["msg"][g[0].off:g[-1].ext] for f in neg if len(f["msg"]) >= g[-1].ext)
                            if pos_vals and max(pos_vals.values()) / max(ng, 1) >= 2 ** -4: q = max(q, FREQ)   # frequent-value region
                        prod *= (1 - q)
                    phat = 1 - prod
                    kept.append(dict(j=j, atoms=ra, ext=ext, phat=phat, S=1 - phat, reach=R, near_miss=nm, thin=any(thin[atoms.index(a)] for a in ra)))
                if not kept: continue
                # P5 (D-036 item 7): j_min = smallest surviving reachable rung; margin rung j_min+1 if it also survives.
                # S = 1 - p-hat of the proposed rung is used only to rank protocols for the M_s cut (P6).
                kept.sort(key=lambda r: r["j"])
                top = kept[0]
                cand = dict(top); margin = next((r for r in sorted(kept, key=lambda r: r["j"]) if r["j"] == top["j"] + 1), None)
                if margin: cand = dict(margin, base_j=top["j"], margin=True)
                else: cand = dict(top, base_j=top["j"], margin=False)
                cand.update(protocol=label, transport=tr, stratum=stratum, source=source, message_index=mi, confidence=conf,
                            jmin=min(r["j"] for r in kept), jmax=max(r["j"] for r in kept), n_negatives=n)
                if best is None or (-cand["S"], cand["ext"], mi) < (-best["S"], best["ext"], best["message_index"]): best = cand
        if best: cands[stratum].append(best)
        else: stats[stratum]["protocols_no_surviving_rung"] += 1
    out = dict(config=cfg, strata={}, notes=[])
    weights = {}
    for stratum, cs in sorted(cands.items()):
        cs.sort(key=lambda c: (-c["S"], c["protocol"]))
        Ms = min(args.cap, len(cs)); cs = cs[:Ms]
        order = sorted(range(Ms), key=lambda i: (cs[i]["phat"], cs[i]["protocol"]))        # lowest p-hat first
        third = Ms / 3.0
        for rank, i in enumerate(order): cs[i]["bucket"] = "low" if rank < third else ("mid" if rank < 2 * third else "high")
        w = {"low": 1.5, "mid": 1.0, "high": 0.5}
        tot = sum(w[c["bucket"]] for c in cs); scale = Ms / tot
        for c in cs: c["weight"] = w[c["bucket"]] * scale; weights[f"{c['protocol']}/{stratum}"] = c["weight"]
        out["strata"][stratum] = dict(M=Ms, candidates=[dict(protocol=c["protocol"], stratum=stratum, rung=c["j"], base_rung=c["base_j"], margin=c["margin"], jmin=c["jmin"], jmax=c["jmax"], extent=c["ext"],
            phat=round(c["phat"], 6), S=round(c["S"], 6), reach_share=round(c["reach"], 4), near_miss=c["near_miss"], bucket=c["bucket"], weight=round(c["weight"], 6), n_negatives=c["n_negatives"],
            source=c["source"], atoms=[json.loads(a.key()) for a in sorted(c["atoms"], key=lambda a: a.off)]) for c in cs])
    for stratum, v in out["strata"].items():
        v["rho_testable"] = v["M"] >= 8      # T-LP1 needs M_s >= 8; below it no rho and no limits, hit counts only (D-036 UDP ruling)
        v["weights_informative"] = v["M"] >= 6   # D-036 item 8: below 6 the buckets are degenerate and weighted e-BH reduces to e-BH
    out["yield_ceiling"] = sum(v["M"] for v in out["strata"].values())   # D-036 UDP (iv): GO bar P >= 8 is reachable from at most this many candidates
    out["notes"] += ["rarity on eligible negatives, thin (<%d eligible) uses Wilson upper (D-036 item 2)" % THIN_N,
        "near-miss counted as distinct units (D-036 item 4); dev units are capture files, the real run uses clusters/lineages",
        "N_cert in the dev run is the capture-file count (lineage-inflated); the real run must pass --ncert-tcp/--ncert-udp (D-036 item 3)",
        "pruning sees DPI-labelled negatives only, certification counts unlabelled fires as hits: expect real rho below the dev run (D-036 item 9)"]
    out["stats"] = {k: dict(v) for k, v in stats.items()}
    out["cert_units_count_only"] = dict(certN)
    canon = json.dumps({"config": cfg, "strata": out["strata"]}, sort_keys=True).encode()
    out["list_sha256"] = hashlib.sha256(canon).hexdigest()
    out["weights_sha256"] = hashlib.sha256(json.dumps(weights, sort_keys=True).encode()).hexdigest()
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "candidates.json"), "w") as f: json.dump(out, f, indent=1)
    with open(os.path.join(args.out, "weights.json"), "w") as f: json.dump(weights, f, indent=1, sort_keys=True)
    with open(os.path.join(args.out, "LIST_HASH.txt"), "w") as f: f.write(f"list {out['list_sha256']}\nweights {out['weights_sha256']}\n")
    # the chosen rungs as specc-style descriptions (one file per candidate), the form the loop and the gate read
    dd = os.path.join(args.out, "descriptions"); os.makedirs(dd, exist_ok=True)
    for stratum, v in out["strata"].items():
        for c in v["candidates"]:
            fields = []
            for a in c["atoms"]:
                kind, off, w, sp = a
                if kind == "const": fields.append({"kind": "const", "hex": sp["bytes"], "offset": off})
                elif kind == "enum": fields.append({"kind": "enum", "width": w, "endian": sp["endian"], "offset": off, "values": sp["values"]})
                elif kind == "mask": fields.append({"kind": "mask", "width": w, "endian": sp["endian"], "offset": off, "mask": sp["mask"], "value": sp["value"]})
                elif kind == "range": fields.append({"kind": "range", "width": w, "endian": sp["endian"], "offset": off, "lo": sp["lo"], "hi": sp["hi"]})
                elif kind == "length_of": fields.append({"kind": "length_of", "width": w, "endian": sp["endian"], "offset": off, "c": sp["c"]})
            d = {"protocols": [{"protocol": c["protocol"], "transport": c["protocol"] and stratum.split("-")[0], "direction": "c2s", "messages": [{"name": "learner-rung", "message_length": None, "length_is_observable": False, "fields": fields}]}]}
            with open(os.path.join(dd, f"{c['protocol']}__{stratum}.json"), "w") as f: json.dump(d, f, indent=1)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--labelled", required=True); ap.add_argument("--descriptions-module", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--nreq", type=int, default=60); ap.add_argument("--cap", type=int, default=30)
    ap.add_argument("--ncert-tcp", type=int, default=0); ap.add_argument("--ncert-udp", type=int, default=0)
    o = run(ap.parse_args())
    print("list", o["list_sha256"]); print("cert units (counts only)", o["cert_units_count_only"])
    for s, v in o["strata"].items(): print(s, "M =", v["M"])
    for s, v in o["stats"].items(): print(s, v)
