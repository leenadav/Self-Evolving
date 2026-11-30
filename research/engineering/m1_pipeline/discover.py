"""Stage 2, discover: find inputs the target mishandles, from (a) abstention and failure values, (b) disagreement with each reference the arm allows.
Group them, split each group by a generic byte feature, rank by mass. Target-free."""
import collections
import json
import re
from m1_common import read_jsonl, read_logged
from extract import features, abstention_values, ABSTAIN_WORDS


MAX_CLUSTER_SHARE = 0.10


def load_reference_map(path):
    """A reference file is JSONL rows {input_id, value}. Labels use `label`, a second implementation uses `value`."""
    m = {}
    for r in read_jsonl(path):
        m[str(r["input_id"])] = str(r.get("value", r.get("label")))
    return m


VOCAB_MIN_SUPPORT = 3  # a reference value seen on fewer inputs has no learned mapping (a value seen once would map to the target's own answer for that input)


def vocabulary_map(proj, ref, abst_vals=frozenset()):
    """The reference may speak another vocabulary than the target's projection. Map each reference value to the target's modal value
    for it; a value maps only when that modal share is at least 0.5 (otherwise the vocabularies are not alignable and no disagreement is claimed). A value needs VOCAB_MIN_SUPPORT inputs."""
    by = collections.defaultdict(collections.Counter)
    for iid, rv in ref.items():
        if iid in proj:
            by[rv][proj[iid]] += 1
    mp = {}
    for rv, c in by.items():
        pv, n = c.most_common(1)[0]
        if sum(c.values()) >= VOCAB_MIN_SUPPORT and n / float(sum(c.values())) >= 0.5:
            if pv in abst_vals and not ABSTAIN_WORDS.search(rv):
                pv = "a non-abstention class for reference value '%s'" % rv  # the target never says anything but 'abstain' for this reference value
            mp[rv] = pv
    return mp


TOKEN = re.compile(r"[A-Za-z0-9]+")
ALIGN_MIN_GROUP = 5        # a projection slot value is judged only when at least this many inputs carry it, and at least this many do not
ALIGN_INSIDE = 0.8         # a reference token is characteristic of a slot value when it occurs in at least this share of the reference values of the inputs carrying it ...
ALIGN_OUTSIDE = 0.5        # ... and in at most this share of the reference values of the others


def _tokens(text):
    return tuple(t.lower() for t in TOKEN.findall(str(text)))


def projection_slots(value):
    """Split a projection into slots {name: token tuple}. A JSON object or list gives one slot per scalar leaf, named by its path; any other
    projection gives one slot per whitespace-separated word, named by its position. Target-free: names come from the data's own structure."""
    out = {}
    try:
        obj = json.loads(value)
    except (ValueError, TypeError):
        obj = None
    if isinstance(obj, (dict, list)):
        def walk(o, path):
            if isinstance(o, dict):
                for k in sorted(o):
                    walk(o[k], path + "/" + str(k))
            elif isinstance(o, list):
                for i, x in enumerate(o):
                    walk(x, path + "/" + str(i))
            elif o is not None:
                t = _tokens(o)
                if t:
                    out[path or "/"] = t
        walk(obj, "")
    else:
        for i, w in enumerate(str(value).split()):
            t = _tokens(w)
            if t:
                out["word%d" % i] = t
    return out


def learn_alignment(proj, ref):
    """Which reference tokens characterise each projection slot value, learned from the inputs only (no labels of any target are known).
    For a slot value carried by a group of inputs, a token is characteristic when it is in at least ALIGN_INSIDE of the group's reference values and at most
    ALIGN_OUTSIDE of the other inputs'. Returns ({(slot, value tokens): frozenset(characteristic tokens)}, {input id: reference token set, slot values})."""
    ids = [i for i in sorted(ref) if i in proj and _tokens(ref[i])]
    lt = {i: set(_tokens(ref[i])) for i in ids}
    sl = {i: projection_slots(proj[i]) for i in ids}
    total = collections.Counter()
    for i in ids:
        total.update(lt[i])
    groups = collections.defaultdict(list)
    for i in ids:
        for slot, t in sl[i].items():
            groups[(slot, t)].append(i)
    n = len(ids)
    out = {}
    for g, members in sorted(groups.items()):
        if len(members) < ALIGN_MIN_GROUP or n - len(members) < ALIGN_MIN_GROUP:
            continue
        inside = collections.Counter()
        for i in members:
            inside.update(lt[i])
        chars = frozenset(tok for tok, c in inside.items()
                          if c / float(len(members)) >= ALIGN_INSIDE and (total[tok] - c) / float(n - len(members)) <= ALIGN_OUTSIDE)
        if chars:
            out[g] = chars
    return out, lt, sl


def alignment_mismatches(iid, learned):
    """Slots of input iid whose value's characteristic reference tokens are all absent from the input's reference value."""
    chars, lt, sl = learned
    if iid not in lt:
        return []
    return sorted(slot for slot, t in sl[iid].items() if (slot, t) in chars and not (chars[(slot, t)] & lt[iid]))


def bad_sets(iface, inputs, proj, refs, abst_vals):
    """Return {reason_key: set(input_ids)} where reason_key = (kind, reference, target_value, expected)."""
    bad = collections.defaultdict(set)
    for iid, _ in inputs:
        v = proj[iid]
        if v in abst_vals:
            bad[("abstention_cluster", "none", v, "")].add(iid)
    for rname, ref in refs.items():
        mp = vocabulary_map(proj, ref, abst_vals)
        aligned = learn_alignment(proj, ref)   # for references that speak another format than the projection (free text, versions, other layouts)
        for iid, _ in inputs:
            if iid not in ref:
                continue
            exp = mp.get(ref[iid])
            if exp is not None and exp != proj[iid]:
                bad[("reference_disagreement", rname, proj[iid], exp)].add(iid)
            elif exp is None:
                for slot in alignment_mismatches(iid, aligned):
                    bad[("reference_disagreement", rname, "a value in slot '%s' that the reference's words do not support" % slot,
                         "a value in slot '%s' that the reference's words support" % slot)].add(iid)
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
        same_value = [i for i in proj if proj[i] == key[2]] or sorted(proj)  # an alignment reason names a slot, not a projection value: the universe is every input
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
