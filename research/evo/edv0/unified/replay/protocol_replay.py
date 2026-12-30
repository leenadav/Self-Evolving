"""No-harm replay (UNI-1 step 2), unified path: the one engine + the traffic adapter + Fable's learner plug-in on the SEL-DESIGN rows.
    python3 protocol_replay.py FABLE_DEV TRAFFIC SPLIT OUT [--procs 4] [--no-controls]
Same inputs, folds, menu and operating points as fable_b0.py 772bf462's design mode (REPLAY_PROTOCOL.md rev 2); writes OUT/result.json shaped as fable_b0's.
Never --final-pass: the adapter refuses every SEL-FINAL row at load, and this runner has no final mode. Confirmation stage OFF (K = 0)."""
import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "unified")]
from adapter.traffic import rows as R
from adapter.traffic.config import CONFIG, MENU, PROCS, SEL_DESIGN
from wire_traffic import traffic_engine
from learners.fable.plugin import pinned_ok, listing

LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("fable_dev", "traffic", "split", "out"):
        ap.add_argument(k)
    ap.add_argument("--procs", type=int, default=PROCS)
    ap.add_argument("--no-controls", action="store_true")
    a = ap.parse_args(argv)
    print(LABEL, flush=True)
    R.check_split(R.read_item(a.split).decode("utf-8"))
    os.makedirs(a.out, exist_ok=True)
    dst = os.path.join(a.out, "traffic_design.jsonl")
    data, kept, refused = R.filter_rows(R.read_item(a.traffic))
    with open(dst, "wb") as f:
        f.write(data)
    out_json = os.path.join(a.out, "learner_out.json")
    t0 = time.time(); before = listing(a.fable_dev)
    eng = traffic_engine(a.fable_dev, SEL_DESIGN, out_json, CONFIG, a.procs, controls=not a.no_controls, say=lambda s: print(s, flush=True))
    eng.run([dst], random.Random(0))
    ln = eng.learners[0]; after = listing(a.fable_dev)
    res_path = os.path.join(a.out, "result.json")
    with open(res_path, "w") as f:
        json.dump({MENU: ln.result}, f, indent=1, sort_keys=True)
    os.remove(out_json)
    needles = R.refused_needles(R.read_item(a.traffic)); hits = 0
    for name in sorted(os.listdir(a.out)):
        p = os.path.join(a.out, name)
        if os.path.isfile(p) and not name.startswith("traffic_"):
            text = open(p, encoding="utf-8", errors="replace").read()
            hits += sum(1 for n in needles if n in text)
    line = {"tool": "protocol_replay.py", "label": LABEL, "config_sha256": eng.cfg.sha(), "config": eng.cfg.as_dict(), "traffic_sha256": R.digest(R.read_item(a.traffic)),
            "design_input_sha256": R.digest(data), "rows_kept": kept, "rows_refused": refused, "split_sha256": R.digest(R.read_item(a.split)),
            "fable_pinned_mismatch": pinned_ok(a.fable_dev), "fable_dev_unchanged_by_run": before == after, "fable_dev_files": len(after), "emitted_rule_texts": len(eng.emitted), "questions_asked": 0, "scan_hits": hits,
            "output_sha256": R.digest(R.read_item(res_path)), "seconds": round(time.time() - t0)}
    with open(os.path.join(a.out, "manifest.jsonl"), "a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({k: line[k] for k in ("config_sha256", "output_sha256", "scan_hits", "seconds")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
