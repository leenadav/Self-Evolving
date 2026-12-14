"""STRUCT-0 (DESIGN_STRUCT0.md rev 1): structure acquisition from labelled dev flows. Dev-only, opt-in, record-only, R.

Given the rows of ONE dev traffic file and a target label T, infers the structure of T's first client message (stable byte
positions with value clusters, length fields, length range, ASCII prefix) and a greedy conjunction of those predicates that keeps
every positive and removes negatives. Writes schema "structure/1". Reads only input_id, transport, hex, records and label of each
row; knows no family, port or spec. Python 3.9, standard library only.

  python3 -B research/evo/edv0/structure/struct0.py --traffic <dev.jsonl> --target T --out out.json
  python3 -B research/evo/edv0/structure/struct0.py --traffic <dev.jsonl> --all-labels --out-dir DIR
  python3 -B research/evo/edv0/structure/struct0.py --self-test"""
import argparse
import hashlib
import json
import os
import sys

SCHEMA = "structure/1"
SOURCE = "struct0: labelled dev flows of the target label"
# Fixed in DESIGN_STRUCT0.md section 3 before any committed result.
MIN_POS = 4
MAX_OFFSET = 64
ENUM_MAX, ENUM_MIN_COUNT = 4, 2
LF_MAX_OFFSET, LF_WIDTHS, LF_ADJ = 16, (1, 2, 4), (-4, 64)
LF_MIN_LENGTHS = 3
LEN_VALUES_MAX = 8
ASCII_SHARE = 0.9
FOLDS = 5
KEEP_KEYS = ("input_id", "transport", "hex", "records", "label")
REFUSED = ("_h.jsonl", "holdout", "task_source_sealed_7c3e", "m5_selection_sealed_2b9d", "baseline_prompts_fadbd58b34ae",
           "/srv/edv0", "research/evo/gate", "e2e1_hidden")
KIND_ORDER = {"length_field": 0, "const": 1, "enum": 2, "prefix": 3, "len_min": 4, "len_max": 4, "transport": 5}


class Refused(Exception):
    pass


def refuse_path(p):
    s = os.path.abspath(p)
    bad = [r for r in REFUSED if r in s]
    if bad:
        raise Refused("refused path %s (matches %s)" % (p, bad[0]))


def message(row):
    """The first client payload of a row: the first non-empty C record when records are given, else hex."""
    if row.get("records"):
        for d, h in row["records"]:
            if d == "C" and h:
                return bytes.fromhex(h)
        return b""
    return bytes.fromhex(row.get("hex") or "")


def load_rows(path):
    refuse_path(path)
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows.append({k: r[k] for k in KEEP_KEYS if k in r})
    return rows


def ids_sha(rows):
    return hashlib.sha256("\n".join(sorted(r["input_id"] for r in rows)).encode()).hexdigest()


# ---- inference -------------------------------------------------------------------------------------------------------------

def length_info(msgs):
    ls = sorted({len(m) for m in msgs})
    return {"min": ls[0], "max": ls[-1], "values": ls if len(ls) <= LEN_VALUES_MAX else None}


def positions(msgs):
    out = []
    for k in range(min(MAX_OFFSET, min(len(m) for m in msgs))):
        cnt = {}
        for m in msgs:
            cnt[m[k]] = cnt.get(m[k], 0) + 1
        vs = sorted(cnt)
        if len(vs) == 1:
            out.append({"offset": k, "kind": "const", "values": vs, "counts": [cnt[vs[0]]]})
        elif len(vs) <= ENUM_MAX and min(cnt.values()) >= ENUM_MIN_COUNT:
            out.append({"offset": k, "kind": "enum", "values": vs, "counts": [cnt[v] for v in vs]})
    return out


def read_field(m, k, w, order):
    """Integer value of the field, or None when the message is too short. order 'ber' reads a one-byte or 0x81/0x82 BER length."""
    if order == "ber":
        if len(m) <= k:
            return None
        b = m[k]
        if b < 0x80:
            return b, k + 1
        n = b - 0x80
        if n not in (1, 2) or len(m) < k + 1 + n:
            return None
        return int.from_bytes(m[k + 1:k + 1 + n], "big"), k + 1 + n
    if len(m) < k + w:
        return None
    return int.from_bytes(m[k:k + w], order), k + w


def field_matches(m, lf):
    r = read_field(m, lf["offset"], lf["width"], lf["order"])
    return r is not None and r[0] == len(m) - lf["adjust"]


def length_fields(msgs, consts):
    if len({len(m) for m in msgs}) < LF_MIN_LENGTHS:
        return []
    out = []
    lo, hi = LF_ADJ
    for k in range(LF_MAX_OFFSET):
        for w in LF_WIDTHS:
            for order in ("big", "little"):
                if w == 1 and order == "little":
                    continue
                adj = None
                for m in msgs:
                    r = read_field(m, k, w, order)
                    if r is None:
                        adj = None
                        break
                    c = len(m) - r[0]
                    if adj is None:
                        adj = c
                    elif c != adj:
                        adj = None
                        break
                if adj is not None and lo <= adj <= hi:
                    out.append({"offset": k, "width": w, "order": order, "adjust": adj})
        # BER: a length right after a const tag byte at k-1 (k >= 1).
        if k >= 1 and (k - 1) in consts:
            adj = None
            for m in msgs:
                r = read_field(m, k, 1, "ber")
                if r is None:
                    adj = None
                    break
                c = len(m) - r[0]
                if adj is None:
                    adj = c
                elif c != adj:
                    adj = None
                    break
            if adj is not None and lo <= adj <= hi and not any(
                    x["offset"] == k and x["width"] == 1 and x["adjust"] == adj for x in out):
                out.append({"offset": k, "width": 1, "order": "ber", "adjust": adj})
    return out


def _printable_share(m):
    return sum(1 for b in m if 32 <= b < 127 or b in (9, 10, 13)) / len(m) if m else 0.0


def ascii_info(msgs):
    if not all(m and _printable_share(m) >= ASCII_SHARE for m in msgs):
        return None
    pre = msgs[0]
    for m in msgs[1:]:
        i = 0
        while i < min(len(pre), len(m)) and pre[i] == m[i]:
            i += 1
        pre = pre[:i]
    toks = {}
    for m in msgs:
        t = m
        for d in (b" ", b"\r", b"\n"):
            t = t.split(d, 1)[0]
        toks[t] = toks.get(t, 0) + 1
    first = sorted(toks) if len(toks) <= ENUM_MAX else None
    return {"prefix_hex": pre.hex(), "first_token": [t.hex() for t in first] if first is not None else None}


def predicates(info):
    """Candidate predicates (DESIGN section 3 step 5), in a fixed order."""
    ps = [{"pred": "transport", "values": info["transport"]},
          {"pred": "len_min", "value": info["length"]["min"]},
          {"pred": "len_max", "value": info["length"]["max"]}]
    ps += [dict(lf, pred="length_field") for lf in info["length_fields"]]
    for p in info["positions"]:
        ps.append({"pred": p["kind"], "offset": p["offset"], "values": p["values"]})
    a = info["ascii"]
    if a and a["prefix_hex"]:
        ps.append({"pred": "prefix", "hex": a["prefix_hex"]})
    return ps


def holds(p, transport, m):
    k = p["pred"]
    if k == "transport":
        return transport in p["values"]
    if k == "len_min":
        return len(m) >= p["value"]
    if k == "len_max":
        return len(m) <= p["value"]
    if k == "length_field":
        return field_matches(m, p)
    if k in ("const", "enum"):
        return len(m) > p["offset"] and m[p["offset"]] in p["values"]
    if k == "prefix":
        return m.startswith(bytes.fromhex(p["hex"]))
    raise ValueError("unknown predicate %r" % k)


def _sort_key(p):
    return (KIND_ORDER[p["pred"]], p.get("offset", -1), json.dumps(p, sort_keys=True))


def greedy(ps, pos, neg):
    """pos/neg: [(transport, msg)]. Starts from the transport predicate; adds the predicate removing most matching negatives."""
    ps = [p for p in ps if all(holds(p, t, m) for t, m in pos)]
    chosen = [p for p in ps if p["pred"] == "transport"][:1]
    left = [x for x in neg if all(holds(p, *x) for p in chosen)]
    rest = sorted([p for p in ps if p not in chosen], key=_sort_key)
    while left:
        best, best_n = None, 0
        for p in rest:
            n = sum(1 for x in left if not holds(p, *x))
            if n > best_n:
                best, best_n = p, n
        if best is None:
            break
        chosen.append(best)
        rest.remove(best)
        left = [x for x in left if holds(best, *x)]
    return chosen, len(left)


def infer(pos_rows, neg_rows):
    """The structure/1 body (without target/cv) from positive and negative rows."""
    pos = [(r["transport"], message(r)) for r in pos_rows]
    neg = [(r["transport"], message(r)) for r in neg_rows]
    msgs = [m for _, m in pos]
    base = {"n_pos": len(pos), "n_neg": len(neg)}
    if len(pos) < MIN_POS:
        return dict(base, abstain="too_few")
    if not all(msgs):
        return dict(base, abstain="empty_message")
    info = {"transport": sorted({t for t, _ in pos}), "length": length_info(msgs), "positions": positions(msgs)}
    info["length_fields"] = length_fields(msgs, {p["offset"] for p in info["positions"] if p["kind"] == "const"})
    info["ascii"] = ascii_info(msgs)
    conj, fp = greedy(predicates(info), pos, neg)
    info.update(base, conjunction=conj, neg_fp=fp, separated=fp == 0, abstain=None)
    if not info["positions"] and not info["length_fields"] and not info["ascii"]:
        info["abstain"] = "no_structure"
    return info


def match_conj(conj, row):
    m = message(row)
    return all(holds(p, row["transport"], m) for p in conj)


def cross_validate(pos_rows, neg_rows):
    """Dev-only diagnostic: FOLDS folds of the positives, ordered by sha256(seed + input_id), seed = ids_sha(positives)."""
    if len(pos_rows) < FOLDS + MIN_POS - 1:
        return None
    seed = ids_sha(pos_rows)
    order = sorted(pos_rows, key=lambda r: hashlib.sha256((seed + r["input_id"]).encode()).hexdigest())
    hit = tot = 0
    for f in range(FOLDS):
        test = order[f::FOLDS]
        train = [r for i, r in enumerate(order) if i % FOLDS != f]
        b = infer(train, neg_rows)
        tot += len(test)
        if b.get("abstain"):
            continue
        hit += sum(1 for r in test if match_conj(b["conjunction"], r))
    return {"folds": FOLDS, "recall": [hit, tot]}


def structure(rows, target, cv=True):
    pos = [r for r in rows if r.get("label") == target]
    neg = [r for r in rows if r.get("label") != target]
    body = infer(pos, neg)
    out = {"schema": SCHEMA, "target": target, "inputs_sha256": ids_sha(pos) if pos else None}
    out.update(body)
    out["cv"] = cross_validate(pos, neg) if cv and not body.get("abstain") else None
    out["provenance"] = "acquired"
    out["source"] = SOURCE
    return out


def knowledge_record(s):
    """The adapter form (stage 2): no flat 'values' key, so it never enters the shared value list."""
    return {"kind": "structure", "payload": s, "provenance": "acquired", "source": SOURCE}


# ---- self-test -------------------------------------------------------------------------------------------------------------

def _row(i, label, payload, transport="tcp"):
    return {"input_id": "s%04d" % i, "transport": transport, "hex": payload.hex(), "label": label}


def synthetic_rows(seed=7):
    """Three made-up protocols (no real traffic): a binary one with a magic, a version enum and a 2-byte big-endian length field;
    a BER-like one; a text one. Negatives include truncated copies labelled !incomplete."""
    import random
    rnd = random.Random(seed)
    rows, i = [], 0
    for n in range(24):
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(4, 40)))
        m = b"\xab\xcd" + bytes([rnd.choice((1, 2))]) + (len(body) + 5).to_bytes(2, "big") + body
        rows.append(_row(i, "PA", m)); i += 1
        if n % 3 == 0:
            rows.append(_row(i, "!incomplete", m[:len(m) // 2])); i += 1
    for n in range(12):
        inner = bytes(rnd.randrange(256) for _ in range(rnd.randrange(3, 60)))
        m = b"\x30" + bytes([len(inner)]) + inner
        rows.append(_row(i, "PB", m, "udp")); i += 1
    for n in range(10):
        verb = rnd.choice((b"HELO", b"PING"))
        m = verb + b" " + bytes(rnd.choice(b"abcdefgh") for _ in range(rnd.randrange(3, 20))) + b"\r\n"
        rows.append(_row(i, "PC", m)); i += 1
    for n in range(40):
        m = bytes(rnd.randrange(256) for _ in range(rnd.randrange(2, 50)))
        rows.append(_row(i, "!unknown", m, rnd.choice(("tcp", "udp")))); i += 1
    rows.append(_row(i, "PD", b"\x01\x02\x03")); i += 1
    return rows


def self_test():
    rows = synthetic_rows()
    a = structure(rows, "PA")
    assert a["abstain"] is None and a["separated"], a
    assert {"offset": 3, "width": 2, "order": "big", "adjust": 0} in a["length_fields"], a["length_fields"]
    kinds = {(p["offset"], p["kind"]) for p in a["positions"]}
    assert (0, "const") in kinds and (1, "const") in kinds and (2, "enum") in kinds, kinds
    assert a["cv"]["recall"][0] == a["cv"]["recall"][1] == 24, a["cv"]
    b = structure(rows, "PB")
    assert any(x["order"] in ("ber", "big") and x["offset"] == 1 for x in b["length_fields"]), b["length_fields"]
    assert b["separated"] and b["transport"] == ["udp"], b
    c = structure(rows, "PC")
    assert c["ascii"] and set(c["ascii"]["first_token"]) == {b"HELO".hex(), b"PING".hex()}, c["ascii"]
    assert c["separated"], c
    d = structure(rows, "PD")
    assert d["abstain"] == "too_few" and d["cv"] is None
    # Ignored keys never change the output.
    scr = [dict(r, source="family-x case 7", family_case=True, split="dev", provenance="supplied") for r in rows]
    assert json.dumps(structure([{k: r[k] for k in KEEP_KEYS if k in r} for r in scr], "PA"), sort_keys=True) == \
        json.dumps(a, sort_keys=True)
    # Determinism under row order.
    assert json.dumps(structure(list(reversed(rows)), "PA"), sort_keys=True) == json.dumps(a, sort_keys=True)
    k = knowledge_record(a)
    assert "values" not in k["payload"] and k["provenance"] == "acquired"
    for p in ("/x/traffic_holdout.jsonl", "/mnt/project-files/task_source_sealed_7c3e/a.jsonl", "/y/e2e1_hidden_3/t.jsonl"):
        try:
            refuse_path(p)
            raise AssertionError("not refused: " + p)
        except Refused:
            pass
    print("struct0 self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traffic")
    ap.add_argument("--target")
    ap.add_argument("--all-labels", action="store_true", help="every non-! label with at least MIN_POS rows")
    ap.add_argument("--out")
    ap.add_argument("--out-dir")
    ap.add_argument("--no-cv", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.traffic or not (a.target or a.all_labels):
        ap.error("--traffic and --target (or --all-labels) are required")
    try:
        rows = load_rows(a.traffic)
        for p in (a.out, a.out_dir):
            if p:
                refuse_path(p)
    except Refused as e:
        print("struct0: %s" % e, file=sys.stderr)
        return 2
    if a.target:
        s = structure(rows, a.target, cv=not a.no_cv)
        text = json.dumps(s, sort_keys=True, indent=1)
        if a.out:
            with open(a.out, "w") as f:
                f.write(text + "\n")
        else:
            print(text)
        return 0
    if not a.out_dir:
        ap.error("--all-labels needs --out-dir")
    os.makedirs(a.out_dir, exist_ok=True)
    counts = {}
    for r in rows:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    labels = sorted(l for l, n in counts.items() if not l.startswith("!") and n >= MIN_POS)
    summary = []
    for i, lab in enumerate(labels):
        s = structure(rows, lab, cv=not a.no_cv)
        with open(os.path.join(a.out_dir, "L%02d.json" % (i + 1)), "w") as f:
            json.dump(s, f, sort_keys=True, indent=1)
        summary.append({"id": "L%02d" % (i + 1), "n_pos": s["n_pos"], "abstain": s["abstain"], "neg_fp": s.get("neg_fp"),
                        "separated": s.get("separated"), "conj_len": len(s.get("conjunction") or []), "cv": s["cv"]})
    with open(os.path.join(a.out_dir, "labels_map.json"), "w") as f:
        json.dump({"L%02d" % (i + 1): lab for i, lab in enumerate(labels)}, f, indent=1)
    with open(os.path.join(a.out_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
