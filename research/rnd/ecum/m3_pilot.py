"""E-CUM M3 pilot runner (M3_PILOT_SPEC.md): one run = one assembled chain variant under one representation.

  python3 -B m3_pilot.py run --asm ASSEMBLY_DIR --rep NAME --key KEY --out RUN_DIR [--irrelevant-log LOG] [--source]
  python3 -B m3_pilot.py health RUN_DIR      (pipeline health only: no cost, no D is printed)

--source runs the IRRELEVANT source chain (arm SELF only, no ORACLE). Otherwise the six arms run in the frozen order
FRESH, A0, SELF, SHUFFLED, IRRELEVANT, ORACLE, with ORACLE stores built from the synthetic logs by the
representation's builder. The assembly dir is m3_chain.py's output (spec.json, assembly_report.json, oracle_rows.json)
and is never written here; the run dir gets its own spec.json, ORACLE logs and stores, and the harness's run.

`health` reads the seal, the rows' bookkeeping fields and AUDIT_INPUT, and prints only: row count, arms, the trace
verdict, validity present, post_stop present, A0 store sha, the moved fraction and the SHUFFLED-degenerate count.
No cost, rank or D leaves this command."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accept_log as AL
import harness as H
import m3_chain as MC
import solver as SV

ARMS = ["FRESH", "A0", "SELF", "SHUFFLED", "IRRELEVANT", "ORACLE"]


def run(asm, rep, key_path, out, irrelevant_log=None, source=False):
    with open(os.path.join(asm, "spec.json")) as f:
        spec = json.load(f)
    with open(os.path.join(asm, "assembly_report.json")) as f:
        report = json.load(f)
    with open(os.path.join(asm, "oracle_rows.json")) as f:
        rows = json.load(f)["rows"]
    os.makedirs(out, exist_ok=True)
    if source:
        s = MC.write(out, spec, report, rows, rep, None, False, ["SELF"])
    else:
        s = MC.write(out, spec, report, rows, rep, irrelevant_log, True, ARMS)
    seal = H.run(s, AL.read_key(key_path), os.path.join(out, "run"))
    return {k: seal[k] for k in ("chain", "representation", "n_rows", "stopped_from_cycle", "audit_input_sha256")}


def health(run_dir):
    r = os.path.join(run_dir, "run")
    with open(os.path.join(r, "SEAL.json")) as f:
        seal = json.load(f)
    with open(os.path.join(r, "rows.jsonl")) as f:
        rows = [json.loads(x) for x in f]
    with open(os.path.join(r, "AUDIT_INPUT.json")) as f:
        doc = json.load(f)
    deg = seal.get("shuffled_degenerate", {})
    return {"chain": seal["chain"], "representation": seal["representation"], "n_rows": len(rows),
            "arms": sorted({x["arm"] for x in rows}),
            "trace_clean": all(x["access_trace"] and set(x["access_trace"]) <= set(SV.M3_ALLOWED) for x in rows),
            "validity_field": all("validity" in x for x in rows), "post_stop_field": all("post_stop" in x for x in rows),
            "a0_empty_store": all(x["received_store_sha256"] == MC.sha(b"") for x in rows if x["arm"] == "A0"),
            "hmac_ok": all(h["ok"] for h in seal["hmac_verify"]), "stopped_from_cycle": seal["stopped_from_cycle"],
            "moved_fraction_cycles": sorted(seal.get("shuffled_moved_fraction", {})),
            "shuffled_degenerate_cycles": sorted(k for k, v in deg.items() if v["degenerate"] and v["n_entries"]),
            "oracle_audit_entries": len(doc.get("oracle", [])), "audit_stores": len(doc["stores"])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("run_dir", nargs="?")
    ap.add_argument("--asm")
    ap.add_argument("--rep")
    ap.add_argument("--key")
    ap.add_argument("--out")
    ap.add_argument("--irrelevant-log")
    ap.add_argument("--source", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        print(json.dumps(run(a.asm, a.rep, a.key, a.out, a.irrelevant_log, a.source), sort_keys=True))
    elif a.cmd == "health":
        print(json.dumps(health(a.run_dir), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
