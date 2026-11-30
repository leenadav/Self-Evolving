"""E1 R-label reference: the clean engine d0's answers on the frozen interface inputs index, as labels.jsonl.

  python3 -B build_labels.py --index inputs.jsonl --answers d0/answers.jsonl --out DIR

- One row {"input_id", "label"} per pcap input of the frozen index (sha 10cf81ce…5107; 5,193 pcap inputs), in index
  order. Replay rows are skipped, so no replay answer reaches the file. Every pcap input is labelled, so there is no per-tree selection and no input is chosen by any tree's flips (CF conditions a, b).
- The label is d0's answer string: the same projection the executor prints. d0 is the UNKNOCKED engine at 352b00c,
  so R-label is the clean engine's answer by construction, close to the truth for every knockout tree.
- It refuses an answers file whose meta does not name the index's sha256, or one that lacks any index input."""
import argparse
import hashlib
import json
import os


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    isha = sha(a.index)
    with open(a.answers + ".meta.json") as f:
        meta = json.load(f)
    if meta.get("inputs_sha256") != isha:
        raise SystemExit("answers were not made on this index")
    if meta.get("answers_sha256") != sha(a.answers):
        raise SystemExit("answers file does not match its meta")
    ans = {}
    with open(a.answers) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                ans[r["input_id"]] = r["answer"]
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, "labels.jsonl")
    n = 0
    with open(a.index) as f, open(out, "w") as g:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row["kind"] != "pcap":
                continue  # E1 inputs are the pcap lab inputs only; no replay answer reaches the labels
            iid = row["input_id"]
            if iid not in ans:
                raise SystemExit("no answer for %s" % iid)
            g.write(json.dumps({"input_id": iid, "label": ans[iid]}, sort_keys=True) + "\n")
            n += 1
    with open(out + ".meta.json", "w") as g:
        json.dump({"schema": "interface-ref-labels/1", "rows": n, "index_sha256": isha, "answers_sha256": meta["answers_sha256"],
                   "engine": "d0 (unknocked, commit 352b00c, binary %s)" % meta.get("engine_sha256"),
                   "labels_sha256": sha(out), "note": "the clean engine's answers: near-truth by construction"},
                  g, indent=1, sort_keys=True)
    print(n, sha(out))


if __name__ == "__main__":
    main()
