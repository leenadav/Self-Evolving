#!/usr/bin/env python3
"""Launch the E1 R-none runs from the frozen E1_RUN_CONFIG.json: for each tree, system and seed, one harness_v2 run in its own mount and pid namespace (tmpfs over /mnt), one tree per run.
Operator tool; run by the Engineer on the PI's go. Writes nothing it scores.

  python3 e1_launch.py --config E1_RUN_CONFIG.json --work W --repo REPO_ENGINEERING_DIR --seeds-file F --out OUT [--parallel 3] [--reference-arm R-none] [--only tree_01:A0:0]"""
import argparse, concurrent.futures, hashlib, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_runner as R


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def attempt(a, cfg, tree, system, seed, idx, ref, hdir):
    work = os.path.join(a.work, tree)
    tag = "%s.%s.%s.s%d" % (tree, system, ref, idx)
    cdir = os.path.join(a.out, "configs")
    os.makedirs(cdir, exist_ok=True)
    cpath = os.path.join(cdir, tag + "." + hdir + ".json")
    s = cfg["systems"][system]
    r = subprocess.run([sys.executable, os.path.join(HERE, "e1_runner.py"), "config", "--work", work, "--system", system, "--reference-arm", ref, "--program-dir", os.path.abspath(a.repo),
                        "--program-sha256", s["program_sha256"], "--seed", str(seed), "--budget", json.dumps(cfg["budget"])], capture_output=True, text=True)
    if r.returncode:
        return tag, None, "config refused: " + r.stderr[-300:]
    doc = json.loads(r.stdout)
    doc["arms"][0]["program_include"] = s["program_include"]
    json.dump(doc, open(cpath, "w"), indent=1, sort_keys=True)
    pre_ok, pre_got, pre_bad = True, {}, []
    if ref != "R-none":  # CF condition: every reference file the arm receives is compared with its pin before and after the run; a mismatch invalidates the run
        eng = json.load(open(os.path.join(work, "targets", "tree", "engine.json")))
        pre_ok, pre_got, pre_bad = R.check_reference_pins(eng, ref, R.pins_for(cfg, ref))
        if not pre_ok:
            return tag, None, "config refused: reference pins differ before the run: " + "; ".join(pre_bad)
    hroot = os.path.join(work, hdir)  # inside the tree's own 0700 work dir
    os.makedirs(hroot, mode=0o700, exist_ok=True)
    t0 = time.time()
    cmd = "mount -t tmpfs tmpfs /mnt && exec python3 -I -B %s run --config %s --arm %s --harness-root %s" % (a.harness, cpath, system, hroot)
    p = subprocess.run(["unshare", "-m", "-p", "-f", "--mount-proc", "sh", "-c", cmd], capture_output=True, text=True)
    runs = os.path.join(hroot, "runs")
    pre = doc["run_id"] + "." + system + "." + ref + ".s0"  # the harness names the run by the index inside the config's one-element seeds list: always s0
    dirs = sorted(d for d in os.listdir(runs) if d.startswith(pre + "-")) if os.path.isdir(runs) else []
    ok, why = False, "no run dir"
    if dirs:
        rd = os.path.join(runs, dirs[-1])
        try:
            sm = json.load(open(os.path.join(rd, "summary.json")))
            bad = [x for x in sm.get("invalid_reasons", []) if "trace" in x or "researcher" in x or "steering" in x or "restart" in x]
            has = os.path.exists(os.path.join(rd, "out", "m1", "report.json"))
            ok = has  # re-run decided by the missing report alone (CF); a lost trace with a report is flagged, not re-run
            why = ("ok" if not bad else "report present, FLAG: " + "; ".join(bad)) if has else "no report" + ("; " + "; ".join(bad) if bad else "")
        except (OSError, ValueError) as e:
            why = "no summary: %s" % e
    if ref != "R-none" and dirs:
        rd = os.path.join(runs, dirs[-1])
        post_ok, post_got, post_bad = R.check_reference_pins(eng, ref, R.pins_for(cfg, ref))
        rec = {"reference_arm": ref, "pins": R.pins_for(cfg, ref), "received_sha256_before": pre_got, "received_sha256_after": post_got, "match": bool(pre_ok and post_ok), "problems": post_bad}
        json.dump(rec, open(os.path.join(rd, "reference_check.json"), "w"), indent=1, sort_keys=True)
        try:
            smp = os.path.join(rd, "summary.json")
            sm = json.load(open(smp))
            sm["reference_files_sha256"] = post_got
            sm["reference_pins_match"] = rec["match"]
            json.dump(sm, open(smp, "w"), indent=1, sort_keys=True)
        except (OSError, ValueError):
            pass
        if not rec["match"]:
            ok, why = False, "REFERENCE PIN MISMATCH: " + "; ".join(post_bad)
    return tag, (dirs and os.path.join(runs, dirs[-1])), "%s exit %d, %.0f s, %s" % ("VALID" if ok else "INVALID", p.returncode, time.time() - t0, why)


def one(a, cfg, tree, system, seed, idx, ref):
    out = []
    base = a.harness_dir if idx == 0 else "%s_s%d" % (a.harness_dir, idx)  # one harness root per seed index: the same run id twice in a root reads as a restart
    for n, hdir in enumerate([base] + ["%s_retry%d" % (base, k) for k in range(1, 0 if a.no_retry else a.max_attempts)][: 0 if a.no_retry else a.max_attempts - 1]):  # an invalid run (trace lost or no report) is re-run once in a fresh root, same seed
        tag, rd, res = attempt(a, cfg, tree, system, seed, idx, ref, hdir)
        out.append("[%s] %s" % (hdir, res))
        if res.startswith("VALID") or res.startswith("config refused") or "trace incomplete" not in res:  # retry only on no report plus the tracer error (CF)
            break
    return tag, " | ".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--harness", required=True)
    ap.add_argument("--seeds-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--harness-dir", default="harness", help="a fresh dir name per attempt: a refused attempt stays on record and must not look like a restart")
    ap.add_argument("--reference-arm", default="R-none")
    ap.add_argument("--only", action="append", help="tree:system:seed_index")
    ap.add_argument("--max-attempts", type=int, default=3, help="attempts per cell in this call (CF: at most 3 in all, counting earlier attempts)")
    ap.add_argument("--no-retry", action="store_true", help="this run is itself the one allowed re-run of an earlier invalid attempt")
    ap.add_argument("--exclude", action="append", help="tree:system:seed_index already run")
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    st = cfg["reference_arms"][a.reference_arm].get("status", "")
    if not (st.startswith("ACTIVE") or st.startswith("FROZEN")):
        raise SystemExit("reference arm %s is not active in this config: %s" % (a.reference_arm, st))
    sd = json.load(open(a.seeds_file))
    for i, (s, salt) in enumerate(zip(sd["seeds"], sd["salts"])):
        assert hashlib.sha256(("e1-seed|%d|%d|%s" % (i, s, salt)).encode()).hexdigest() == cfg["seeds"]["commitments_sha256"][i], "seed %d does not match its commitment" % i
    os.makedirs(os.path.join(a.out, "runs"), exist_ok=True)
    jobs = [(t, s, sd["seeds"][i], i) for i in range(3) for t in cfg["trees"] for s in ("A0", "A2") if (not a.only or "%s:%s:%d" % (t, s, i) in a.only) and "%s:%s:%d" % (t, s, i) not in (a.exclude or [])]
    log = open(os.path.join(a.out, "launch.log"), "a")
    with concurrent.futures.ThreadPoolExecutor(a.parallel) as ex:
        futs = [ex.submit(one, a, cfg, t, s, sd_, i, a.reference_arm) for t, s, sd_, i in jobs]
        for f in concurrent.futures.as_completed(futs):
            tag, res = f.result()
            log.write("%s %s %s\n" % (time.strftime("%H:%M:%S"), tag, res))
            log.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
