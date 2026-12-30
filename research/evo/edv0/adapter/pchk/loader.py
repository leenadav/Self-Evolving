"""The engine's SOURCE loader for the protocol checker path (PROTOCOL_CHECKER_RULE A1/A2, CF condition 2: the code that feeds seeds and the confirmation base to the
engine; the test maker shares no code with it). Reading and counting only: it parses the registered dev traffic and Baselines' split.json, keeps SEL-DESIGN positive rows,
and returns per family token the distinct TRAIN-HALF originals as (transport, bytes), with a drop count for every row or message it does not pass on.

Closed source list (rule A2 item 3): every byte comes from rows of traffic_dev a2e48364 whose label token is a SEL-DESIGN token; a SEL-FINAL row is refused and counted; rows
of any other label (reserve, '!' outcome rows) are not read into items and only counted. No test-half message is returned (it is counted only). Messages byte-equal to a
SEL-FINAL message (the KH's yes/no answers, supplied after the freeze) are dropped by drop_final_equal and counted per family. Nothing here names a family: tokens only.
Note: every row of the dev file is PARSED (json, label hash) so that it can be counted; a SEL-FINAL or other-label row is never kept and its hex is never decoded."""
import hashlib
import json

from adapter.pchk.config import SEL_DESIGN, SEL_FINAL, SPLIT_SHA8, TRAFFIC_SHA256


def read_item(path):
    with open(path, "rb") as f:
        return f.read()


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def msg_digest(data):
    return hashlib.sha256(data).hexdigest()


def rows_of(raw):
    """The traffic bytes -> list of row dicts. The registered sha256 of the file is checked first."""
    if hashlib.sha256(raw).hexdigest() != TRAFFIC_SHA256:
        raise SystemExit("traffic file sha256 is not the registered dev traffic: refused")
    return [json.loads(line) for line in raw.split(b"\n") if line.strip()]


def split_of(raw):
    """split.json bytes -> {token: {'message_unit': {...}, 'unit_half': {...}}}. Its sha256 must start with the registered prefix."""
    if not hashlib.sha256(raw).hexdigest().startswith(SPLIT_SHA8):
        raise SystemExit("split.json is not the registered split: refused")
    return json.loads(raw)


def load(rows, split):
    """-> (items, counts). items[token] = sorted list of (transport, bytes), distinct train-half originals of that SEL-DESIGN family.
    counts[token] = dict(rows, distinct, train, test, unsplit); counts['_all'] = dict(rows, final_refused, other_label, design_rows)."""
    items = {t: {} for t in SEL_DESIGN}
    cnt = {t: dict(rows=0, distinct=0, train=0, test=0, unsplit=0) for t in SEL_DESIGN}
    allc = dict(rows=len(rows), final_refused=0, other_label=0, design_rows=0)
    seen = {t: set() for t in SEL_DESIGN}
    for r in rows:
        t = tok(r["label"])
        if t in SEL_FINAL:
            allc["final_refused"] += 1
            continue
        if t not in SEL_DESIGN:
            allc["other_label"] += 1
            continue
        allc["design_rows"] += 1; cnt[t]["rows"] += 1
        data = bytes.fromhex(r["hex"]); d = msg_digest(data)
        if d in seen[t]:
            continue
        seen[t].add(d); cnt[t]["distinct"] += 1
        unit = split[t]["message_unit"].get(d)
        half = split[t]["unit_half"].get(unit) if unit is not None else None
        if half == "train":
            cnt[t]["train"] += 1; items[t][d] = (r["transport"], data)
        elif half == "test":
            cnt[t]["test"] += 1
        else:
            cnt[t]["unsplit"] += 1
    return {t: [items[t][d] for d in sorted(items[t])] for t in SEL_DESIGN}, dict(cnt, _all=allc)


def drop_final_equal(items, final_digests):
    """Drop messages byte-equal to a SEL-FINAL message (digest set from the KH's yes/no script). Returns (items, dropped per token)."""
    out, dropped = {}, {}
    for t, lst in items.items():
        keep = [m for m in lst if msg_digest(m[1]) not in final_digests]
        out[t], dropped[t] = keep, len(lst) - len(keep)
    return out, dropped


def confirm_base(items, family_token):
    """Train-half originals of the other 14 SEL-DESIGN families (the Y3 third of the confirmation draw), in token order."""
    return [(t, m) for t in SEL_DESIGN if t != family_token for m in items[t]]


def counts_line(counts, dropped=None):
    """One printable line per family token: rows, distinct, train, test, unsplit, final-equal dropped, train left (tokens and numbers only)."""
    lines = []
    for t in SEL_DESIGN:
        c = counts[t]; d = (dropped or {}).get(t, 0)
        lines.append("%s rows %d distinct %d train %d test %d unsplit %d final-equal dropped %d train left %d" % (t, c["rows"], c["distinct"], c["train"], c["test"], c["unsplit"], d, c["train"] - d))
    return lines
