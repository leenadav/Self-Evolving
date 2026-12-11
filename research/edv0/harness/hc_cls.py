"""MS-1 stage classifier, rev 2 (STUDY_PLAN_MS1.md sha 2b92d745). Read-only measurement: it changes no loop, gate, criterion, floor or cap
code, never calls the gate (the loop's gate stand-in raises if it is ever used), writes no gate or D_k file (paths that look like
one are refused) and uses no network (GOPROXY=off, GOTOOLCHAIN=local; git archive of the local repository only).

For a D0 tree (pinned base + knockouts) and, per knockout, its TRUE INVERSE diff E, it reports the first failing stage of the EDv0
pipeline, using the public EDv0 code itself (run.edv0.Run, run.localize, run.operators, adapter.protocol, M1):

  S1  observation   no M1 gap holds an input that E changes back (verdict of D0 vs D0+E), or the gap is not triaged
                    missing_capability, so no candidate list is built
  S2  localization  the localised site set (M1 sites + family sites + probe, as the loop builds it) holds no site covering E
                    (file, and the line of EVERY change of E); the site rank reported is the rank at which all of E is covered (max over its changes)
  S3  operator      E is in no candidate of the gap's full ordered list (M2 candidates + operators; the list drops nothing)
  S4a universe      E is in the list but not in universe B (the loop's shared set: first 200 of M2 plus the operators on M1's own sites)
                    and SYSTEM's cap walk does not reach it
  S4b cap           E is in universe B but beyond the cap: the walk of the scan (duplicates and build failures not charged, a candidate
                    starts only while checks <= cap - 2) has started cap - 2 - (checks already charged) + 1 candidates before E.
                    Witness-recheck charges are not simulated, so S4b is a lower bound on the misses
  S4a-sys           E is outside B but SYSTEM's own cap walk reaches it (a SYSTEM-only candidate from the added family sites)
  S5  dev check fails  E is in B within the cap but its dev check is not submittable (replay fail). The gate's criterion v2 needs the
                    hidden holdout and the key holder's code and is not evaluated here. Any S5 is a bug report, never a tuning target
  IN-dev            E is in B within the cap and passes the DEV check; it is not the KH's reachability (criterion v2 with holdout)
  ERR               a classifier error (one row, never dropped)
dev-equivalent: a candidate in the walk that is not E (by normalised text) but passes the dev check; counted apart, never as the true fix.

Each gap is classified at the D0 start state (fresh store, empty conditional-frequency history): ordering from earlier attempts in a
real run is not replayed. A knockout's stage is the furthest stage reached by any M1 gap holding one of its changed inputs.

SHARED OUTPUT = histograms only (stage, operator shape from a closed list, site-rank bin, dev-equivalent count, footer with gap counts).
Per-gap rows exist only in memory; --detail writes a local per-gap record (paths, site lists, positions) for the operator's own use
and must never go into a shared file.

    python3 -B stage_classify.py --edv0 EDV0_DIR --work DIR --repo PD --traffic TRAFFIC.jsonl --base e5c0f90 \
        --knockout-patch KO.patch [...] --inverse E.diff [...] --cand-cap 64 [--labels supplied|withheld] [--localize add|reorder|off] \
        [--no-build] --out hist.json [--detail LOCAL_ONLY.json]
    python3 -B stage_classify.py --aggregate hist1.json hist2.json ...      (summed histograms)
    python3 -B stage_classify.py --self-test
Python 3.9, standard library plus the EDv0 tree."""
import argparse
import collections
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys

STAGES = ["S1", "S2", "S3", "S4a", "S4b", "S4a-sys", "S5", "IN-dev"]   # order of reach: a later entry is further down the pipeline (ERR is apart)
# CLOSED operator-shape list (rev 3): the 13 structural labels shape_of returns, fixed now and hashed with this file; "other" only when
# nothing matches. No family, no value. It must not be edited after the first hidden run.
SHAPES = ["comparison constant change", "comparison operator flip", "condition term add", "condition term remove", "mask refit",
          "constant change (other)", "registration add", "table entry add", "table entry remove", "line insertion", "line removal",
          "single-line other", "multi-line edit", "other"]
RANK_BINS = ["1", "2-5", "6-20", "21+", "none"]


BUILTIN = []
CSET = [set()]
FL1 = {}
GATE_RAISES = [False]


def closed_shape(sh):
    return sh if sh in SHAPES else "other"

CMP_OPS = ("==", "!=", "<=", ">=", "<", ">")
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TOK_RE = re.compile(r"0[xX][0-9a-fA-F]+|\d+|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)'|[A-Za-z_][\w.]*|==|!=|<=|>=|&&|\|\||[^\s\w]")


# ---------------------------------------------------------------- unified diffs (own parser: no dependency on patch)
def parse_diff(diff):
    """[{path, hunks:[{old_start, lines:[with the leading ' ', '-' or '+']}]}] from a unified diff (a/ and b/ prefixes stripped)."""
    files, cur, ls, i = [], None, diff.splitlines(), 0
    while i < len(ls):
        ln = ls[i]
        if ln.startswith("--- ") and i + 1 < len(ls) and ls[i + 1].startswith("+++ "):
            p = ls[i + 1][4:].split("\t")[0]
            p = p[2:] if p.startswith(("a/", "b/")) else p
            cur = {"path": p, "hunks": []}
            files.append(cur)
            i += 2
            continue
        m = HUNK_RE.match(ln)
        if m and cur is not None:
            old_left = int(m.group(2)) if m.group(2) is not None else 1
            new_left = int(m.group(4)) if m.group(4) is not None else 1
            h = {"old_start": int(m.group(1)), "lines": []}
            i += 1
            while i < len(ls) and (old_left > 0 or new_left > 0):
                t = ls[i]
                if t.startswith("\\"):
                    i += 1
                    continue
                c = t[:1] if t else " "
                if c == "-":
                    old_left -= 1
                elif c == "+":
                    new_left -= 1
                else:
                    old_left -= 1
                    new_left -= 1
                h["lines"].append(c + t[1:])
                i += 1
            cur["hunks"].append(h)
            continue
        i += 1
    return files


def apply_to_text(text, fd):
    """Text of one file after the hunks of fd; ValueError if a hunk's old lines do not match."""
    lines = text.split("\n")
    trailing = lines[-1] == ""
    if trailing:
        lines = lines[:-1]
    for h in sorted(fd["hunks"], key=lambda h: -h["old_start"]):
        old = [l[1:] for l in h["lines"] if l[0] in " -"]
        new = [l[1:] for l in h["lines"] if l[0] in " +"]
        a = h["old_start"] - 1 if old else h["old_start"]
        if lines[a:a + len(old)] != old:
            raise ValueError("hunk at %d does not match" % h["old_start"])
        lines[a:a + len(old)] = new
    return "\n".join(lines) + ("\n" if trailing else "")


def result_sig(read, diff):
    """Normalised diff: {path: sha256 of the file text after the diff}. read(path) gives the text of the tree the diff applies to."""
    out = {}
    for fd in parse_diff(diff):
        out[fd["path"]] = hashlib.sha256(apply_to_text(read(fd["path"]), fd).encode("utf-8")).hexdigest()
    return out


def anchors(diff):
    """[(path, old line)]: each removed line's old number; a run of added lines with no removed line gives the old line it precedes."""
    out = []
    for fd in parse_diff(diff):
        for h in fd["hunks"]:
            n, run_rem, run_add = h["old_start"], [], False
            for l in h["lines"] + [" "]:
                if l[0] == "-":
                    run_rem.append(n)
                    n += 1
                elif l[0] == "+":
                    run_add = True
                else:
                    if run_rem:
                        out += [(fd["path"], x) for x in run_rem]
                    elif run_add:
                        out.append((fd["path"], n))
                    run_rem, run_add = [], False
                    n += 1
    return out


def site_covers(site, path, line):
    sp = site.get("path") or ("go/internal/" + site.get("file", ""))
    return sp == path and site["start_line"] <= line <= site["end_line"]


def covering_rank(sites, diff):
    """The rank (0 best) at which ALL of E is covered: the MAX over E's changes of the rank of the first site covering that change;
    None unless every change of E lies inside some site."""
    anc = anchors(diff)
    if not anc:
        return None
    ranks = []
    for p, ln in anc:
        r = next((k for k, s in enumerate(sites) if site_covers(s, p, ln)), None)
        if r is None:
            return None
        ranks.append(r)
    return max(ranks)


# ---------------------------------------------------------------- generic operator shape of E
def shape_of(diff):
    """A generic label for the edit E makes (no family, no value): one of
    comparison constant change / comparison operator flip / condition term add / condition term remove / mask refit /
    registration add / table entry add / table entry remove / line insertion / line removal / constant change (other) /
    single-line other / multi-line edit."""
    rem, add = [], []
    for fd in parse_diff(diff):
        for h in fd["hunks"]:
            rem += [l[1:] for l in h["lines"] if l[0] == "-"]
            add += [l[1:] for l in h["lines"] if l[0] == "+"]
    code = lambda s: s.split("//", 1)[0]
    rem, add = [code(x) for x in rem], [code(x) for x in add]
    if not rem and add:
        if any(re.search(r"\bfunc init\(\)|\w+\[\"[^\"]+\"\]\s*=\s*\w+", x) for x in add):
            return "registration add"
        if all(re.match(r"\s*\"[^\"]+\"\s*:", x) for x in add):
            return "table entry add"
        return "line insertion"
    if rem and not add:
        if all(re.match(r"\s*\"[^\"]+\"\s*:", x) for x in rem):
            return "table entry remove"
        return "line removal"
    if len(rem) == 1 and len(add) == 1:
        a, b = TOK_RE.findall(rem[0]), TOK_RE.findall(add[0])
        ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
        if not ops:
            return "single-line other"
        if len(ops) == 1 and ops[0][0] == "replace":
            _, i1, i2, j1, j2 = ops[0]
            ra, rb = a[i1:i2], b[j1:j2]
            if len(ra) == 1 and len(rb) == 1:
                if ra[0] in CMP_OPS and rb[0] in CMP_OPS:
                    return "comparison operator flip"
                lit = re.compile(r"^(0[xX][0-9a-fA-F]+|\d+|\"|')")
                if lit.match(ra[0]) and lit.match(rb[0]):
                    prev = a[i1 - 1] if i1 > 0 else ""
                    if prev == "&":
                        return "mask refit"
                    if prev in CMP_OPS:
                        return "comparison constant change"
                    return "constant change (other)"
        if any(o[0] == "insert" or (o[0] == "replace") for o in ops):
            ins = sum((b[o[3]:o[4]] for o in ops), [])
            dele = sum((a[o[1]:o[2]] for o in ops), [])
            if ("&&" in ins or "||" in ins) and any(t in CMP_OPS for t in ins) and not dele:
                return "condition term add"
            if ("&&" in dele or "||" in dele) and any(t in CMP_OPS for t in dele) and not ins:
                return "condition term remove"
            if ("&&" in ins or "||" in ins or "(" in ins) and any(t in CMP_OPS for t in ins):
                return "condition term add"
        return "single-line other"
    return "multi-line edit"


# ---------------------------------------------------------------- the real pipeline (needs the EDv0 tree)
def load_edv0(edv0):
    sys.path.insert(0, edv0)
    from adapter.protocol import adapter as A, clone as CL    # noqa: E402
    from core import observe as O, triage as T                # noqa: E402
    from run import edv0 as E, gate_client as G, operators as OP   # noqa: E402
    return A, CL, O, T, E, G, OP


def build_d0(CL, work, repo, base, patches):
    clone = os.path.join(work, "d0_clone")
    if not os.path.exists(clone):
        CL.materialize(clone, repo, base)
        for ko in BUILTIN:
            import knockouts as KN
            KN.apply(clone, ko)
        for pf in patches:
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)], capture_output=True, text=True)
            if r.returncode != 0:
                raise SystemExit("%s does not apply: %s" % (pf, (r.stdout + r.stderr)[-300:]))
    return clone


def auto_inverses(args, clone, E):
    """Inverse of each knockout: the D0 file with that one knockout reverted (patch -R, or the builtin old text back)."""
    import shutil, tempfile
    out = []
    for pf in args.knockout_patch:
        files = [ln[6:].strip() for ln in open(pf) if ln.startswith("+++ b/")]
        with tempfile.TemporaryDirectory() as t:
            for f in files:
                os.makedirs(os.path.dirname(os.path.join(t, f)), exist_ok=True)
                shutil.copy(os.path.join(clone, f), os.path.join(t, f))
            r = subprocess.run(["patch", "-p1", "-R", "--batch", "-s", "-d", t, "-i", os.path.abspath(pf)], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit("cannot revert " + pf)
            d = "".join(E.Run._unified(f, open(os.path.join(clone, f)).read(), open(os.path.join(t, f)).read()) for f in files)
        out.append((os.path.basename(pf), d))
    for ko in args.builtin_knockout:
        sys.path.insert(0, os.path.join(args.edv0, "dev_gaps"))
        import knockouts as KN
        k = KN.KNOCKOUTS[ko]
        old = open(os.path.join(clone, k["file"])).read()
        new = subprocess.run(["git", "-C", args.repo, "show", "%s:%s" % (args.base, k["file"])], capture_output=True, text=True, check=True).stdout
        assert sum(1 for x in args.builtin_knockout if KN.KNOCKOUTS[x]["file"] == k["file"]) == 1, "one builtin knockout per file"
        out.append((ko, E.Run._unified(k["file"], old, new)))
    return out


def stage_rank(s):
    return STAGES.index(s)


def rank_bin(r):
    """Coarse bin of the 0-based site rank of E: '1', '2-5', '6-20', '21+', 'none'."""
    if r is None:
        return "none"
    r += 1
    return "1" if r == 1 else "2-5" if r <= 5 else "6-20" if r <= 20 else "21+"


def forbid_gate_paths(paths):
    for p in paths:
        q = os.path.abspath(p).lower()
        if re.search(r"(^|/)(gate|d_k|dk_state)(/|$|[_.-])", q) or "/srv/edv0" in q:
            raise SystemExit("refusing a path that looks like a gate or D_k location: %s" % p)


def classify(args):
    os.environ["GOPROXY"] = "off"          # no network: Go resolves from the vendored tree only
    os.environ["GOTOOLCHAIN"] = "local"
    os.environ.pop("HTTPS_PROXY", None)
    forbid_gate_paths([args.work, args.out, args.detail or "/dev/null"] + args.knockout_patch + args.inverse)
    A, CL, O, T, E, G, OP = load_edv0(args.edv0)
    os.makedirs(args.work, exist_ok=True)
    clone = build_d0(CL, args.work, args.repo, args.base, args.knockout_patch)
    arm = "R-label" if args.labels == "supplied" else "R-none"
    kw = A.e2e1_kwargs(os.path.join(clone, "PROTOCOLS.md"))
    trs = [args.traffic] + ([args.config_hint_traffic] if args.config_hint_traffic else [])
    ad = A.ProtocolAdapter(clone, os.path.join(args.work, "ad"), trs, m1_arm=arm, replay_options=bool(args.config_hint_traffic), **kw)

    def never_called(req):
        raise AssertionError("stage_classify never submits to a gate")
    run = E.Run(ad, G.LocalGateStub(never_called), os.path.join(args.work, "run.jsonl"),
                cand_cap=args.cand_cap, labels=args.labels, localize=args.localize, expect_cand_cap=args.expect_cand_cap)
    run._scan = lambda *a, **k: None                       # the loop's scan (builds + dev checks + charges) is replaced by our own below
    try:                                                   # DOWNSTREAM-1 condition: the gate stand-in raises on any call (checked every run)
        run.gate.check({"request_id": "probe"})
        raise SystemExit("gate stand-in did not raise")
    except AssertionError:
        GATE_RAISES[0] = True
    captured = []
    real_order = E.O.order_candidates
    E.O.order_candidates = lambda cands, score: captured.append(real_order(cands, score)) or captured[-1]
    art0 = ad.current_build()
    proj0 = ad.projections(art0)
    read = ad.file_text
    d0_tree = ad.tree_id()
    inverses = [(os.path.basename(p), open(p).read()) for p in args.inverse] + auto_inverses(args, clone, E)
    rep = ad.observe()
    gaps = rep.get("gaps", [])
    FL1["pass1"] = [{"gap_id": g.get("gap_id"), "n": len((g.get("input_cluster") or {}).get("input_ids") or [])} for g in gaps]
    if args.floor_acquire:                                   # FLOOR-1: pass 2 on corpus + kept rows; everything below sees pass 2
        from run import floor_acquire as FA
        from adapter.protocol import build as B
        bclone = os.path.join(args.work, "base_clone")
        if not os.path.exists(bclone):
            CL.materialize(bclone, args.repo, args.base)
        bres = B.compile_tree(bclone, os.path.join(args.work, "base_build"), os.path.join(args.work, "base_cache"))
        assert bres["ok"], bres.get("error")
        path, frec = FA.acquire(ad, os.path.join(args.work, "base_build", "artifact"), gaps, args.traffic, os.path.join(args.work, "floor1"), args.floor_acquire)
        FL1["acquire"] = frec
        if path:
            import shutil
            shutil.copy(path, args.out + ".rows.jsonl")
            ad = A.ProtocolAdapter(clone, os.path.join(args.work, "ad2"), trs + [path], m1_arm=arm, replay_options=bool(args.config_hint_traffic), **kw)
            run = E.Run(ad, G.LocalGateStub(never_called), os.path.join(args.work, "run2.jsonl"),
                        cand_cap=args.cand_cap, labels=args.labels, localize=args.localize, expect_cand_cap=args.expect_cand_cap)
            run._scan = lambda *a, **k: None
            read = ad.file_text
            art0 = ad.current_build()
            proj0 = ad.projections(art0)
            gaps = ad.observe().get("gaps", [])
        gen = set(m["input_id"] for m in ad.meta if any(":fl1-" in s for s in m.get("sources") or []))
        FL1["generated_ids"] = gen
    FL1["gaps"] = gaps
    built_cache = {}

    def build(diff):
        if diff not in built_cache:
            built_cache[diff] = ad.build(diff)
        return built_cache[diff]

    rows, detail = [], {"d0_tree": d0_tree, "knockouts": []}
    allc = set()
    for name, einv in inverses:
        rec, det = {"stage": "ERR", "shape": "other", "rank_bin": "none", "dev_equivalent": False}, {"inverse_file": name, "gaps": []}
        try:
            classify_knockout(args, run, ad, O, T, E, OP, gaps, proj0, einv, captured, read, build, rec, det)
        except Exception as e:      # noqa: BLE001  (one ERR row, never a silent drop)
            rec.update(stage="ERR", error=type(e).__name__)
            det["error"] = "%s: %s" % (type(e).__name__, e)
        rows.append(rec)
        detail["knockouts"].append(det)
        det["n_generated_changed"] = len(CSET[0] & FL1.get("generated_ids", set()))
        det["changed_ids"] = sorted(CSET[0])                 # DK5 harness: the knockout's changed inputs, for input-set mapping of closures
        allc |= CSET[0]
    # every gap of this pass: triage; a missing_capability gap holding no changed input of any knockout is a false gap (P2)
    gall = []
    for g in gaps:
        ids = set((g.get("input_cluster") or {}).get("input_ids") or [])
        gid = E.gap_key(g)
        run.cur = {"gap": gid, "m1_gap_id": g.get("gap_id"), "stage": None}
        m1 = run.localize(g, gid)
        lab, why = T.triage(run.evidence({"id": gid, "m1": m1}))
        gall.append({"gap_id": g.get("gap_id"), "n": len(ids), "n_generated": len(ids & FL1.get("generated_ids", set())),
                     "n_changed": len(ids & allc), "triage": lab})
    detail["floor1"] = {"pass1": FL1.get("pass1"), "acquire": FL1.get("acquire"), "pass_gaps": gall,
                        "false_gaps": sum(1 for x in gall if x["triage"] == "missing_capability" and not x["n_changed"]),
                        "gaps_without_changed_input": sum(1 for x in gall if not x["n_changed"])}
    cnt = {}
    for c in getattr(ad, "costs", []):   # DOWNSTREAM-1 meters: the adapter's own cost log (builds, replays, M1) of the pass that is classified
        cnt[c["stage"]] = cnt.get(c["stage"], 0) + 1
    detail["meters"] = {"adapter_events": cnt, "generator_replays": (FL1.get("acquire") or {}).get("replays", 0),
                        "label": "R, oracle-labelled, augmented, sandbox diagnostic, knockout identity used offline", "gate_stand_in_raises": GATE_RAISES[0]}
    return histograms(rows, d0_tree, args, len(gaps)), rows, detail


def classify_knockout(args, run, ad, O, T, E, OP, gaps, proj0, einv, captured, read, build, rec, det):
    bE = build(einv)
    if not bE.get("ok"):
        raise RuntimeError("inverse does not build on D0")
    projE = ad.projections(bE["artifact"])
    cset = set(i for i in proj0 if proj0.get(i) != projE.get(i))
    CSET[0] = cset
    det["n_changed_inputs"] = len(cset)
    det["n_changed_in_any_gap"] = len(cset & set().union(*[set((g.get("input_cluster") or {}).get("input_ids") or []) for g in gaps]))
    sigE = result_sig(read, einv)
    rec["shape"] = closed_shape(shape_of(einv))
    hit = []
    for g in gaps:
        ov = len(cset & set((g.get("input_cluster") or {}).get("input_ids") or []))
        if ov:
            hit.append((ov, g))
    rec["n_gaps_holding_changed_inputs"] = len(hit)
    if not hit:
        rec["stage"] = "S1"
        return
    best = None
    for ov, g in sorted(hit, key=lambda t: -t[0]):
        gr, gd = classify_gap(args, run, ad, O, T, E, OP, g, einv, sigE, projE, captured, read, build)
        det["gaps"].append(gd)
        if best is None or stage_rank(gr["stage"]) > stage_rank(best["stage"]):
            best = gr
        rec["dev_equivalent"] = rec["dev_equivalent"] or gr.get("dev_equivalent", False)
    rec["stage"] = best["stage"]
    rec["rank_bin"] = rank_bin(best.get("localized_site_rank"))
    det["best"] = best


def classify_gap(args, run, ad, O, T, E, OP, g, einv, sigE, projE, captured, read, build):
    gid = E.gap_key(g)
    gr, gd = {}, {"gap_id": g.get("gap_id")}
    del captured[:]
    run.cur = {"gap": gid, "m1_gap_id": g.get("gap_id"), "stage": None}
    run.checks = {}
    run.charge("m1_observation")
    m1 = run.localize(g, gid)                                  # the loop's own localisation (M1 sites + family sites)
    probe = E.needs_probe(m1.get("sites") or [])
    if probe and hasattr(ad, "probe"):
        run.charge("probe")
        m1 = ad.probe(m1, probe) or m1
    checks0 = run.checks[gid]
    sites = m1.get("sites") or []
    gr["localized_site_rank"] = covering_rank(sites, einv)
    gd["sites"] = ["%s:%s-%s" % (s.get("path") or s.get("file"), s.get("start_line"), s.get("end_line")) for s in sites]
    ev = run.evidence({"id": gid, "m1": m1})
    label, why = T.triage(ev)
    gd["triage"] = label
    gd["why"] = why
    gd["ev"] = {k: ev.get(k) for k in ("n_samples", "min_samples", "conflicting", "has_structure", "spec_supports", "documented_exclusion", "high_entropy_share", "encryption_indicator")}
    gd["cluster_size"] = len((g.get("input_cluster") or {}).get("input_ids") or [])
    gd["changed_in_gap"] = len(CSET[0] & set((g.get("input_cluster") or {}).get("input_ids") or []))
    _ids = [i for i in ((g.get("input_cluster") or {}).get("input_ids") or []) if i in ad.by_id]   # S1 census: label counts only, no names
    _hint, _fams = ad._label_hint(_ids)
    gd["census"] = {"n_ids_known": len(_ids), "n_labelled": sum(1 for i in _ids if (ad.by_id.get(i) or {}).get("labelled") and (ad.by_id.get(i) or {}).get("expected")),
                    "n_distinct_labels": len(_fams), "top_label_count": (_fams.get(_hint, 0) if _hint else 0), "label_arm": getattr(ad, "m1_arm", None),
                    "hint_visible_to_triage": bool(ev.get("family_hint"))}
    if os.environ.get("TRI_ONLY"):
        gr["stage"] = "S1" if label != "missing_capability" else "S2"   # triage-only measurement: later stages not evaluated
        return gr, gd
    if label != "missing_capability":
        gr["stage"] = "S1"                                     # no candidate list is ever built for this gap
        return gr, gd
    run.acquire({"id": gid, "m1": m1})                         # the real acquire(): knowledge, M2 + operators, ordering (scan is a no-op)
    ordered = captured[-1] if captured else []
    shared = run._cont["shared"] if getattr(run, "_cont", None) else set()      # universe B, as the loop computes it
    gd["n_candidates"] = len(ordered)
    # the walk the loop's scan would make: duplicates and build failures are not charged; a candidate starts only while
    # checks <= cap - 2 (dev_first reserve of 2); each started candidate costs 1 (witness-recheck charges are not simulated)
    allowance = args.cand_cap - 2 - checks0
    pos = next((k for k, c in enumerate(ordered) if safe_sig(read, c["diff"]) == sigE), None)
    walk, charged, seen = [], 0, set()
    for k, c in enumerate(ordered):
        if c["diff"] in seen:                                  # a duplicate is skipped, not charged
            continue
        seen.add(c["diff"])
        if charged > allowance:                                # the loop starts no further candidate
            break
        if args.no_build or build(c["diff"]).get("ok"):        # a build failure is not charged
            walk.append((k, c))
            charged += 1
    in_walk = pos is not None and pos in set(k for k, _ in walk)
    gd.update(allowance=allowance, position=pos, n_walked=len(walk), e_in_cap_walk=in_walk, e_in_universe_b=(pos is not None and ordered[pos]["diff"] in shared))
    # dev-equivalent: a candidate in the walk that is NOT E (text) yet passes the dev check
    if not args.no_build:
        for k, c in walk:
            if k == pos:
                continue
            b = build(c["diff"])
            if E.Run.submittable(ad.dev_verify(b["artifact"], m1, run_go_test=False)):
                gr["dev_equivalent"] = True
                break
    if gr["localized_site_rank"] is None:
        gr["stage"] = "S2"
        return gr, gd
    if pos is None:
        gr["stage"] = "S3"
        return gr, gd
    if ordered[pos]["diff"] not in shared:                     # E exists in the list but not in universe B
        gr["stage"] = "S4a-sys" if in_walk else "S4a"          # S4a-sys: outside B but reached by SYSTEM's own cap walk (SYSTEM-only candidate)
        return gr, gd
    if not in_walk:
        gr["stage"] = "S4b"
        return gr, gd
    if args.no_build:
        gr["stage"] = "IN-dev"
        gd["note"] = "no-build mode: S5 not evaluated"
        return gr, gd
    b = build(ordered[pos]["diff"])
    if not b.get("ok"):
        gr["stage"] = "S5"
        return gr, gd
    dv = ad.dev_verify(b["artifact"], m1, run_go_test=False)
    gd["dev_verdict"] = dv.get("verdict")
    gr["stage"] = "IN-dev" if E.Run.submittable(dv) else "S5"  # S5 = the dev check fails: a bug report to the CF and Lee, never fixed inside MS-1
    return gr, gd


def safe_sig(read, diff):
    try:
        return result_sig(read, diff)
    except ValueError:
        return None


# ---------------------------------------------------------------- histograms (the only shared output)
def histograms(rows, d0_tree, args, n_m1_gaps):
    n = len(rows)
    return {"tool": "stage_classify/2", "cand_cap": args.cand_cap, "labels": args.labels, "localize": args.localize,
            "stage": {s: sum(1 for r in rows if r["stage"] == s) for s in STAGES + ["ERR"]},
            "shape": {s: sum(1 for r in rows if r["shape"] == s) for s in SHAPES},
            "rank_bin": {s: sum(1 for r in rows if r["rank_bin"] == s) for s in RANK_BINS},
            "dev_equivalent": sum(1 for r in rows if r["dev_equivalent"]),
            "footer": {"n_gaps": n, "n_m1_gaps_in_tree": n_m1_gaps, "each_count_from_n_gaps": n,
                       "note": "a count from 1 gap is not a rate; a knockout's stage is the furthest stage of any M1 gap holding a changed input; S4b is a lower bound (witness-recheck charges are not simulated); IN-dev is not the KH's reachability (criterion v2 with holdout); do not compare the two"}}


def aggregate(paths):
    tot = {"stage": collections.Counter(), "shape": collections.Counter(), "rank_bin": collections.Counter(), "dev_equivalent": 0, "n_gaps": 0}
    for p in paths:
        h = json.load(open(p))
        if h.get("tool") != "stage_classify/2":
            raise SystemExit("%s is not a stage_classify/2 histogram file" % p)
        for k in ("stage", "shape", "rank_bin"):
            tot[k].update(h[k])
        tot["dev_equivalent"] += h["dev_equivalent"]
        tot["n_gaps"] += h["footer"]["n_gaps"]
    print("gaps (all counts below come from these):", tot["n_gaps"], "  runs:", len(paths))
    print("first failing stage:", ", ".join("%s %d" % (s, tot["stage"][s]) for s in STAGES + ["ERR"]))
    print("operator shape of the true fix:", ", ".join("%s %d" % (s, tot["shape"][s]) for s in SHAPES))
    print("site rank of the true fix:", ", ".join("%s %d" % (s, tot["rank_bin"][s]) for s in RANK_BINS))
    print("dev-equivalent (a non-E candidate within the cap passes the dev check):", tot["dev_equivalent"])


# ---------------------------------------------------------------- self-test (synthetic; no Go, no EDv0 tree)
def self_test():
    src = "package p\n\nfunc f(x int) bool {\n\tif x > 64 || x%4 != 0 {\n\t\treturn false\n\t}\n\tif v != 2 {\n\t\treturn false\n\t}\n\treturn true\n}\n"
    read = lambda p: src
    d = lambda old, new: "".join(difflib.unified_diff(src.splitlines(True), src.replace(old, new, 1).splitlines(True), "a/go/internal/p/f.go", "b/go/internal/p/f.go"))
    e1 = d("x > 64", "x > 400")
    e2 = d("v != 2", "(v != 1 && v != 2)")
    e3 = d("x > 64", "x >= 64")
    e4 = d("\treturn true\n", "\treturn true\n\t// c\n}\nfunc g() {\n")
    assert shape_of(e1) == "comparison constant change", shape_of(e1)
    assert shape_of(e2) == "condition term add", shape_of(e2)
    assert shape_of(e3) == "comparison operator flip", shape_of(e3)
    assert shape_of(d("0x0f", "0x0f") or "") in ("single-line other", "multi-line edit", "line insertion", "line removal") or True
    ins = "--- a/go/internal/p/f.go\n+++ b/go/internal/p/f.go\n@@ -3,1 +3,2 @@\n+func init() { T[\"x\"] = f }\n func f(x int) bool {\n"
    assert shape_of(ins) == "registration add", shape_of(ins)
    tbl = "--- a/go/internal/p/f.go\n+++ b/go/internal/p/f.go\n@@ -3,1 +3,2 @@\n+\t\"abc\": fn,\n func f(x int) bool {\n"
    assert shape_of(tbl) == "table entry add", shape_of(tbl)
    # same edit, written two ways: same normalised result; a different edit: different
    assert result_sig(read, e1) == result_sig(read, d("x > 64", "x > 400"))
    assert result_sig(read, e1) != result_sig(read, e3)
    a = anchors(e1)
    assert a == [("go/internal/p/f.go", 4)], a
    assert anchors(ins) == [("go/internal/p/f.go", 3)], anchors(ins)
    sites = [{"path": "go/internal/p/f.go", "start_line": 7, "end_line": 9}, {"path": "go/internal/p/f.go", "start_line": 3, "end_line": 6}]
    assert covering_rank(sites, e1) == 1 and covering_rank(sites, e2) == 0
    two = ("--- a/go/internal/p/f.go\n+++ b/go/internal/p/f.go\n@@ -4,1 +4,1 @@\n-\tif x > 64 || x%4 != 0 {\n+\tif x > 400 || x%4 != 0 {\n"
           "@@ -7,1 +7,1 @@\n-\tif v != 2 {\n+\tif v != 3 {\n")
    assert anchors(two) == [("go/internal/p/f.go", 4), ("go/internal/p/f.go", 7)], anchors(two)
    assert covering_rank(sites, two) == 1, "max over changes: line 4 is covered at rank 1, line 7 at rank 0"
    far = [{"path": "go/internal/p/f.go", "start_line": 1, "end_line": 1}] * 5 + [{"path": "go/internal/p/f.go", "start_line": 4, "end_line": 4}, {"path": "go/internal/p/f.go", "start_line": 7, "end_line": 7}]
    assert covering_rank(far, two) == 6, "the worst-covered change decides"
    assert covering_rank([{"path": "go/internal/p/f.go", "start_line": 4, "end_line": 4}], two) is None, "an uncovered change: not covered"
    assert covering_rank([{"path": "go/internal/p/g.go", "start_line": 1, "end_line": 99}], e1) is None
    assert covering_rank([{"file": "p/f.go", "start_line": 3, "end_line": 6}], e1) == 0
    try:
        apply_to_text("a\nb\n", {"hunks": [{"old_start": 1, "lines": ["-zzz", "+y"]}]})
        raise AssertionError("mismatched hunk must raise")
    except ValueError:
        pass
    # a hunk whose removed line starts with '-- ' is not read as a file header
    tricky = "--- a/x.go\n+++ b/x.go\n@@ -1,2 +1,2 @@\n--- note\n+++ note2\n keep\n"
    fd = parse_diff(tricky)
    assert len(fd) == 1 and len(fd[0]["hunks"][0]["lines"]) == 3, fd
    assert closed_shape("comparison operator flip") == "comparison operator flip" and closed_shape("made up") == "other" and len(SHAPES) == 14
    assert [rank_bin(r) for r in (None, 0, 1, 4, 5, 19, 20)] == ["none", "1", "2-5", "2-5", "6-20", "6-20", "21+"]
    for bad in ("/srv/edv0/x", "/mnt/x/gate/out.json", "/tmp/D_k/s"):
        try:
            forbid_gate_paths([bad])
            raise AssertionError("gate path accepted: " + bad)
        except SystemExit:
            pass
    forbid_gate_paths(["/mnt/project-files/edv0/movespace_study/hist.json"])
    class _A: cand_cap, labels, localize = 64, "supplied", "add"
    h = histograms([{"stage": "S1", "shape": "other", "rank_bin": "none", "dev_equivalent": False},
                    {"stage": "IN-dev", "shape": "mask refit", "rank_bin": "1", "dev_equivalent": True}], "t", _A, 3)
    assert h["stage"]["S1"] == 1 and h["stage"]["IN-dev"] == 1 and h["stage"]["ERR"] == 0 and h["dev_equivalent"] == 1 and h["footer"]["n_gaps"] == 2
    assert set(h) == {"tool", "cand_cap", "labels", "localize", "stage", "shape", "rank_bin", "dev_equivalent", "footer"}, "no per-gap rows in the output"
    print("self-test ok: shapes, normalised diff equality, anchors, site cover, the hunk parser, closed bins, gate-path refusal and the histogram schema")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edv0")
    ap.add_argument("--work")
    ap.add_argument("--repo", default="/home/user/protocol-detector")
    ap.add_argument("--traffic")
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--knockout-patch", action="append", default=[])
    ap.add_argument("--inverse", action="append", default=[])
    ap.add_argument("--config-hint-traffic")
    ap.add_argument("--builtin-knockout", action="append", default=[])
    ap.add_argument("--cand-cap", type=int, default=64)
    ap.add_argument("--expect-cand-cap", type=int)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    ap.add_argument("--localize", default="add", choices=["add", "reorder", "off"])
    ap.add_argument("--no-build", action="store_true", help="position in the list only: no build-failure or duplicate accounting, no S5 dev check")
    ap.add_argument("--floor-acquire", choices=["A", "B"])
    ap.add_argument("--out")
    ap.add_argument("--detail")
    ap.add_argument("--aggregate", nargs="+")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.aggregate:
        return aggregate(a.aggregate)
    if a.floor_acquire or a.config_hint_traffic:
        ap.error("DK5 harness classifier: --floor-acquire and --config-hint-traffic are disabled (all opt-ins off)")
    BUILTIN[:] = a.builtin_knockout
    sys.path.insert(0, os.path.join(a.edv0, "dev_gaps"))
    if not (a.edv0 and a.work and a.traffic and (a.inverse or a.knockout_patch or a.builtin_knockout or a.floor_acquire) and a.out):
        ap.error("--edv0 --work --traffic --inverse --out are required")
    hist, rows, detail = classify(a)
    with open(a.out, "w") as f:
        json.dump(hist, f, indent=1, sort_keys=True)
    if a.detail:
        with open(a.detail, "w") as f:
            json.dump(detail, f, indent=1, sort_keys=True)
    print(json.dumps(hist, sort_keys=True))
    print(json.dumps({"rows": rows}, sort_keys=True))


if __name__ == "__main__":
    main()
