"""Data-plane performance probe of a built detector. Two measurements, reported apart and never summed:

  bench   the detector's own `bench` command (Feed loop of one stream Inspector, per flow: p50/p99 latency, allocations, allocated bytes)
          over the clone's standard workloads plus up to `max_extra` workloads cut from the given identified TCP inputs. This is local
          CPU work, not production end-to-end latency (the repository's BENCHMARK.md rule).
  replay  CPU seconds, wall seconds and peak RSS of the full analyzer replaying a fixed flow set (identified and unidentified flows
          alike), so the cost a new parser adds to traffic it does not match is visible too.

`compare(anchor, candidate)` gives the ratios a gate can read; it decides nothing."""
import json
import os
import resource
import subprocess
import tempfile
import time

from adapter.protocol import frames as FR
from adapter.protocol import observe as OB


def bench(artifact, workloads_path, extra=(), iterations=300, rounds=5, warmup=50, timeout=600):
    """workloads_path None: only the extra workloads (cut from dev flows), as on a go/-only tree."""
    doc = {"schema": 1, "source": "edv0 adapter: dev flows only", "workloads": []}
    if workloads_path:
        with open(workloads_path, encoding="utf-8") as f:
            doc = json.load(f)
    doc["workloads"] = list(doc["workloads"]) + list(extra)
    with tempfile.TemporaryDirectory(prefix="evo_perf_") as tmp:
        wp = os.path.join(tmp, "workloads.json")
        with open(wp, "w") as f:
            json.dump(doc, f)
        r = subprocess.run([artifact, "bench", "--workloads", wp, "--iterations", str(iterations), "--rounds", str(rounds), "--warmup", str(warmup)],
                           capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        return {"error": "bench failed: " + (r.stderr or r.stdout)[-800:]}
    cases = json.loads(r.stdout)["cases"]
    n = len(cases) or 1
    return {"ns_op": round(1000 * sum(c["flow"]["p50_us"] for c in cases.values()) / n, 1),
            "p99_ns": round(1000 * max(c["flow"]["p99_us"] for c in cases.values()), 1),
            "allocs_op": round(sum(c["allocs_per_flow"] for c in cases.values()) / n, 2),
            "bytes_op": round(sum(c["alloc_bytes_per_flow"] for c in cases.values()) / n, 1),
            "workloads": {k: {"p50_ns": round(1000 * v["flow"]["p50_us"], 1), "p99_ns": round(1000 * v["flow"]["p99_us"], 1),
                              "allocs": v["allocs_per_flow"], "bytes": v["alloc_bytes_per_flow"]} for k, v in sorted(cases.items())}}


def extra_workloads(items, raw_names, max_extra=8):
    """Bench workloads from identified TCP inputs: items [(id, evo-input bytes)], raw_names {id: the detector's raw client protocol name}.
    One workload per protocol name (the first input in id order), client bytes only, as the bench Inspector reads one direction."""
    out, seen = [], set()
    for iid, data in sorted(items):
        name = raw_names.get(iid)
        dec = FR.decode(data)
        if not name or name in seen or dec is None or dec[0] != "tcp":
            continue
        chunks = [p.hex() for d, p in dec[2] if d == "C" and p]
        if not chunks:
            continue
        seen.add(name)
        out.append({"name": "evo_%s" % name.replace("/", "_"), "chunks": chunks, "expected": name})
        if len(out) >= max_extra:
            break
    return out


def replay_cost(artifact, items, repeat=3):
    """Median over `repeat` runs of the child CPU seconds, wall seconds and peak RSS for replaying items (all flows)."""
    cases = [c for c in (FR.to_session_case(i, b) for i, b in items) if c is not None]
    runs = []
    for _ in range(repeat):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        t0 = time.time()
        OB.run_cases(artifact, cases)
        wall = time.time() - t0
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        runs.append((after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime, wall, after.ru_maxrss))
    runs.sort()
    cpu, wall, rss = runs[len(runs) // 2]
    return {"flows": len(cases), "cpu_s": round(cpu, 3), "wall_s": round(wall, 3), "cpu_us_per_flow": round(1e6 * cpu / max(len(cases), 1), 1),
            "maxrss_kb_children": max(r[2] for r in runs), "note": "includes the replay harness's JSON and hex decoding; compare anchor and candidate on the same set"}


def compare(anchor, cand):
    def ratio(a, b):
        return round(b / a, 3) if a else None
    out = {}
    for k in ("ns_op", "p99_ns", "allocs_op", "bytes_op"):
        if k in anchor.get("bench", {}) and k in cand.get("bench", {}):
            out[k + "_ratio"] = ratio(anchor["bench"][k], cand["bench"][k])
    if "replay" in anchor and "replay" in cand:
        out["replay_cpu_ratio"] = ratio(anchor["replay"]["cpu_us_per_flow"], cand["replay"]["cpu_us_per_flow"])
    return out
