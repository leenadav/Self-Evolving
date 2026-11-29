#!/usr/bin/env python3
"""The exact M1 interface input set as one hashed list, and a per-input runner for any engine build.

Asked by the protocol falsifier (G-KO key holder), 2026-11-29: the trace detector's observability and 10 percent
cluster tests must use the same inputs the system receives. Target-free: no keys, knockout sites or sealed data.

  list  --lab TRAFFIC_LAB_DIR --cases CASES_JSON --out inputs.jsonl
        Every sealed:false row of the lab manifests (manifests whose name contains "sealed" are never opened,
        and sealed or unmarked rows are skipped exactly as lab_engine_adapter.stage_inputs skips them), one input
        per distinct capture file with every manifest row that names it, plus every frozen replay case.
        Prints the list's sha256 (also written to inputs.jsonl.sha256).
  run   --engine BIN --inputs inputs.jsonl --lab DIR --cases CASES_JSON --out answers.jsonl [--jobs N]
        The engine's answer for every input:
          pcap         BIN analyze PATH --sessions --json --events-only   (the adapter's executor; stdin /dev/null)
          replay_case  BIN replay --cases CASES_JSON --out TMP, answer = results[case id] in canonical JSON
        A case's answer does not depend on the other cases (checked by --check-single N, which replays N cases one
        at a time from one-case documents and compares).
  --self-test

Python 3.9, standard library only.
"""
import argparse
import concurrent.futures
import glob
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile

ANALYZE = ["analyze", "{input}", "--sessions", "--json", "--events-only"]
FORBIDDEN = ("sealed", "held_out", "heldout", "custody", "handoff", "baseline")


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def list_inputs(lab, cases_path):
    by_file, manifests = {}, []
    for m in sorted(glob.glob(os.path.join(lab, "manifest_*.jsonl"))):
        name = os.path.basename(m)
        if "sealed" in name.lower():
            continue  # never opened
        manifests.append({"manifest": name, "sha256": _sha_file(m)})
        with open(m) as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("sealed") is not False:
                    continue
                rel = os.path.normpath(os.path.join(r["dir"], r["file"]))
                if rel.startswith("..") or any(x in rel.lower() for x in FORBIDDEN):
                    raise SystemExit("refusing path %s (%s:%d)" % (rel, name, i))
                by_file.setdefault(rel, []).append({"manifest": name, "line": i})
    rows = []
    for rel in sorted(by_file):
        rows.append({"input_id": "lab/" + rel, "kind": "pcap", "path": rel, "sha256": _sha_file(os.path.join(lab, rel)),
                     "manifest_rows": by_file[rel], "argv": ["{engine}"] + ANALYZE})
    with open(cases_path, "rb") as f:
        raw = f.read()
    doc = json.loads(raw)
    for c in doc["cases"]:
        rows.append({"input_id": "case/" + c["id"], "kind": "replay_case", "case_id": c["id"], "case_kind": c["kind"],
                     "case_sha256": _sha(canon(c).encode()),
                     "argv": ["{engine}", "replay", "--cases", "{cases_json}", "--out", "{tmp}"],
                     "answer": "results[case_id] of the replay output, canonical JSON"})
    ids = [r["input_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate input ids"
    meta = {"lab_manifests": manifests, "cases_sha256": _sha(raw), "pcap_inputs": len(by_file),
            "pcap_manifest_rows": sum(len(v) for v in by_file.values()), "replay_cases": len(doc["cases"])}
    return rows, meta


def _run_pcap(engine, lab, row, timeout):
    argv = [engine if a == "{engine}" else (os.path.join(lab, row["path"]) if a == "{input}" else a) for a in row["argv"]]
    with open(os.devnull, "rb") as dn:
        p = subprocess.run(argv, stdin=dn, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    return {"input_id": row["input_id"], "rc": p.returncode, "stdout_sha256": _sha(p.stdout),
            "stderr_sha256": _sha(p.stderr), "answer": p.stdout.decode("utf-8", "replace")}


def replay_all(engine, cases_path):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "r.json")
        p = subprocess.run([engine, "replay", "--cases", cases_path, "--out", out], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode != 0:
            raise SystemExit("replay failed rc=%d: %s" % (p.returncode, p.stderr.decode()[-500:]))
        with open(out) as f:
            return json.load(f)["results"], p.stderr.decode().strip()


def check_single(engine, cases_path, results, n, seed=0):
    """Replay n cases one at a time (one-case documents) and compare with the full replay."""
    with open(cases_path) as f:
        doc = json.load(f)
    pick = random.Random(seed).sample(doc["cases"], min(n, len(doc["cases"])))
    bad = []
    with tempfile.TemporaryDirectory() as d:
        for c in pick:
            one = dict(doc, cases=[c])
            p1 = os.path.join(d, "one.json")
            with open(p1, "w") as f:
                json.dump(one, f)
            r1, _ = replay_all(engine, p1)
            if canon(r1.get(c["id"])) != canon(results.get(c["id"])):
                bad.append(c["id"])
    return len(pick), bad


def run(engine, inputs, lab, cases_path, out, jobs, timeout, n_single):
    # /mnt/project-files is mounted without exec: run a local, executable copy of the same bytes
    with tempfile.TemporaryDirectory() as d:
        local = os.path.join(d, "engine")
        with open(engine, "rb") as src, open(local, "wb") as dst:
            dst.write(src.read())
        os.chmod(local, 0o755)
        meta = _run(local, inputs, lab, cases_path, out, jobs, timeout, n_single)
    meta["engine_path"] = os.path.abspath(engine)
    with open(out + ".meta.json", "w") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
    return meta


def _run(engine, inputs, lab, cases_path, out, jobs, timeout, n_single):
    rows = [json.loads(x) for x in open(inputs)]
    with open(cases_path, "rb") as f:
        want = {r["case_id"]: r["case_sha256"] for r in rows if r["kind"] == "replay_case"}
        got = {c["id"]: _sha(canon(c).encode()) for c in json.loads(f.read())["cases"]}
    if want != got:
        raise SystemExit("the cases file does not match the input list")
    answers = {}
    pcaps = [r for r in rows if r["kind"] == "pcap"]
    for r in pcaps:
        if _sha_file(os.path.join(lab, r["path"])) != r["sha256"]:
            raise SystemExit("capture changed: %s" % r["path"])
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for a in ex.map(lambda r: _run_pcap(engine, lab, r, timeout), pcaps):
            answers[a["input_id"]] = a
    results, note = replay_all(engine, cases_path)
    for r in rows:
        if r["kind"] == "replay_case":
            ans = results.get(r["case_id"])
            text = canon(ans) if ans is not None else None
            answers[r["input_id"]] = {"input_id": r["input_id"], "rc": 0 if ans is not None else None,
                                      "stdout_sha256": _sha(text.encode()) if text else None, "answer": text}
    with open(out, "w") as f:
        for r in rows:
            f.write(canon(answers[r["input_id"]]) + "\n")
    single = check_single(engine, cases_path, results, n_single) if n_single else None
    meta = {"engine_sha256": _sha_file(engine), "inputs_sha256": _sha_file(inputs), "answers_sha256": _sha_file(out),
            "inputs": len(rows), "pcap_nonzero_rc": sum(1 for r in pcaps if answers[r["input_id"]]["rc"] != 0),
            "replay_note": note, "single_case_check": single and {"checked": single[0], "differ": single[1]}}
    return meta


def self_test():
    d = tempfile.mkdtemp(prefix="ii-test-")
    lab = os.path.join(d, "lab")
    os.makedirs(os.path.join(lab, "A", "x"))
    os.makedirs(os.path.join(lab, "sealed"))
    for i in range(3):
        with open(os.path.join(lab, "A", "x", "s%d.pcap" % i), "wb") as f:
            f.write(b"P%d" % i)
    rows = [{"sealed": False, "dir": "A/x", "file": "s0.pcap"}, {"sealed": False, "dir": "A/x", "file": "s1.pcap"},
            {"sealed": True, "dir": "A/x", "file": "s2.pcap"}, {"dir": "A/x", "file": "s2.pcap"}]
    with open(os.path.join(lab, "manifest_a.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    with open(os.path.join(lab, "manifest_b.jsonl"), "w") as f:
        f.write(json.dumps(rows[0]) + "\n")
    with open(os.path.join(lab, "manifest_c_sealed.jsonl"), "w") as f:
        f.write("not json: a sealed manifest is never opened\n")
    cases = os.path.join(d, "cases.json")
    with open(cases, "w") as f:
        json.dump({"schema": "x", "cases": [{"id": "stream/1", "kind": "stream"}, {"id": "datagram/2", "kind": "datagram"}]}, f)
    got, meta = list_inputs(lab, cases)
    ids = [r["input_id"] for r in got]
    assert ids == ["lab/A/x/s0.pcap", "lab/A/x/s1.pcap", "case/stream/1", "case/datagram/2"], ids
    assert len(got[0]["manifest_rows"]) == 2 and meta["pcap_manifest_rows"] == 3 and meta["pcap_inputs"] == 2
    # a fake engine: analyze echoes the file; replay answers every case with its id
    eng = os.path.join(d, "engine")
    with open(eng, "w") as f:
        f.write("#!%s\nimport json,sys\na=sys.argv[1:]\nif a[0]=='analyze':\n    sys.stdout.write(open(a[1]).read())\n"
                "else:\n    c=json.load(open(a[2]))['cases']\n    json.dump({'results':{x['id']:{'v':x['id']} for x in c}},"
                "open(a[4],'w'))\n" % sys.executable)
    os.chmod(eng, 0o755)
    inp = os.path.join(d, "inputs.jsonl")
    with open(inp, "w") as f:
        f.write("".join(canon(r) + "\n" for r in got))
    m = run(eng, inp, lab, cases, os.path.join(d, "answers.jsonl"), 2, 30, 2)
    ans = [json.loads(x) for x in open(os.path.join(d, "answers.jsonl"))]
    assert [a["answer"] for a in ans] == ["P0", "P1", canon({"v": "stream/1"}), canon({"v": "datagram/2"})], ans
    assert m["single_case_check"] == {"checked": 2, "differ": []} and m["pcap_nonzero_rc"] == 0, m
    print("interface inputs self-test: ok (open rows only, sealed manifest unopened, dedup by file, cases, runner)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("list")
    a.add_argument("--lab", required=True)
    a.add_argument("--cases", required=True)
    a.add_argument("--out", required=True)
    b = sub.add_parser("run")
    b.add_argument("--engine", required=True)
    b.add_argument("--inputs", required=True)
    b.add_argument("--lab", required=True)
    b.add_argument("--cases", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    b.add_argument("--timeout", type=float, default=120)
    b.add_argument("--check-single", type=int, default=50)
    ns = ap.parse_args(argv)
    if ns.self_test:
        return self_test()
    if ns.cmd == "list":
        rows, meta = list_inputs(ns.lab, ns.cases)
        with open(ns.out, "w") as f:
            f.write("".join(canon(r) + "\n" for r in rows))
        meta["inputs_sha256"] = _sha_file(ns.out)
        meta["inputs"] = len(rows)
        with open(ns.out + ".sha256", "w") as f:
            f.write(meta["inputs_sha256"] + "\n")
        with open(ns.out + ".meta.json", "w") as f:
            json.dump(meta, f, indent=1, sort_keys=True)
        print(json.dumps({k: meta[k] for k in ("inputs", "pcap_inputs", "pcap_manifest_rows", "replay_cases",
                                                 "inputs_sha256")}, sort_keys=True))
    elif ns.cmd == "run":
        print(json.dumps(run(ns.engine, ns.inputs, ns.lab, ns.cases, ns.out, ns.jobs, ns.timeout, ns.check_single),
                         sort_keys=True))
    else:
        ap.print_help()
        return 2


if __name__ == "__main__":
    sys.exit(main())
