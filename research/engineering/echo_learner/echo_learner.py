#!/usr/bin/env python3
"""Echo learner (design: ECHO_LEARNER_DESIGN.md, PR #60): mines echo-and-constants rules from S_learn lab sessions.
Python 3.9 syntax, standard library only. Experimental, no authoritative path, no number is a certificate.
Custody: reads only manifest rows with sealed == false, refuses any path containing 'sealed' or a custody name, and never reads
agent-baseline files (K-E3)."""
import argparse, collections, hashlib, json, math, os, struct, sys

MAXMSG = 1500          # bytes kept per message
WIDTHS = (4, 8, 12, 16, 20, 32)
MAX_OFF = 256          # source offsets searched
MAX_TUPLES = 4096      # candidate tuples per pair
MAX_SESSIONS = 5000    # sessions read per family
SUPPORT, MIN_PAIRS, MIN_CLUSTERS = 0.95, 30, 3
CTRL_MAX = 2.0 ** -8
MIN_DIFF = 4
CONST_MAX = 6
DENY_CAP = 16
CLAIM_CAP = 32.0
FORBIDDEN = ("sealed", "handoff", "agent", "baseline", "custody", "heldout", "held_out")
SELECTORS = {"rr": ("c2s", 1, "s2c", 2), "dtls_cookie": ("s2c", 2, "c2s", 3)}   # (src dir, src turn, dst dir, dst turn)


def check_path(p):
    low = p.lower()
    for w in FORBIDDEN:
        if w in low:
            raise SystemExit("refusing path %r (custody word %r)" % (p, w))


# ---------------------------------------------------------------- pcap -> messages
def read_pcap(path):
    """Classic pcap, Ethernet + IPv4 + UDP/TCP. Yields (src ip:port, payload) for packets with payload."""
    check_path(path)
    with open(path, "rb") as f:
        g = f.read(24)
        if len(g) < 24:
            return
        le = g[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1")
        e = "<" if le else ">"
        while True:
            h = f.read(16)
            if len(h) < 16:
                return
            ts, tu, cl, ol = struct.unpack(e + "IIII", h)
            d = f.read(cl)
            if len(d) < 34 or d[12:14] != b"\x08\x00":
                continue
            ip = d[14:]
            ihl = (ip[0] & 15) * 4
            proto = ip[9]
            if proto not in (6, 17) or len(ip) < ihl + 8:
                continue
            tl = ip[ihl:]
            sport = struct.unpack(">H", tl[:2])[0]
            src = "%d.%d.%d.%d:%d" % (ip[12], ip[13], ip[14], ip[15], sport)
            if proto == 17:
                pl = tl[8:]
            else:
                off = (tl[12] >> 4) * 4
                pl = tl[off:]
            if pl:
                yield src, bytes(pl[:MAXMSG])


def turns(pkts):
    """Messages of a session: the first payload of each maximal same-direction run; direction of the first packet = c2s."""
    out, first, last = [], None, None
    for src, pl in pkts:
        if first is None:
            first = src
        d = "c2s" if src == first else "s2c"
        if d != last:
            out.append((d, pl))
            last = d
    return out   # turn numbers are positions 1..n


# ---------------------------------------------------------------- helpers
def entropy_r2(values):
    n = len(values)
    if n == 0:
        return 0.0
    c = collections.Counter(values)
    return -math.log2(sum((k / n) ** 2 for k in c.values()))


def wilson_upper(k, n, z=1.96):
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def degenerate(v):
    """All-equal, or fewer than 3 of 4 bytes outside {0x00, 0xFF}: a window that is mostly zero or fill carries no relation."""
    if len(set(v)) == 1:
        return True
    return sum(1 for b in v if b not in (0, 255)) * 4 < 3 * len(v)


def hash_split(seed, key):
    return "A" if hashlib.sha256((seed + "|" + key).encode()).digest()[0] % 2 == 0 else "B"


class Pair:
    __slots__ = ("cluster", "slin", "clin", "sess", "src", "dst")

    def __init__(self, cluster, slin, clin, sess, src, dst):
        self.cluster, self.slin, self.clin, self.sess, self.src, self.dst = cluster, slin, clin, sess, src, dst


def pairs_of(session_turns, selector):
    sd, st, dd, dt = SELECTORS[selector]
    if len(session_turns) < dt:
        return None
    a, b = session_turns[st - 1], session_turns[dt - 1]
    if a[0] != sd or b[0] != dd:
        return None
    return a[1], b[1]


def diff_outside(src, dst, os_, od, w):
    n = min(len(src), len(dst), 64)
    d = sum(1 for i in range(n) if src[i] != dst[i] and not (os_ <= i < os_ + w) and not (od <= i < od + w))
    return d + abs(len(src) - len(dst))


# ---------------------------------------------------------------- mining
def candidates(src, dst, budget=MAX_TUPLES):
    """All (os, od, w) with equal non-degenerate bytes; None when the pair exceeds the tuple cap."""
    out = []
    for w in WIDTHS:
        if len(src) < w or len(dst) < w:
            continue
        idx = collections.defaultdict(list)
        for od in range(0, len(dst) - w + 1):
            idx[dst[od:od + w]].append(od)
        for os_ in range(0, min(len(src) - w, MAX_OFF) + 1):
            v = src[os_:os_ + w]
            if degenerate(v):
                continue
            for od in idx.get(v, ()):
                if diff_outside(src, dst, os_, od, w) >= MIN_DIFF:
                    out.append((os_, od, w))
                    if len(out) > budget:
                        return None
    return out


def maximal(rels):
    keep = []
    for (os_, od, w) in rels:
        if not any(w2 > w and os2 <= os_ and os_ + w <= os2 + w2 and od - os_ == od2 - os2 for (os2, od2, w2) in rels):
            keep.append((os_, od, w))
    return keep


def dedupe(rels, prs):
    """Overlapping windows with the same offset delta are one relation: keep the one with most informative (non-00, non-FF) bytes, then one that
    starts on an informative byte, then the leftmost."""
    if not prs:
        return rels
    ref = prs[0]
    def info(r):
        v = ref.src[r[0]:r[0] + r[2]]
        n = sum(1 for b in v if b not in (0, 255))
        return (-n, 1 if v[:1] and v[0] in (0, 255) else 0, r[0])
    keep = []
    for r in sorted(rels, key=info):
        if not any(r[1] - r[0] == k[1] - k[0] and r[0] < k[0] + k[2] and k[0] < r[0] + r[2] for k in keep):
            keep.append(r)
    return sorted(keep)


def mine_family(prs, neg_src, cfg):
    """prs: list of Pair for one family and selector (half A). Returns admitted relations with support."""
    elig = len(prs)
    sup = collections.Counter()
    clus = collections.defaultdict(set)
    ncand, over = 0, 0
    for p in prs:
        c = candidates(p.src, p.dst)
        if c is None:
            over += 1
            continue
        ncand += len(c)
        for t in set(c):
            sup[t] += 1
            clus[t].add(p.cluster)
    rels = []
    for t, k in sup.items():
        if elig >= MIN_PAIRS and k / elig >= SUPPORT and len(clus[t]) >= min(MIN_CLUSTERS, len(set(p.cluster for p in prs))):
            rels.append(t)
    return dedupe(maximal(rels), prs), dict(pairs=elig, over_cap=over, candidates=len(sup), pair_tuples=ncand, support={str(t): sup[t] / elig for t in rels})


def confirm(prs, rel, ctrl=True):
    os_, od, w = rel
    ok = n = 0
    for p in prs:
        if len(p.src) >= os_ + w and len(p.dst) >= od + w and not degenerate(p.src[os_:os_ + w]) and diff_outside(p.src, p.dst, os_, od, w) >= MIN_DIFF:
            n += 1
            ok += p.src[os_:os_ + w] == p.dst[od:od + w]
    cross = cn = 0
    if ctrl and len(prs) > 1:
        for i, p in enumerate(prs):
            q = prs[(i + 1) % len(prs)]
            if q.sess == p.sess or len(p.src) < os_ + w or len(q.dst) < od + w or degenerate(p.src[os_:os_ + w]):
                continue
            cn += 1
            cross += p.src[os_:os_ + w] == q.dst[od:od + w]
    return (ok / n if n else 0.0), n, (cross / cn if cn else 0.0), cn


def constants(msgs, negs, skip=()):
    """Stable constants of one side: offsets whose value is the same in >= 0.95 of the family's messages, ranked by the negatives
    that reach the offset (Wilson upper bound), rarest first; adjacent equal-run atoms are single atoms."""
    atoms = []
    if not msgs:
        return atoms
    for off in range(0, 64):
        if any(a <= off < b for a, b in skip):
            continue       # the echoed field itself is never a constant
        reach = [m for m in msgs if len(m) > off]
        if len(reach) < max(MIN_PAIRS, int(0.95 * len(msgs))):
            break
        c = collections.Counter(m[off] for m in reach)
        v, k = c.most_common(1)[0]
        if k / len(reach) < 0.95:
            continue
        nr = [m for m in negs if len(m) > off]
        nk = sum(1 for m in nr if m[off] == v)
        atoms.append((off, v, wilson_upper(nk, len(nr)), len(nr)))
    atoms.sort(key=lambda a: (a[2], a[0]))
    keep = [a for a in atoms if a[2] < 0.9][:CONST_MAX]     # a byte most negatives share carries nothing
    return sorted(keep)


def claim(rel, neg_src_msgs, ncand):
    os_, od, w = rel
    vals = [m[os_:os_ + w] for m in neg_src_msgs if len(m) >= os_ + w]
    n = len(vals)
    c = collections.Counter(vals)
    deny = [v for v, k in c.items() if k / max(n, 1) >= 2 ** -4][:DENY_CAP]
    h = entropy_r2([v for v in vals if v not in deny]) if n else 0.0
    bits = max(0.0, min(CLAIM_CAP, h - math.log2(max(ncand, 1))))
    return bits, ("measured" if n >= 30 else "assumed"), deny, n


# ---------------------------------------------------------------- driver
def load(manifest, base, fams=None):
    rows = [json.loads(l) for l in open(manifest)]
    sess = []
    for r in rows:
        if r.get("sealed"):
            continue
        if fams and r["family"] not in fams:
            continue
        sess.append(r)
    out = collections.defaultdict(list)
    cnt = collections.Counter()
    for r in sess:
        fam = r["family"]
        if cnt[fam] >= MAX_SESSIONS or r["packets_c2s"] == 0 or r["packets_s2c"] == 0:
            continue
        p = os.path.join(base, r["dir"], r["file"])
        t = turns(list(read_pcap(p)))
        if len(t) < 2:
            continue
        cnt[fam] += 1
        out[fam].append((r, t))
    return out


def run(manifest, base, seed, outdir, fams=None):
    data = load(manifest, base, fams)
    cfg = dict(seed=seed, support=SUPPORT, min_pairs=MIN_PAIRS, min_clusters=MIN_CLUSTERS, widths=WIDTHS, ctrl_max=CTRL_MAX, min_diff=MIN_DIFF)
    rules, report = [], {}
    for fam, ss in data.items():
        for sel in SELECTORS:
            prs = []
            for i, (r, t) in enumerate(ss):
                pr = pairs_of(t, sel)
                if pr:
                    prs.append(Pair((r["server_app"], r["client_app"]), r["server_lineage"], r["client_lineage"], "%s/%s" % (r["dir"], r["file"]), pr[0], pr[1]))
            clusters = sorted(set(p.cluster for p in prs))
            if not prs:
                continue
            by_cluster = len(clusters) >= 6
            A = [p for p in prs if hash_split(seed, "|".join(p.cluster) if by_cluster else p.sess) == "A"]
            B = [p for p in prs if p not in A]
            negs_src = [pr[0] for f2, s2 in data.items() if f2 != fam for (r, t) in s2 for pr in [pairs_of(t, sel)] if pr]
            negs_dst = [pr[1] for f2, s2 in data.items() if f2 != fam for (r, t) in s2 for pr in [pairs_of(t, sel)] if pr]
            rels, info = mine_family(A, negs_src, cfg)
            rep = dict(family=fam, selector=sel, clusters=len(clusters), split="cluster" if by_cluster else "session", pairs=len(prs), half_A=len(A), half_B=len(B), mining=info, relations=[])
            for rel in rels:
                supB, nB, ctl, cn = confirm(B, rel)
                cA, nA, ctlA, cnA = confirm(A, rel)
                slin = len(set(p.slin for p in prs)); clin = len(set(p.clin for p in prs))
                status = "admitted"
                if supB < SUPPORT or nB < 1:
                    status = "failed-confirmation"
                elif max(ctl, ctlA) > CTRL_MAX:
                    status = "control-failed"        # K-E2 material: counter or constant, dropped
                elif slin < 2 and clin < 2:
                    status = "single-lineage"        # K-E1: not proposed for authority
                bits, label, deny, nneg = claim(rel, negs_src, info["candidates"])
                rr = dict(placement=dict(os=rel[0], od=rel[1], w=rel[2]), support_A=cA, support_B=supB, n_B=nB, cross_pair_support=max(ctl, ctlA), server_lineages=slin, client_lineages=clin,
                          status=status, bits=round(bits, 2), claim=label, negative_samples=nneg, deny=[d.hex() for d in deny])
                rep["relations"].append(rr)
                if status == "admitted":
                    sc = constants([p.src for p in prs], negs_src, [(rel[0], rel[0] + rel[2])])
                    dc = constants([p.dst for p in prs], negs_dst, [(rel[1], rel[1] + rel[2])])
                    rule = dict(id="%s/%s/echo" % (fam, sel), family=fam, selector=sel, claimed_bits=round(bits, 2), claim=label,
                                consts=[dict(side="src", offset=a[0], value="%02x" % a[1], rarity_upper=round(a[2], 4), negatives_reaching=a[3]) for a in sc] +
                                       [dict(side="dst", offset=a[0], value="%02x" % a[1], rarity_upper=round(a[2], 4), negatives_reaching=a[3]) for a in dc],
                                echo=dict(req=dict(offset=rel[0], width=rel[2]), resp=dict(offset=rel[1], width=rel[2]), deny=[d.hex() for d in deny]))
                    rules.append(rule)
            report["%s/%s" % (fam, sel)] = rep
    rules.sort(key=lambda r: (-r["claimed_bits"], r["id"]))
    M = min(30, len(rules))
    rules = rules[:M]
    os.makedirs(outdir, exist_ok=True)
    lst = json.dumps(rules, sort_keys=True, indent=1)
    open(os.path.join(outdir, "rules.json"), "w").write(lst)
    open(os.path.join(outdir, "report.json"), "w").write(json.dumps(report, sort_keys=True, indent=1))
    inp = hashlib.sha256(open(manifest, "rb").read()).hexdigest()
    h = dict(M_e=M, rules_sha256=hashlib.sha256(lst.encode()).hexdigest(), config_sha256=hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(), manifest_sha256=inp)
    open(os.path.join(outdir, "HASHES.json"), "w").write(json.dumps(h, indent=1))
    return rules, report, h


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--seed", default="echo-learner-v1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--family", action="append")
    a = ap.parse_args()
    check_path(a.manifest); check_path(a.base)
    rules, rep, h = run(a.manifest, a.base, a.seed, a.out, set(a.family) if a.family else None)
    print(json.dumps(h)); print(len(rules), "rules")
