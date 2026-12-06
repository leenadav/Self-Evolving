"""Development traffic sets -> one staged input set (evo-input/1 files, an M1 inputs index, M1 labels, a private family map).

Sources (open data only):
  * an e1_corpus loopback directory (`<family>/<name>.json`, rows with base64 turns);
  * a traffic-lab directory: only manifests whose file name has no forbidden part, only rows with `"sealed": false`, and never a path
    with a forbidden part. Nothing under a sealed name is opened.
Input ids are the first 32 hex digits of the sha256 of the input bytes, so they encode no family, source or batch (CF-11); identical
flows collapse to one input. Labels are written in the projection's own form (`identified <protocol>`), from the SUPPLIED table in
families.py, and only when every source of the input agrees."""
import base64
import glob
import hashlib
import json
import os

from adapter.protocol import families as F
from adapter.protocol import frames as FR

FORBIDDEN = ("sealed", "held_out", "heldout", "custody", "handoff", "baseline", "task_source", "m5_selection", "keyholder", "hidden")


class Refused(Exception):
    pass


def check_path(p):
    low = os.path.abspath(p).lower()
    for part in FORBIDDEN:
        if part in low:
            raise Refused("refusing a path with a forbidden part %r: %s" % (part, p))
    return p


def loopback_items(root):
    check_path(root)
    for fam in sorted(os.listdir(root)):
        d = os.path.join(root, fam)
        if not os.path.isdir(d):
            continue
        check_path(d)
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            check_path(f)
            with open(f, encoding="utf-8") as h:
                doc = json.load(h)
            row = doc.get("row") or {}
            transport = row.get("transport", "tcp")
            recs = [("C" if t["dir"] == "c2s" else "S", base64.b64decode(t["b64"])) for t in doc.get("turns", [])]
            if not recs:
                continue
            yield {"family": fam, "source": os.path.relpath(f, root), "bytes": FR.encode(transport, recs, 0), "transport": transport}


def lab_items(root, manifests=None):
    check_path(root)
    names = manifests or sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, "manifest_*.jsonl")))
    for name in names:
        try:
            mp = check_path(os.path.join(root, name))
        except Refused:
            continue  # a sealed or otherwise forbidden manifest is never opened
        with open(mp, encoding="utf-8") as h:
            for line in h:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("sealed") is not False or not row.get("dir") or not row.get("file"):
                    continue
                try:
                    p = check_path(os.path.join(root, row["dir"], row["file"]))
                except Refused:
                    continue
                if not os.path.isfile(p):
                    continue
                b = FR.pcap_to_input(p, row.get("client_side"))
                if b is None:
                    continue
                yield {"family": row.get("family"), "source": "%s:%s/%s" % (name, row["dir"], row["file"]), "bytes": b,
                       "transport": row.get("transport")}


def jsonl_items(path):
    """Development traffic rows {input_id, transport, hex, label, provenance, source} (the loop thread's dev_gaps format). hex is one
    client-to-server message; an optional "records": [["C"|"S", hex], ...] gives the whole flow. label is a detector family name."""
    check_path(path)
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            recs = [(d, bytes.fromhex(h)) for d, h in row["records"]] if row.get("records") else [("C", bytes.fromhex(row["hex"]))]
            label = row.get("label")
            it = {"family": "label:%s" % label if label else "label:none", "split": row.get("split"), "source": "%s:%s" % (os.path.basename(path), row.get("input_id")),
                  "bytes": FR.encode(row.get("transport", "tcp"), recs, int(row.get("server_port") or 0)), "transport": row.get("transport", "tcp")}
            if row.get("replay_options"):   # OBS-1 step B: a frozen config/hint case (supplied, R); refused unless the adapter's flag is on
                it["options"] = row["replay_options"]
            yield it


def items_for(path):
    """Dispatch one traffic-set path: a .jsonl file, a traffic-lab dir (it has manifest_*.jsonl) or an e1 loopback dir."""
    if os.path.isfile(path) and path.endswith(".jsonl"):
        return jsonl_items(path)
    if glob.glob(os.path.join(path, "manifest_*.jsonl")):
        return lab_items(path)
    return loopback_items(path)


OPTIONS_SUFFIX = ".options.json"   # sidecar of an input file replayed with session options; never listed in index.jsonl


def stage(items, workdir):
    """Write workdir/inputs/<id>.bin, inputs/index.jsonl, refs/labels.jsonl and private/meta.jsonl. Returns the meta rows."""
    ind, refs, priv = (os.path.join(workdir, x) for x in ("inputs", "refs", "private"))
    for d in (ind, refs, priv):
        os.makedirs(d, exist_ok=True)
    by = {}
    for it in items:
        opts = it.get("options")
        # an input replayed with session options is another input: its id hashes the options too (no options: the id as before)
        iid = hashlib.sha256(it["bytes"] + (b"\x00options:" + json.dumps(opts, sort_keys=True).encode() if opts else b"")).hexdigest()[:32]
        m = by.get(iid)
        if m is None:
            with open(os.path.join(ind, iid + ".bin"), "wb") as f:
                f.write(it["bytes"])
            m = by[iid] = {"input_id": iid, "families": [], "sources": [], "transport": it["transport"]}
            if opts:
                m["replay_options"], m["knowledge"] = dict(opts), "R, supplied (frozen config/hint parity case)"
                # M1 replays each input file in its own process (observe.py exec), where the in-process options registry is
                # empty: the options go beside the file so that replay uses them too (no options: no sidecar, as before)
                with open(os.path.join(ind, iid + ".bin" + OPTIONS_SUFFIX), "w") as f:
                    json.dump(opts, f, sort_keys=True)
        if it["family"] not in m["families"]:
            m["families"].append(it["family"])
        m["sources"].append(it["source"])
    rows = [by[k] for k in sorted(by)]
    with open(os.path.join(ind, "index.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps({"input_id": r["input_id"], "path": r["input_id"] + ".bin"}) + "\n")
    with open(os.path.join(refs, "labels.jsonl"), "w") as lf, open(os.path.join(priv, "meta.jsonl"), "w") as mf:
        for r in rows:
            exp = {F.expected(fam) for fam in r["families"]}
            r["expected"] = None
            r["labelled"] = False
            labels = {F.expected_projection(fam) for fam in r["families"]}
            r["label"] = None
            if len(exp) == 1 and len(labels) == 1:
                known, proto = exp.pop()
                if known:
                    r["labelled"], r["expected"] = True, proto
                    r["label"] = labels.pop()
                    if r["label"]:
                        lf.write(json.dumps({"input_id": r["input_id"], "label": r["label"]}) + "\n")
            mf.write(json.dumps(r, sort_keys=True) + "\n")
    return rows


def load_meta(workdir):
    with open(os.path.join(workdir, "private", "meta.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]
