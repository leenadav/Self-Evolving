#!/usr/bin/env python3
"""fable-b0: Fable's frozen learner (research/evo/edv0/fable_dev, unchanged) run on the SEL split of
edv0/phase2/sel/SPLIT.md, with the cross-family prior and every inner table restricted to SEL-DESIGN (dev, NOT COUNTED).

This file is the "one pinned patch" of SPLIT.md §2.4. It edits nothing in fable_dev/: it narrows what the learner can
see by narrowing the traffic file it is given and the target list it iterates.

  design   (default) the loader REFUSES every row whose label token is a SEL-FINAL token (SPLIT.md §2.6). The 15 SEL-DESIGN
           families are the targets, so the prior (every non-'!' label but the outer family) and the inner tables (the other
           SEL-DESIGN families) never see a SEL-FINAL row. '!' rows are not family-labelled and stay (SPLIT.md §4, N3).
  final    only with --final-pass RULE_SHA256 --rule RULE.md (the sha must match the file). For each SEL-FINAL family F
           separately, the universe is the design universe plus F's own rows (the other six are refused), the targets are
           SEL-DESIGN + F, and only F's outcome is kept: its picks come from inner tables over the 15 SEL-DESIGN families
           alone, and its prior excludes F itself (Engine.prior(exclude=(F,))), so no SEL-FINAL row is fitted except F's
           own training folds inside F's outer evaluation. The flag, the sha, the time and the code sha are logged.

Everything is fable_dev's own nested.run (conservative menu, Fable's registered operating points, curve and memorise
control) plus the shuffled-label control as run.py runs it. Output: result.json shaped like fable_dev's committed one
(opaque tokens only), filtered traffic files with their sha256, and one manifest line per run (SPLIT.md §2.5).

  python3 fable_b0.py --fable-dev DIR --traffic traffic_dev.jsonl --split SPLIT.md --out DIR [--procs 4] [--no-controls]
  python3 fable_b0.py ... --final-pass RULE_SHA256 --rule RULE.md
  python3 fable_b0.py ... --lsk-vocab DIR [--lsk-control shuffled]   (design only; see lsk_hook.py)

--lsk-vocab (LSK-HOOK, opt-in, dev only): a supplied vocabulary file per family is applied to that family's outer rules only;
picks are P4's. Without it, this file behaves exactly as P4 (fable_b0.py 772bf462).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

SEL_FINAL = ("0fb4af4a", "31e14d41", "f718933d", "1f744acf", "30bc3e44", "a478b456", "d3793acf")
SEL_DESIGN = ("0a12656f", "14df4932", "27db8e2f", "5804d612", "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d",
              "ba7bfb15", "cbe2275d", "d6f84577", "dcc94faf", "f07ca109", "fa10610a")
TRAFFIC_SHA256 = "a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"
MENU = "conservative"


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha(p):
    with open(p, "rb") as f:
        return sha_bytes(f.read())


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def check_split(split_path):
    """The token lists above must be the ones SPLIT.md names (both lists, in its §1 lines)."""
    text = open(split_path, encoding="utf-8").read()
    for name, toks in (("SEL-FINAL", SEL_FINAL), ("SEL-DESIGN", SEL_DESIGN)):
        line = next((ln for ln in text.splitlines() if ln.startswith("**%s (" % name)), None)
        if line is None:
            raise SystemExit("split file has no %s line: refused" % name)
        # the line may wrap; take the paragraph
        i = text.index(line)
        para = text[i:text.find("\n\n", i)]
        missing = [t for t in toks if t not in para]
        if missing:
            raise SystemExit("split file %s lacks %s: refused" % (name, missing))
    if set(SEL_FINAL) & set(SEL_DESIGN) or len(SEL_FINAL) + len(SEL_DESIGN) != 22:
        raise SystemExit("split lists overlap or do not cover 22 families: refused")
    return sha(split_path)


def filter_traffic(src, dst, keep_final=()):
    """Write the traffic file without the rows of every SEL-FINAL family not in keep_final (line bytes kept, order kept).
    Returns (sha256 of dst, rows kept, rows refused)."""
    raw = open(src, "rb").read()
    if sha_bytes(raw) != TRAFFIC_SHA256:
        raise SystemExit("traffic file sha256 is not the registered dev traffic: refused")
    refuse = set(SEL_FINAL) - set(keep_final)
    out, kept, refused = [], 0, 0
    for line in raw.split(b"\n"):
        if not line.strip():
            continue
        if tok(json.loads(line)["label"]) in refuse:
            refused += 1
            continue
        out.append(line)
        kept += 1
    data = b"\n".join(out) + b"\n"
    with open(dst, "wb") as f:
        f.write(data)
    return sha_bytes(data), kept, refused


def run_nested(fable_dev, traffic, targets, procs, controls, log, lsk=None):
    """fable_dev's nested.run on `traffic` with the target list narrowed to `targets` (opaque tokens). The registered-sha
    check is off because the file is a filtered copy; the copy's sha is recorded by the caller."""
    sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = list(targets)
    harness.TARGET_TOKENS = list(targets)
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == MENU)
    if lsk is not None:
        import lsk_hook
        lsk_hook.install(nested, lsk["vocab"], lsk["out"])
        lsk_hook.set_part("result")
    res = nested.run(traffic, engines, procs, check_sha=False, late=late, log=log)
    ctl = None
    if controls:
        if lsk is not None:
            lsk_hook.set_part("shuffled")
        ctl = nested.run(traffic, engines, procs, permute_seed=nested.PERMUTE_SEED, with_curve=False, check_sha=False,
                         log=lambda s: None, late=late)
    js = json.loads(json.dumps({"result": res, "shuffled": ctl}, sort_keys=True, default=str))
    return js


def keep_only(js, fam):
    """The parts of a nested.run result that are about family token `fam` alone (final pass): picks, inner scores,
    outer, curve, memorise, fold-clean. The other families' entries (SEL-DESIGN as outer, computed with F in their
    universe) are dropped unread, and so are the pooled predictions."""
    def sub(d):
        if isinstance(d, dict) and fam in d:
            return {fam: d[fam]}
        if isinstance(d, dict):
            return {k: sub(v) for k, v in d.items()}
        return d
    out = {}
    for part, r in js.items():
        if r is None:
            out[part] = None
            continue
        keep = {k: r[k] for k in ("engines", "late_engines", "base_point", "gates", "points", "taus", "budgets")}
        for k in ("picks", "inner", "predicted_per", "outer", "curve", "outer_clean", "memorise", "n_pos"):
            if k in r:
                keep[k] = sub(r[k])
        keep["families"] = [fam]
        out[part] = keep
    return out


def code_sha(here, fable_dev):
    def tree(p):
        try:
            return subprocess.run(["git", "-C", p, "rev-parse", "HEAD:./"], capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    return {"fable_b0_sha256": sha(os.path.join(here, "fable_b0.py")), "fable_dev_tree": tree(fable_dev),
            "fable_dev_result_sha256": sha(os.path.join(fable_dev, "result.json")),
            "repo_head": subprocess.run(["git", "-C", here, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            or None}


def scan(out_dir, src_traffic):
    """SPLIT.md §2.6 hash scan: no SEL-FINAL row payload (hex), payload sha256, source id or family token appears in the
    design outputs. Returns the number of hits (0 = clean)."""
    needles = set(SEL_FINAL)
    for line in open(src_traffic, "rb").read().split(b"\n"):
        if not line.strip():
            continue
        r = json.loads(line)
        if tok(r["label"]) in SEL_FINAL:
            h = r.get("hex") or ""
            if len(h) >= 16:
                needles.add(h)
            if h:
                needles.add(sha_bytes(bytes.fromhex(h)))
            needles.add(r["source"])
    hits = 0
    for name in sorted(os.listdir(out_dir)):
        p = os.path.join(out_dir, name)
        if not os.path.isfile(p) or name.startswith("traffic_"):
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        hits += sum(1 for n in needles if n in text)
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--fable-dev", "--traffic", "--split", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--no-controls", action="store_true")
    ap.add_argument("--final-pass", metavar="RULE_SHA256")
    ap.add_argument("--rule")
    ap.add_argument("--lsk-vocab", metavar="DIR")
    ap.add_argument("--lsk-control", choices=("none", "shuffled"))
    a = ap.parse_args(argv)
    if a.lsk_control and not a.lsk_vocab:
        raise SystemExit("--lsk-control without --lsk-vocab: refused")
    if a.lsk_vocab and a.final_pass is not None:
        raise SystemExit("--lsk-vocab with --final-pass is not built (design only): refused")
    if a.final_pass is None and a.rule:
        raise SystemExit("--rule without --final-pass: refused")
    if a.final_pass is not None and (not a.rule or sha(a.rule) != a.final_pass):
        raise SystemExit("--final-pass needs --rule whose sha256 equals the given sha: refused")
    if a.final_pass is not None:
        man_path = os.path.join(a.out, "manifest.jsonl")
        done = os.path.exists(os.path.join(a.out, "result_final.json")) or (
            os.path.exists(man_path) and any(json.loads(x).get("mode") == "final" for x in open(man_path) if x.strip()))
        if done:
            raise SystemExit("a final pass already exists in %s (SPLIT.md §2.2-2.3: one pass): refused" % a.out)
    here = os.path.dirname(os.path.abspath(__file__))
    fable_dev = os.path.abspath(a.fable_dev)
    split_sha = check_split(a.split)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    line = {"tool": "fable_b0.py", "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "split_sha256": split_sha,
            "traffic_sha256": TRAFFIC_SHA256, "menu": MENU, "controls": not a.no_controls, "procs": a.procs,
            "status": "dev, SELECTED-ON, NOT COUNTED"}
    line.update(code_sha(here, fable_dev))
    if a.final_pass is None:
        dst = os.path.join(a.out, "traffic_design.jsonl")
        fsha, kept, refused = filter_traffic(a.traffic, dst)
        line.update({"mode": "design", "design_input_sha256": fsha, "rows_kept": kept, "rows_refused": refused,
                     "targets": list(SEL_DESIGN), "prior_and_inner": "SEL-DESIGN only (SEL-FINAL rows refused at load)"})
        lsk = None
        if a.lsk_vocab:
            sys.path.insert(0, here)
            import lsk_hook
            if os.path.exists(os.path.join(a.out, "lsk")):
                raise SystemExit("%s/lsk already exists: use a new --out: refused" % a.out)
            control = a.lsk_control or "none"
            vocab = lsk_hook.load_vocab(a.lsk_vocab, SEL_DESIGN, control)
            lsk = {"vocab": vocab, "out": a.out}
            line.update({"lsk_vocab_dir": os.path.abspath(a.lsk_vocab), "lsk_control": control,
                         "lsk_hook_sha256": sha(os.path.join(here, "lsk_hook.py")),
                         "lsk_files": {f: {"vocab_file": v[2], "sha256": v[1]} for f, v in sorted(vocab.items())},
                         "lsk_scope": "outer rules of the scored family only; picks and inner tables are P4's"})
        js = run_nested(fable_dev, dst, SEL_DESIGN, a.procs, not a.no_controls, log=lambda s: print(s, flush=True), lsk=lsk)
        res_path = os.path.join(a.out, "result.json")
        out_js = {MENU: js}
        if lsk is not None:
            out_js["lsk_split"] = lsk_hook.collect(a.out, js)
        with open(res_path, "w") as f:
            json.dump(out_js, f, indent=1, sort_keys=True)
        line["scan_hits"] = scan(a.out, a.traffic)
    else:
        line.update({"mode": "final", "final_pass": a.final_pass, "rule": os.path.abspath(a.rule),
                     "prior_and_inner": "per SEL-FINAL family F: universe = design rows + F's rows; inner over SEL-DESIGN; "
                                        "prior excludes F", "families": {}})
        print("FINAL PASS rule %s at %s" % (a.final_pass, line["time_utc"]), flush=True)
        merged = {"result": {}, "shuffled": {}}
        for fam in SEL_FINAL:
            dst = os.path.join(a.out, "traffic_final_%s.jsonl" % fam)
            fsha, kept, refused = filter_traffic(a.traffic, dst, keep_final=(fam,))
            line["families"][fam] = {"input_sha256": fsha, "rows_kept": kept, "rows_refused": refused}
            js = keep_only(run_nested(fable_dev, dst, SEL_DESIGN + (fam,), a.procs, not a.no_controls, log=lambda s: None),
                           fam)
            for part in ("result", "shuffled"):
                merged[part][fam] = js[part]
            os.remove(dst)       # rebuildable from the pinned traffic; keeps disk use flat
        res_path = os.path.join(a.out, "result_final.json")
        with open(res_path, "w") as f:
            json.dump({MENU: merged}, f, indent=1, sort_keys=True)
    line["output_sha256"] = sha(res_path)
    line["seconds"] = round(time.time() - t0)
    with open(os.path.join(a.out, "manifest.jsonl"), "a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({k: line[k] for k in ("mode", "output_sha256", "seconds") if k in line}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
