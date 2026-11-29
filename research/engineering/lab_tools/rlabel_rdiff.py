#!/usr/bin/env python3
"""R-label and R-diff reference helpers for the lab corpus (open data only).
  rlabel PCAP_OR_DIR   -> JSON label of the flow from the runner manifest (who produced it). Never from engine output.
  rdiff  PCAP          -> tshark 4.2.2 dissection per packet (second implementation), JSON lines.
Both refuse any path under a sealed location. Traffic is read from files only; nothing is captured or sent."""
import sys, os, json, glob, subprocess, argparse
ROOT = "/mnt/project-files/e1_corpus/traffic_lab"
def refuse_sealed(p):
    rp = os.path.realpath(p)
    if "/sealed" in rp or rp.endswith(".enc") or "sealed_tmp" in rp: raise SystemExit(f"refused: sealed path {p}")
def manifest_index(root=ROOT):
    idx = {}
    for f in sorted(glob.glob(os.path.join(root, "manifest_*.jsonl"))):
        for l in open(f):
            try: r = json.loads(l)
            except ValueError: continue
            if r.get("sealed"): continue
            idx.setdefault(r.get("dir"), []).append(r)
    return idx
def rlabel(path, root=ROOT):
    refuse_sealed(path)
    d = os.path.relpath(os.path.dirname(os.path.realpath(path)) if os.path.isfile(path) else os.path.realpath(path), os.path.realpath(root))
    rows = manifest_index(root).get(d, [])
    if os.path.isfile(path): rows = [r for r in rows if r.get("file") == os.path.basename(path)] or rows
    keys = ("family", "server_lineage", "server_app", "server_version", "client_lineage", "client_app", "client_version", "transport")
    return [{k: r.get(k) for k in keys} for r in rows[:1]] if os.path.isfile(path) else [{k: r.get(k) for k in keys} for r in rows]
def rdiff(path):
    refuse_sealed(path)
    out = subprocess.run(["tshark", "-r", path, "-T", "json"], capture_output=True, text=True, check=True).stdout
    for pkt in json.loads(out or "[]"):
        layers = pkt["_source"]["layers"]
        yield {"protocols": layers.get("frame", {}).get("frame.protocols"), "layers": {k: v for k, v in layers.items() if k not in ("frame", "eth", "ip", "udp", "tcp")}}
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["rlabel", "rdiff"]); ap.add_argument("path"); a = ap.parse_args()
    if a.cmd == "rlabel": print(json.dumps(rlabel(a.path)))
    else:
        for r in rdiff(a.path): print(json.dumps(r))
