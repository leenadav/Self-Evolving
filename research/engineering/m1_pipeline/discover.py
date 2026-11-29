"""Stage 2, discover: find inputs the target mishandles, from (a) abstention and failure values, (b) disagreement with each reference the arm allows.
Group them, split each group by a generic byte feature, rank by mass. Target-free."""
import collections
from m1_common import read_jsonl, read_logged
from extract import features, abstention_values, ABSTAIN_WORDS


MAX_CLUSTER_SHARE = 0.10


def load_reference_map(path):
    """A reference file is JSONL rows {input_id, value}. Labels use `label`, a second implementation uses `value`."""
    m = {}
    for r in read_jsonl(path):
        m[str(r["input_id"])] = str(r.get("value", r.get("label")))
    return m


def vocabulary_map(proj, ref, abst_vals=frozenset()):
    """The reference may speak another vocabulary than the target's projection. Map each reference value to the target's modal value
    for it; a value maps only when that modal share is at least 0.5 (otherwise the vocabularies are not alignable and no disagreement is claimed)."""
    by = collections.defaultdict(collections.Counter)
    for iid, rv in ref.items():
        if iid in proj:
            by[rv][proj[iid]] += 1
    mp = {}
    for rv, c in by.items():
        pv, n = c.most_common(1)[0]
        if n / float(sum(c.values())) >= 0.5:
            if pv in abst_vals and not ABSTAIN_WORDS.search(rv):
                pv = "a non-abstention class for reference value '%s'" % rv  # the target never says anything but 'abstain' for this reference value
            mp[rv] = pv
    return mp


def bad_sets(iface, inputs, proj, refs, abst_vals):
    """Return {reason_key: set(input_ids)} where reason_key = (kind, reference, target_value, expected)."""
    bad = collections.defaultdict(set)
    for iid, _ in inputs:
        v = proj[iid]
        if v in abst_vals:
            bad[("abstention_cluster", "none", v, "")].add(iid)
    for rname, ref in refs.items():
        mp = vocabulary_map(proj, ref, abst_vals)
        for iid, _ in inputs:
            if iid not in ref:
                continue
            exp = mp.get(ref[iid])
            if exp is not None and exp != proj[iid]:
                bad[("reference_disagreement", rname, proj[iid], exp)].add(iid)
    covered = set()
    for ref in refs.values():
        covered |= set(ref)
    for k in [k for k in bad if k[0] == "abstention_cluster"]:
        bad[k] -= covered  # a reference that speaks about an input either agrees with the abstention or reports it as a disagreement
        if not bad[k]:
            del bad[k]
    return bad


def split_by_feature(ids, data, universe_same_value, min_size=2):
    """Greedy cover: pick the byte feature with the best purity*coverage inside `ids` against `universe_same_value`, repeat on the rest."""
    feats = {i: features(data[i]) for i in universe_same_value}
    remaining = set(ids)
    out = []
    while remaining:
        cnt_in = collections.Counter()
        for i in remaining:
            for f in feats[i]:
                cnt_in[f] += 1
        cnt_all = collections.Counter()
        for i in universe_same_value:
            for f in feats[i]:
                cnt_all[f] += 1
        best, bs = None, 0.0
        for f, n in cnt_in.items():
            s = (n / float(cnt_all[f])) * (n / float(len(remaining)))
            if s > bs or (s == bs and best is not None and repr(f) < repr(best)):
                best, bs = f, s
        if best is None or cnt_in[best] < min_size:
            out.append((None, set(remaining)))
            break
        grp = {i for i in remaining if best in feats[i]}
        out.append((best, grp))
        remaining -= grp
    return out


def discover(iface, inputs, proj, data, refs, budget):
    named, vals = abstention_values(iface, proj)
    bad = bad_sets(iface, inputs, proj, refs, set(named))
    total = float(len(inputs)) or 1.0
    clusters = []
    for key, ids in sorted(bad.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        same_value = [i for i in proj if proj[i] == key[2]]
        for feat, grp in split_by_feature(ids, data, same_value):
            clusters.append({"reason": key, "feature": feat, "ids": sorted(grp), "mass": len(grp) / total})
    clusters.sort(key=lambda c: (-c["mass"], repr(c["reason"]), c["ids"][:1]))
    cap = max(1, int(total * MAX_CLUSTER_SHARE))
    kept = []
    for c in clusters:
        if len(c["ids"]) > cap:
            c["ids"] = c["ids"][:cap]  # prereg rev 2: a cluster holds at most 10 % of the inputs; keep the first ids in id order
            c["mass"] = len(c["ids"]) / total
            c["truncated"] = True
        s = set(c["ids"])
        if any(len(s & set(k["ids"])) / float(len(s | set(k["ids"]))) >= 0.5 for k in kept):
            continue  # a lower-ranked near-duplicate would count as spurious
        kept.append(c)
    return kept
