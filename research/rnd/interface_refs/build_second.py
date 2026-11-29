"""E1 R-2nd reference: the removed Python reference engine (protocol-detector tag python-final, 5cb35d2), read-only,
answering the frozen interface inputs index, as {"input_id", "value"} rows (m1's second_implementation map).

  python3 -B build_second.py --index inputs.jsonl --cases cases.json --lab TRAFFIC_LAB --pf PYTHON_FINAL_TREE --out DIR

- pcap inputs: python-final's `analyze_pcap.py PATH --sessions --json --events-only`, the same argv the executor uses
  for the Go engine. The value is its stdout.
- Only the index's pcap inputs (5,193) are referenced: E1's inputs are the pcap lab inputs, and no replay case or
  replay answer reaches this file.
- One row per index input, the same rows for every tree (CF conditions a, b).
- Near-oracle: the Go engine was built to parity with this reference, so on most inputs it agrees with the clean
  engine. The meta records how many values equal d0's answers."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def run_pcap(pf, path, timeout=120):
    with open(os.devnull, "rb") as dn:
        p = subprocess.run([sys.executable, "-B", os.path.join(pf, "analyze_pcap.py"), path, "--sessions", "--json",
                            "--events-only"], stdin=dn, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=pf,
                           timeout=timeout)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    for k in ("index", "cases", "lab", "pf", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--d0-answers")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    if sha_file(a.cases) != sha_file(os.path.join(a.pf, "migration", "fixtures", "cases.json")):
        raise SystemExit("the index's cases file is not python-final's frozen cases file")
    rows = [json.loads(x) for x in open(a.index) if x.strip()]
    cases = {c["id"]: c for c in json.load(open(a.cases))["cases"]}
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, "second_implementation.jsonl")
    done = {}
    if os.path.exists(out + ".partial"):
        for x in open(out + ".partial"):
            r = json.loads(x)
            done[r["input_id"]] = r
    rows = [r for r in rows if r["kind"] == "pcap"]  # E1 inputs are the pcap lab inputs only; no replay answer is used
    pcaps = [r for r in rows if r["input_id"] not in done]
    for r in pcaps:
        if sha_file(os.path.join(a.lab, r["path"])) != r["sha256"]:
            raise SystemExit("capture changed: %s" % r["path"])
    rc_bad = 0
    with open(out + ".partial", "a") as part, concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run_pcap, a.pf, os.path.join(a.lab, r["path"])): r for r in pcaps}
        for f in concurrent.futures.as_completed(futs):
            r = futs[f]
            rc, val = f.result()
            row = {"input_id": r["input_id"], "value": val, "rc": rc}
            done[r["input_id"]] = row
            part.write(json.dumps(row) + "\n")
            part.flush()
    with open(out, "w") as g:
        for r in rows:
            if r["kind"] == "pcap":
                v = done[r["input_id"]]
                rc_bad += v["rc"] != 0
                g.write(json.dumps({"input_id": r["input_id"], "value": v["value"]}, sort_keys=True) + "\n")
            else:
                g.write(json.dumps({"input_id": r["input_id"], "value": canon(cases[r["case_id"]]["expected"])},
                                   sort_keys=True) + "\n")
    agree = None
    if a.d0_answers:
        d0 = {json.loads(x)["input_id"]: json.loads(x)["answer"] for x in open(a.d0_answers) if x.strip()}
        mine = {json.loads(x)["input_id"]: json.loads(x)["value"] for x in open(out)}
        agree = {"equal": sum(mine[k] == d0.get(k) for k in mine), "of": len(mine)}
    meta = {"schema": "interface-ref-second/1", "rows": len(rows), "index_sha256": sha_file(a.index),
            "cases_sha256": sha_file(a.cases), "source": "protocol-detector python-final 5cb35d2, read-only copy",
            "pcap_nonzero_rc": rc_bad, "agreement_with_d0": agree, "second_sha256": sha_file(out),
            "note": "near-oracle: the Go engine was built to parity with this reference"}
    with open(out + ".meta.json", "w") as g:
        json.dump(meta, g, indent=1, sort_keys=True)
    os.remove(out + ".partial")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
