"""No-harm replay (UNI-1 step 3), unified path, FILETYPE-10: the one engine + the sample adapter + the pinned FILETYPE-10 run as a flagged plug-in.
    python3 filetype10_replay.py FT_ROOT SAMPLE OUT_DIR [--procs 4]
FT_ROOT = research/evo/edv0/adapter/filetype of Self-Evolving branch claude/project-thread-1x48nf at c8b5a0b (every .py pinned in learners/process/PINS_filetype.json).
SAMPLE = the re-drawn sample directory (rows.json + files/); rows.json must hash 9f3c5ff7 (REPLAY_FILETYPE.md rev 2.1). Runs `code10/run.py --sample SAMPLE --out OUT_DIR/result.json
--procs N`, the old path's own command. Confirmation OFF (K = 0). Writes OUT_DIR/manifest.jsonl; no file quotes a text."""
import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "unified")]
from adapter.sample import rows as R
from adapter.sample.config import CONFIG, ROWS_SHA, RESULT_SHA
from wire_sample import sample_engine

LABEL = "replay mode: confirmation off, so this does not show no-harm for the K>0 config"


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("ft_root", "sample", "out"):
        ap.add_argument(k)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args(argv)
    print(LABEL, flush=True)
    raw = R.read_item(os.path.join(a.sample, "rows.json"))
    if not R.rows_registered(raw, ROWS_SHA["filetype10"]):
        raise SystemExit("rows.json sha256 %s is not the registered %s: inputs not shown identical, refused" % (R.digest(raw)[:8], ROWS_SHA["filetype10"]))
    os.makedirs(a.out, exist_ok=False)
    out_json = os.path.join(a.out, "result.json"); t0 = time.time()
    eng = sample_engine(a.ft_root, a.sample, out_json, CONFIG, a.procs, say=lambda s: print(s, flush=True))
    eng.run([a.sample], random.Random(0))
    ln = eng.learners[0]
    line = {"tool": "filetype10_replay.py", "label": LABEL, "config_sha256": eng.cfg.sha(), "config": eng.cfg.as_dict(), "rows_sha256": R.digest(raw),
            "old_tree_unchanged_by_run": ln.unchanged(), "old_tree_files": len(ln.after), "questions_asked": 0, "emitted_rule_texts": len(eng.emitted),
            "output_sha256": R.digest(R.read_item(out_json)), "stored_result_prefix": RESULT_SHA["filetype10"], "seconds": round(time.time() - t0)}
    with open(os.path.join(a.out, "manifest.jsonl"), "a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({k: line[k] for k in ("config_sha256", "output_sha256", "old_tree_unchanged_by_run", "seconds")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
