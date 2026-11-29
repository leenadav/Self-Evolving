#!/usr/bin/env python3
"""Launch the E1 R-none runs from the frozen E1_RUN_CONFIG.json: for each tree, system and seed, one harness_v2 run in its own mount and pid namespace (tmpfs over /mnt), one tree per run.
Operator tool; run by the Engineer on the PI's go. Writes nothing it scores.

  python3 e1_launch.py --config E1_RUN_CONFIG.json --work W --repo REPO_ENGINEERING_DIR --seeds-file F --out OUT [--parallel 3] [--reference-arm R-none] [--only tree_01:A0:0]"""
import argparse, concurrent.futures, hashlib, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def one(a, cfg, tree, system, seed, ref):
    work = os.path.join(a.work, tree)
    tag = "%s.%s.%s.s%d" % (tree, system, ref, seed)
    cdir = os.path.join(a.out, "configs")
    os.makedirs(cdir, exist_ok=True)
    cpath = os.path.join(cdir, tag + ".json")
    s = cfg["systems"][system]
    r = subprocess.run([sys.executable, os.path.join(HERE, "e1_runner.py"), "config", "--work", work, "--system", system, "--reference-arm", ref, "--program-dir", os.path.abspath(a.repo),
                        "--program-sha256", s["program_sha256"], "--seed", str(seed), "--budget", json.dumps(cfg["budget"])], capture_output=True, text=True)
    if r.returncode:
        return tag, "config refused: " + r.stderr[-300:]
    doc = json.loads(r.stdout)
    doc["arms"][0]["program_include"] = s["program_include"]
    json.dump(doc, open(cpath, "w"), indent=1, sort_keys=True)
    hroot = os.path.join(work, a.harness_dir)  # inside the tree's own 0700 work dir
    os.makedirs(hroot, mode=0o700, exist_ok=True)
    t0 = time.time()
    cmd = "mount -t tmpfs tmpfs /mnt && exec python3 -I -B %s run --config %s --arm %s --harness-root %s" % (a.harness, cpath, system, hroot)
    p = subprocess.run(["unshare", "-m", "-p", "-f", "--mount-proc", "sh", "-c", cmd], capture_output=True, text=True)
    runs = os.path.join(hroot, "runs")
    dirs = sorted(d for d in os.listdir(runs) if d.startswith(doc["run_id"] + "." + system + "." + ref + ".s%d" % seed)) if os.path.isdir(runs) else []
    dst = os.path.join(a.out, "runs", tag)
    if dirs:
        shutil.copytree(os.path.join(runs, dirs[-1]), dst, symlinks=True)
    open(os.path.join(a.out, "runs", tag + ".stdout"), "w").write(p.stdout + "\n--stderr--\n" + p.stderr)
    return tag, "exit %d, %.0f s, %s" % (p.returncode, time.time() - t0, "copied" if dirs else "NO RUN DIR")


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
    ap.add_argument("--exclude", action="append", help="tree:system:seed_index already run")
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    sd = json.load(open(a.seeds_file))
    for i, (s, salt) in enumerate(zip(sd["seeds"], sd["salts"])):
        assert hashlib.sha256(("e1-seed|%d|%d|%s" % (i, s, salt)).encode()).hexdigest() == cfg["seeds"]["commitments_sha256"][i], "seed %d does not match its commitment" % i
    os.makedirs(os.path.join(a.out, "runs"), exist_ok=True)
    jobs = [(t, s, sd["seeds"][i]) for i in range(3) for t in cfg["trees"] for s in ("A0", "A2") if (not a.only or "%s:%s:%d" % (t, s, i) in a.only) and "%s:%s:%d" % (t, s, i) not in (a.exclude or [])]
    log = open(os.path.join(a.out, "launch.log"), "a")
    with concurrent.futures.ThreadPoolExecutor(a.parallel) as ex:
        futs = [ex.submit(one, a, cfg, t, s, sd_, a.reference_arm) for t, s, sd_ in jobs]
        for f in concurrent.futures.as_completed(futs):
            tag, res = f.result()
            log.write("%s %s %s\n" % (time.strftime("%H:%M:%S"), tag, res))
            log.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
