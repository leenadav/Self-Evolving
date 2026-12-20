#!/usr/bin/env python3
"""EDv0 development run: all three dev knockouts applied to ONE isolated clone (D0), then the loop runs with no gap named to it.

  python3 -B run/dev_run.py --work DIR --traffic traffic_dev.jsonl --holdout traffic_holdout.jsonl [--labels supplied|withheld]
                            [--gate stub|isolated] [--gate-root /srv/edv0 --gate-timeout-s S --gate-worst-case-s W] [--max-rounds 12] --cand-cap N [--expect-cand-cap N] [--repo PD]
                            [--base COMMIT --knockout-patch FILE [--knockout-patch FILE ...]]

--knockout-patch (repeatable) applies unified-diff knockouts (patch -p1, refused unless each applies cleanly) instead of the
first dev set's built-in knockouts, on the pinned --base (e.g. the key holder's blind second dev set on e5c0f90).

The learner sees only --traffic. With --gate stub, a stand-in gate (not isolated: it NEVER counts toward the goal) rebuilds from
the request's diff with its own adapter instance and accepts only if, on the HOLDOUT traffic, at least one labelled input
becomes correct and no labelled input regresses, changes to a wrong family, or collides. With --gate isolated, requests go to the
permission-isolated gate (research/evo/gate) through the spool; whether that counts depends on the CF clearing it.
Writes DIR/run.jsonl (the hash-chained store) and prints the run_end summary."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import adapter as A, clone as CL   # noqa: E402
from dev_gaps.knockouts import KNOCKOUTS   # noqa: E402
from run import edv0 as E, gate_client as G   # noqa: E402


def config_hint_check(path, holdout):
    """OBS-1 step B: refuse the config/hint traffic unless every row is dev split by the parity rule of make_traffic.py and no
    row's frozen case id or input id is in the holdout file. Returns the record logged in run_start."""
    import hashlib
    with open(path, "rb") as f:
        raw = f.read()
    rows = [json.loads(x) for x in raw.decode().splitlines() if x.strip()]

    def case_id(r):
        return (r.get("source") or "").rsplit(" id=", 1)[-1]
    held_cases, held_ids = set(), set()
    if holdout:
        with open(holdout) as f:
            for x in f:
                if x.strip():
                    h = json.loads(x)
                    held_cases.add(case_id(h))
                    held_ids.add(h.get("input_id"))
    bad = [r.get("input_id") for r in rows if r.get("split") != "dev" or not r.get("replay_options")
           or int(hashlib.sha256(case_id(r).encode()).hexdigest()[-1], 16) % 2 != 0]
    overlap = [r.get("input_id") for r in rows if case_id(r) in held_cases or r.get("input_id") in held_ids]
    if bad or overlap:
        sys.exit("--config-hint-traffic refused: %d rows not dev split, %d rows in the holdout file" % (len(bad), len(overlap)))
    return {"path": os.path.basename(path), "sha256": hashlib.sha256(raw).hexdigest(), "rows": len(rows),
            "holdout_checked": bool(holdout), "holdout_overlap": 0, "knowledge": "R, supplied (frozen config/hint parity cases)"}


HOOK_CAP = 6   # VS-1 (KH): at most this many supplied hook candidates per run


def load_hook(path):
    """VS-1 --candidate-hook: [{"source", "diff"}] from {"candidates": [...]}; each diff a non-empty unified diff string, at most
    HOOK_CAP of them. The recorded source is an opaque label (the file's sha256, 8 hex, and the position), never a name or path."""
    with open(path, "rb") as f:
        raw = f.read()
    doc = json.loads(raw)
    hs = doc.get("candidates") if isinstance(doc, dict) else None
    if not hs or not all(isinstance(h, dict) and isinstance(h.get("diff"), str) and h["diff"].startswith("--- ") for h in hs):
        sys.exit("--candidate-hook %s: need {\"candidates\": [{\"source\": ..., \"diff\": \"--- a/...\"}]}" % path)
    if len(hs) > HOOK_CAP:
        sys.exit("--candidate-hook %s: %d candidates, at most %d" % (path, len(hs), HOOK_CAP))
    label = "hook-" + hashlib.sha256(raw).hexdigest()[:8]
    return [{"source": "%s#%d" % (label, i), "diff": h["diff"]} for i, h in enumerate(hs)]


STRIP_MODES = ("full", "full_docs", "go_only")
DOC_SUFFIXES = (".md", ".tsv", ".txt")


def tree_hashes(root):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for fn in sorted(files):
            p = os.path.join(d, fn)
            if os.path.isfile(p) and not os.path.islink(p):
                with open(p, "rb") as f:
                    out[os.path.relpath(p, root)] = hashlib.sha256(f.read()).hexdigest()
    return out


def residue(root, pat):
    """Family terms left per file (the same census as whole_family.strip's residue_after_strip)."""
    import gzip
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("vendor", ".git")]
        for fn in files:
            p = os.path.join(d, fn)
            try:
                with (gzip.open(p, "rt", encoding="utf-8", errors="replace") if fn.endswith(".gz")
                      else open(p, encoding="utf-8", errors="replace")) as f:
                    n = len(pat.findall(f.read()))
            except (OSError, EOFError):
                continue
            if n:
                out[os.path.relpath(p, root)] = n
    return dict(sorted(out.items()))


def scrub_json_file(p, pat):
    """Drop, recursively, every dict entry and list item whose JSON text names the family. Returns how many were dropped."""
    n = [0]

    def scrub(v):
        if isinstance(v, dict):
            keep = {}
            for k, x in v.items():
                if pat.search(k) or pat.search(json.dumps(x)) and not isinstance(x, (dict, list)):
                    n[0] += 1
                else:
                    keep[k] = scrub(x)
            return keep
        if isinstance(v, list):
            keep = [scrub(x) for x in v if not (pat.search(json.dumps(x)) and not isinstance(x, list)
                                               and not (isinstance(x, dict) and _mixed(x, pat)))]
            n[0] += len(v) - len(keep)
            return keep
        return v
    with open(p, encoding="utf-8") as f:
        doc = json.load(f)
    doc = scrub(doc)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=False)
        f.write("\n")
    return n[0]


def _mixed(d, pat):
    """A dict that names the family only inside a nested list or dict (not in its own scalar values) is kept and scrubbed."""
    return not any(isinstance(x, str) and pat.search(x) for x in d.values()) and not any(pat.search(k) for k in d)


D0_PREFIX_RE = re.compile(r"[0-9a-f]{16,64}")


def d0_check(clone, work, expect=None, strip_report=None, counted=False):
    """REHEARSAL-1 items 2 and 5: bind the run to the D0 the operator placed. Computes the D0 tree id (clone.tree_id, the same
    id run_start records as "tree") before the learner starts; --expect-d0-tree refuses any other tree; --d0-strip-report PATH
    SHA256 checks the bytes of the strip report of a pre-stripped D0 (whole_family.py strip output, custody data) and records
    counts and booleans only (no path, no residue file names, no token). Writes WORK/d0_check.json. In a counted setting both
    are required, and the report must say counted true, label_token_source "supplied", catalog aligned and residue 0.
    Never called when neither flag is given in a dev setting, so the default run is byte-identical."""
    out = {"d0_tree": CL.tree_id(clone)}
    if counted and not (expect and strip_report):
        sys.exit("a counted setting needs --expect-d0-tree and --d0-strip-report (the D0 the KH provisioned and its strip report)")
    if expect is not None:
        if not out["d0_tree"].startswith(expect):
            sys.exit("D0 tree %s is not the expected D0 %s: refused" % (out["d0_tree"], expect))
        out["expect_d0_tree"], out["equal"] = expect, True
    if strip_report:
        with open(strip_report[0], "rb") as f:
            raw = f.read()
        if hashlib.sha256(raw).hexdigest() != strip_report[1]:
            sys.exit("--d0-strip-report does not hash to the given SHA256")
        rep = json.loads(raw)
        cat = rep.get("catalog") or {}
        sr = {"sha256": strip_report[1], "label_token_source": rep.get("label_token_source"), "counted": rep.get("counted") is True,
              "go_only": rep.get("go_only") is True, "repin_pack": bool(rep.get("repin_pack")), "tokenized": bool(rep.get("tokenized")),
              "catalog_aligned": bool(cat.get("family_profile_dropped") and cat.get("description_aligned")),
              "residue_files": len(rep.get("residue_after_strip") or {})}
        if counted and not (sr["counted"] and sr["label_token_source"] == "supplied" and sr["catalog_aligned"] and sr["residue_files"] == 0):
            sys.exit("--d0-strip-report: a counted setting needs a strip report with counted true, label_token_source supplied, "
                     "the catalog aligned and residue 0 (got %r)" % ({k: sr[k] for k in ("counted", "label_token_source", "catalog_aligned", "residue_files")},))
        out["strip_report"] = sr
    with open(os.path.join(work, "d0_check.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return out


def learner_strip(clone, spec_path, mode, work, repin=False):
    """VS-1 --learner-strip, dev-only: after the knockouts, remove the removed family's expected outputs and descriptions from the
    LEARNER's clone with dev_gaps/whole_family.py strip (the evaluator's copy is never touched). full_docs also deletes, from the
    documentation files (.md/.tsv/.txt) outside go/, every line that names the family (PI 14 Dec: no prior description of the
    family in the learner tree). Writes WORK/learner_strip.json: every changed or deleted path with its sha256 before and after,
    the count of byte-equal files, the tool's report and the residue left; returns the counts-only summary for run_start."""
    from dev_gaps import whole_family as WF
    with open(spec_path, "rb") as f:
        spec_sha = hashlib.sha256(f.read()).hexdigest()
    spec = WF.load_spec(spec_path)
    before = tree_hashes(clone)
    rep = WF.strip(spec, clone, go_only=(mode == "go_only"), repin=repin)
    docs = {}
    if mode == "full_docs":
        pat = WF._term_re(spec)
        exempt = set(spec.get("c6_exempt", []))
        for rel in sorted(rep["residue_after_strip"]):
            if rel.startswith("go/") or rel in exempt or rel.endswith(".gz"):
                continue   # Go code and the digest-pinned pack keep the bare label (vocabulary, R1a); .gz residue is recorded
            p = os.path.join(clone, rel)
            if rel.endswith(".json"):
                docs[rel] = scrub_json_file(p, pat)
                continue
            with open(p, encoding="utf-8", errors="surrogateescape") as f:
                lines = f.read().split("\n")
            item = r"""(?:["']?[\w./+-]*(?:%s)[\w./+-]*["']?)""" % pat.pattern
            out, n = [], 0
            for x in lines:
                if pat.search(x):
                    y = re.sub(r",\s*" + item + r"(?=\s*[,)\]}]|\s*$)", "", x, flags=re.I)
                    y = re.sub(item + r"\s*,\s*", "", y, flags=re.I)
                    n += 1
                    if pat.search(y):
                        continue   # the line still names the family: drop it
                    x = y
                out.append(x)
            with open(p, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write("\n".join(out))
            docs[rel] = n
        rep["residue_after_strip"] = residue(clone, pat)
    after = tree_hashes(clone)
    changed = {k: [v, after.get(k)] for k, v in before.items() if after.get(k) != v}
    added = sorted(k for k in after if k not in before)
    if added:
        sys.exit("--learner-strip added files (refused): %s" % added[:5])
    man = {"mode": mode, **({"repin_pack": True} if repin else {}), "spec_sha256": spec_sha, "changed": changed, "unchanged": len(before) - len(changed),
           "doc_lines_dropped": docs, "report": rep}
    raw = json.dumps(man, indent=1, sort_keys=True).encode()
    with open(os.path.join(work, "learner_strip.json"), "wb") as f:
        f.write(raw)
    res = rep["residue_after_strip"]
    return {"mode": mode, **({"repin_pack": True} if repin else {}), "spec_sha256": spec_sha, "manifest_sha256": hashlib.sha256(raw).hexdigest(),
            "files_changed": sum(1 for v in changed.values() if v[1]), "files_deleted": sum(1 for v in changed.values() if not v[1]),
            "files_unchanged": man["unchanged"], "residue_files": len(res), "residue_terms": sum(res.values())}


def holdout_check(gate_ad):
    def check(req):
        b = gate_ad.build(req["diff"])
        if not b.get("ok"):
            return False, "build"
        before, after = gate_ad.projections(gate_ad.current_build()), gate_ad.projections(b["artifact"])
        gain = bad = 0
        for m in gate_ad.meta:
            lab = m.get("label")
            if lab is None or before.get(m["input_id"]) == after.get(m["input_id"]):
                continue
            if after.get(m["input_id"]) == lab:
                gain += 1
            else:
                bad += 1
        if bad:
            return False, "regression"
        return (True, "ok") if gain else (False, "no_gain")
    return check


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--holdout", required=True)
    ap.add_argument("--labels", default="supplied", choices=["supplied", "withheld"])
    ap.add_argument("--gate", default="stub", choices=["stub", "isolated"])
    ap.add_argument("--gate-root", default="/srv/edv0")
    ap.add_argument("--gate-timeout-s", type=float, help="--gate isolated: how long to wait for each gate view (the gate lane's measured "
                    "worst case x2 or more); required there, no default. A timeout VOIDS the run (inconclusive: gate timeout)")
    ap.add_argument("--witness-order", choices=["dev_first", "recheck_first"], default="dev_first",
                    help="dev_first (Option B, default): dev check, then the witness recheck only for a dev-passer; recheck_first: the f0de126 order (dev comparison only)")
    ap.add_argument("--after-reject", choices=["continue", "stop"], default="continue",
                    help="after a gate REJECT: go on down the gap's ordered list within its cap (default), or stop the gap (the 84cab5c rule)")
    ap.add_argument("--gate-worst-case-s", type=float, help="--gate isolated: the gate lane's measured worst case per request; the run "
                    "refuses to start if --gate-timeout-s is below twice this")
    ap.add_argument("--max-rounds", type=int, default=12)
    ap.add_argument("--need", type=int, default=2, help="stop after this many admissions in a row (default 2, the goal); a dev scorecard passes a large value to try every gap")
    ap.add_argument("--cand-cap", type=int, required=True, help="per-gap cap in checks (prereg §5); no default")
    ap.add_argument("--localize", default="add", choices=["add", "reorder", "off"],
                    help="add: family functions become sites (SYSTEM); reorder: dev-only ablation, M1 sites reordered only")
    ap.add_argument("--loc-widen", default="none", choices=["none", "W1", "W2-10", "W2-30", "W2-60", "W3"],
                    help="dev-only opt-in (build sprint 1, PR C): widen every localised site by one of the rules fixed in step10 "
                    "FIXED_RULES af5e7a6b (W1 enclosing functions, W2-N +-N lines, W3 every top-level declaration of each localised file); "
                    "none = today's localization, byte-identical. No rule is chosen by this flag")
    ap.add_argument("--no-length-knowledge", action="store_true", help="dev-only ablation (with --localize off): SYSTEM without its two declared extras")
    ap.add_argument("--expect-cand-cap", type=int, help="the registered cap; the run refuses to start if --cand-cap differs")
    ap.add_argument("--expect-m1-arm", help="the registered M1 arm (E2E-1: R-label for every counted arm); the run refuses to start if the adapter's differs")
    ap.add_argument("--base", help="pinned base commit of the clone (pins.json); default: the pinned base_commit")
    ap.add_argument("--knockout-patch", action="append", default=[], help="a unified-diff knockout to apply (repeatable)")
    ap.add_argument("--repo")
    ap.add_argument("--threshold-search", choices=["off", "localized", "tree"], default="off",
                    help="opt-in threshold search (run/threshold.py) and its scope; off = the frozen behaviour")
    ap.add_argument("--threshold-status", action="store_true", help="dev-only, with --threshold-search: record the per-input probe status counts (hit / no-hit / TIMEOUT) in the ledger")
    ap.add_argument("--threshold-timeout", type=int, default=60, help="per-input probe replay timeout in seconds (default 60, the earlier fixed value)")
    ap.add_argument("--route-search", action="store_true", help="dev-only, with --threshold-search: propose route-literal swaps at the probe's suspect guards (run/route.py)")
    ap.add_argument("--typed-admission", action="store_true", help="dev-only, record-only, with --threshold-search: type each admitted threshold edit EXACT-on-dev (R) / CLASS / abstain")
    ap.add_argument("--triage-group", action="store_true", help="dev-only, record-only (TRIAGE-1 step 1): for a gap under the triage floor, record the merged group the probe's guard terms give (uncharged, metered)")
    ap.add_argument("--typed-exact-builds", type=int, default=0, help="dev-only, record-only, with --typed-admission: up to N extra (uncharged, metered) builds per typed admission to test whether negatives bind")
    ap.add_argument("--meters", action="store_true", help="dev-only: log what each charged check costs (builds, replays, observed values, go tests, gate bits) in separate keys; charges and the cap are unchanged. observed_values is a proxy (= replays) except for the threshold probe; m1_observation replays are assumed (= dev traffic size); the gate's own builds/replays and the adapter's between-sites probe are None (unmetered, counted in unmetered_events), so totals are a LOWER BOUND while unmetered_events > 0")
    ap.add_argument("--config-hint-traffic", help="dev-only opt-in (OBS-1 step B): a make_traffic.py config-hint file (frozen config/hint "
                    "parity cases, dev split, supplied R) added to the dev traffic and replayed with its session options; the run refuses "
                    "it if any row is not dev split or if any row's case is in the --holdout file")
    ap.add_argument("--floor-acquire", choices=["A", "B"], help="dev-only, record-only (FLOOR-1, supplied labels only): oracle-labelled "
                    "acquisition for gaps under the triage floor (run/floor_acquire.py); A = kept rows carry the seed's label, B = unlabelled. "
                    "Needs --repo/--base for the base build; the rows stay in WORK/floor1 and never reach the loop, the holdout or the gate")
    ap.add_argument("--floor-independent-seeds", action="store_true", help="dev-only, with --floor-acquire (PR F, CF 6 Dec condition): generate only from labelled dev inputs OUTSIDE the gap with the gap's seed label (run/floor_acquire.py independent_pool), so generated rows never derive from the gap's own seeds")
    ap.add_argument("--d0-signal-record", action="store_true", help="dev-only, record-only: once per tree, record the label-free signals (a) crash/timeout, (c1), (c2) of FIXED_RULES_ADDENDUM1 per M1 gap from one uncharged, metered raw replay; nothing reads it")
    ap.add_argument("--infer-structure", action="store_true", help="dev-only opt-in (STRUCT-0 stage 2): acquire adds the STRUCT-0 rev 2 records of the gap's supplied label (dev set 1 traffic, burned labels only); off by default")
    ap.add_argument("--structure-transforms", action="store_true", help="with --infer-structure: add the frozen transform-validator atoms (designer-knowledge menu)")
    ap.add_argument("--structure-js", action="store_true", help="dev-only, with --structure-transforms: STRUCT-0 adds the JSON-structure "
                    "predicate (struct0 OPTIONS js: compile.fit_js limits on a transform_valid json atom's decoded positives; SYNTH-1 maps it "
                    "to one profile/1 js atom). Refused in a counted setting. Default off = byte-identical")
    ap.add_argument("--replay-timeout-budget", type=int, default=None, help="dev-only opt-in (BUILD SPRINT 1 PR B): after N candidate dev replay timeouts on one gap, stop that gap (stage timeout_budget, status TIMEOUT_BUDGET) and go on to the next gap; off by default")
    ap.add_argument("--replay-call-cap", type=int, default=None, help="dev-only opt-in, SELECTED-ON (idea from the g05 census, one gap): seconds per replay CALL (a chunk of up to 400 inputs) of the dev check (the two projections of adapter.dev_verify); a call over the cap is a failed, charged check like the 300 s default. Default off = 300 s, byte-identical. The gate, the holdout path and every other replay keep their own timeouts")
    ap.add_argument("--timeout-site", action="store_true", help="dev-only, record-only (HANG-2): when a candidate's dev replay hits the replay timeout, its replay_timeout ledger row also records static AST facts about where the edit sits (run/timeout_site.py: enclosing function, loop region and kind); nothing reads it. Default off = byte-identical")
    ap.add_argument("--parent-relative-cap", action="store_true", help="dev-only opt-in (HANG-3, step12/HANG3_PLAN.md rev 1; SELECTED-ON): each replay call (a chunk of up to 400 inputs) of the dev check's CANDIDATE projection is capped at min(300, max(10, 20 x the parent build's wall on that call; max of 3 uncached passes, measured once per parent, metered, not charged)); a call over its cap is a failed, charged check like the 300 s default. Exclusive with --replay-call-cap. Implies --chunk-walls. Default off = byte-identical")
    ap.add_argument("--chunk-walls", action="store_true", help="dev-only, record-only (HANG-3): record the dev check's candidate projection per-call wall seconds (chunk_wall_s) in the candidate_verified charge and replay_timeout records; nothing reads them; dropped by dev_gaps/ledger_norm.py")
    ap.add_argument("--e2e1-protocols-md", help="opt-in (v8 freeze, CF R4): build SYSTEM's adapter with the counted setting "
                    "adapter.protocol.adapter.e2e1_kwargs(PATH): go_only=True, local_go_test='off', this supplied PROTOCOLS.md (as the "
                    "arms' --e2e1-protocols-md). run_start's adapter_meta then shows go_only, local_verify and protocols_md_sha256; no "
                    "new run_start key. The gate stub's holdout adapter keeps the defaults, as in the arms. Default off = byte-identical")
    ap.add_argument("--gap-kind", choices=E.GAP_KINDS, default="none", help="dev-only, record-only (VS-1): name the kind of dev gap in run_start (whole_family = one family's rules removed entirely). Default none = byte-identical")
    ap.add_argument("--dev-projection", default="serve", choices=["serve", "engine"],
                    help="dev-only: what the dev check (dev_verify's two projections) reads. 'engine' = the engine's final observation "
                         "(status + application_protocol, the field the v2 gate reads), which keeps a label with no catalog entry; the serve "
                         "record's client_protocol drops it. In a counted setting (--gate isolated or --e2e1-protocols-md): required with --synth auto, refused otherwise. Default serve = byte-identical")
    ap.add_argument("--structure-source", default="devset1", choices=["devset1", "staged"],
                    help="with --infer-structure: what STRUCT-0 reads. devset1 (default, unchanged) = dev set 1 and the burned target list; "
                         "staged = this run's own staged --traffic rows and their supplied labels (e.g. a token-labelled copy), no burned "
                         "list. In a counted setting (--gate isolated or --e2e1-protocols-md) --synth auto requires it (C4; check_setup re-stages the pinned dev split on the checker side)")
    ap.add_argument("--structure-traffic-pin", nargs=2, metavar=("PATH", "SHA256"), default=None,
                    help="with --infer-structure (FREEZE-ALLOW-1, RT-2 P2(d)): pin the ONE traffic file any STRUCT-0 read may open, by path "
                         "and sha256 as the freeze record gives them (struct0.pin_traffic; run_meta records pinned_traffic for check_setup F1). "
                         "In a counted setting with --synth auto: required, and PATH must be --traffic. Default off = byte-identical")
    ap.add_argument("--synth", default="off", choices=["off", "after", "first", "auto"],
                    help="dev-only (SYNTH-1): candidates compiled by the shared profile/1 compiler from the gap's STRUCT-0 records "
                         "(needs --infer-structure); 'after' the existing list or 'first' (record-only: never used in a counted or compared run); 'auto' = first on a gap whose single STRUCT-0 target the anchor build answers on 0 staged dev rows, else after (fixed rule, Run.AUTO_RULE, SELECTED-ON wf-a). In a counted setting (--gate isolated or "
                         "--e2e1-protocols-md) only 'auto' is allowed, with --gate isolated and --dev-projection engine. Default off = byte-identical")
    ap.add_argument("--candidate-hook", default=None, help="dev-only (VS-1): JSON file {\"candidates\": [{\"source\": ..., \"diff\": unified diff}]} of externally supplied candidates (a synthesis stub or manual hook until SYNTH-1), tried first on every gap through the same build, dev check and gate; inputs recorded as supplied. Default off = byte-identical")
    ap.add_argument("--learner-strip", default=None, help="dev-only (VS-1): a whole_family.py spec; after the knockouts, strip the family's expected outputs and descriptions from the LEARNER's clone (run/dev_run.py learner_strip; manifest WORK/learner_strip.json, counts in run_start). Default off = byte-identical")
    ap.add_argument("--learner-strip-repin-pack", action="store_true", help="dev-only, with --learner-strip: also blank the family's content-pack entry and re-pin the pack's own release digest (whole_family.py strip repin=True, the --repin-pack path). Manifest and run_start then carry repin_pack true. Default off = byte-identical")
    ap.add_argument("--learner-strip-mode", choices=STRIP_MODES, default="full_docs", help="with --learner-strip: full (migration fixtures, generators, Go test selections), full_docs (also every doc line naming the family; default), go_only (delete everything outside go/)")
    ap.add_argument("--expect-d0-tree", default=None, help="REHEARSAL-1: refuse the run unless the D0 tree id (clone.tree_id, run_start's \"tree\") starts with this hex prefix (>= 16 chars): the D0 the operator placed. Recorded in WORK/d0_check.json. Required in a counted setting. Default off = byte-identical")
    ap.add_argument("--d0-strip-report", nargs=2, metavar=("PATH", "SHA256"), default=None, help="REHEARSAL-1: the strip report of a pre-stripped D0 (whole_family.py strip; custody data); the run checks its bytes and records counts and booleans only (label_token_source, counted, catalog_aligned, residue_files) in WORK/d0_check.json. Required in a counted setting, where it must say counted, supplied token, aligned, residue 0. Not with --learner-strip. Default off = byte-identical")
    ap.add_argument("--go-test-baseline", default=None, metavar="record|PATH", help="dev-only (PI + CF 19 Dec): judge the local go "
                    "test of every dev check relative to the removal tree's own failing set (name-only; NOPACK hint-registry test listed as "
                    "'expected: catalog step'). 'record' runs the go test once on the prepared clone BEFORE any rule is checked and writes "
                    "WORK/go_test_baseline.json; PATH (with --go-test-baseline-sha256) uses a recorded baseline of the same tree. Every dev "
                    "check then reports the blind spots (baseline-failing tests) by count and name. Refused in a counted setting and with a "
                    "local go test off. Default off = byte-identical")
    ap.add_argument("--go-test-baseline-sha256", default=None, help="with --go-test-baseline PATH: its pinned sha256")
    ap.add_argument("--probe-triage", action="store_true", help="dev-only, with --threshold-search: waive the triage sample floor when the probe certifies a suspect guard")
    a = ap.parse_args()
    if a.learner_strip_repin_pack and not a.learner_strip:
        sys.exit("--learner-strip-repin-pack needs --learner-strip")
    counted = a.gate == "isolated" or bool(a.e2e1_protocols_md)
    if a.expect_d0_tree is not None and not D0_PREFIX_RE.fullmatch(a.expect_d0_tree):
        sys.exit("--expect-d0-tree needs 16 to 64 lower-case hex characters of the D0 tree id")
    if a.d0_strip_report and a.learner_strip:
        sys.exit("--d0-strip-report is for a pre-stripped D0; --learner-strip strips in the run and writes its own manifest")
    if counted:   # CF C1/C2 + Q1 (15 Dec): in a counted setting synthesis is 'auto' or off, and engine projection goes with auto only
        if a.synth in ("after", "first"):
            sys.exit("--synth %s is dev-only: a counted setting (--gate isolated or --e2e1-protocols-md) allows only 'auto'" % a.synth)
        if a.synth == "auto" and a.gate != "isolated":
            sys.exit("--synth auto in a counted setting needs --gate isolated (the stub gate never counts)")
        if (a.synth == "auto") != (a.dev_projection == "engine"):
            sys.exit("a counted setting needs --dev-projection engine if and only if --synth auto")
        if a.infer_structure and a.synth != "auto":
            sys.exit("--infer-structure in a counted setting only with --synth auto")
        if a.structure_js:
            sys.exit("--structure-js is dev-only: refused in a counted setting (--gate isolated or --e2e1-protocols-md)")
        if a.synth == "auto" and a.structure_source != "staged":   # C4: a counted run's STRUCT-0 reads only its own staged dev rows
            sys.exit("--synth auto in a counted setting needs --structure-source staged (STRUCT-0 reads only the run's staged dev rows)")
    if a.go_test_baseline is not None:
        if counted:
            sys.exit("--go-test-baseline is dev-only: refused in a counted setting (--gate isolated or --e2e1-protocols-md)")
        if (a.go_test_baseline == "record") == bool(a.go_test_baseline_sha256):
            sys.exit("--go-test-baseline: 'record', or a PATH with --go-test-baseline-sha256")
    elif a.go_test_baseline_sha256:
        sys.exit("--go-test-baseline-sha256 needs --go-test-baseline PATH")
    if a.structure_traffic_pin and not a.infer_structure:
        sys.exit("--structure-traffic-pin needs --infer-structure")
    if a.structure_source != "devset1" and not a.infer_structure:
        sys.exit("--structure-source staged needs --infer-structure")
    if a.synth != "off" and not a.infer_structure:
        sys.exit("--synth needs --infer-structure (it reads the gap's STRUCT-0 records)")
    if counted and a.synth == "auto":   # F4 (FREEZE-ALLOW-1): one file pinned in one place, the run's own dev traffic
        if not a.structure_traffic_pin:
            sys.exit("--synth auto in a counted setting needs --structure-traffic-pin PATH SHA256 (the freeze record's pin)")
        if os.path.realpath(a.structure_traffic_pin[0]) != os.path.realpath(a.traffic):
            sys.exit("--structure-traffic-pin PATH must be the run's --traffic file in a counted setting")
        if a.structure_traffic_pin[0] != os.path.realpath(a.structure_traffic_pin[0]):   # CF (a): F1 compares the path literally
            sys.exit("--structure-traffic-pin PATH must be given as its realpath in a counted setting (the freeze record's form)")
        with open(a.traffic, "rb") as f:   # M1/CF (b): staged mode never reads the pinned file, so the run checks its bytes here
            if hashlib.sha256(f.read()).hexdigest() != a.structure_traffic_pin[1]:
                sys.exit("--traffic does not hash to the --structure-traffic-pin SHA256 (the freeze record's pin)")
    if a.structure_js and not (a.infer_structure and a.structure_transforms):
        sys.exit("--structure-js needs --structure-transforms (the js predicate sits on a transform_valid json atom)")
    os.makedirs(a.work, exist_ok=True)
    clone = os.path.join(a.work, "clone")
    strip_info = None
    if a.learner_strip and (not a.knockout_patch or os.path.exists(clone)):
        sys.exit("--learner-strip needs --knockout-patch and a fresh --work (the strip runs once, on the new clone)")
    if not os.path.exists(clone) and a.knockout_patch:
        CL.materialize(clone, a.repo, a.base)
        for pf in a.knockout_patch:   # D0: every knockout at once, none named to the loop
            r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)], capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit("%s does not apply: %s" % (pf, (r.stdout + r.stderr)[-300:]))
        if a.learner_strip:
            strip_info = learner_strip(clone, a.learner_strip, a.learner_strip_mode, a.work, repin=a.learner_strip_repin_pack)
    if not os.path.exists(clone):
        CL.materialize(clone, a.repo, a.base)
        for ko, k in sorted(KNOCKOUTS.items()):          # D0: every dev knockout at once, none named to the loop
            p = os.path.join(clone, k["file"])
            with open(p) as f:
                s = f.read()
            if s.count(k["old"]) != 1:
                sys.exit("%s does not apply: replace the knockout, never patch it" % ko)
            with open(p, "w") as f:
                f.write(s.replace(k["old"], k["new"]))
    if counted or a.expect_d0_tree is not None or a.d0_strip_report:   # off in a dev run without the flags: nothing computed or written
        d0_check(clone, a.work, a.expect_d0_tree, a.d0_strip_report, counted=counted)
    arm = "R-label" if a.labels == "supplied" else "R-none"
    ch = config_hint_check(a.config_hint_traffic, a.holdout) if a.config_hint_traffic else None
    akw = {}
    if a.e2e1_protocols_md:   # the counted adapter setting (CF 30 Nov; v8 R4): go_only, local_go_test off, supplied PROTOCOLS.md
        if not os.path.isfile(a.e2e1_protocols_md):
            sys.exit("--e2e1-protocols-md %s: no such file" % a.e2e1_protocols_md)
        akw = A.e2e1_kwargs(os.path.abspath(a.e2e1_protocols_md))
    sx = {"infer_structure": True, "structure_transforms": a.structure_transforms} if a.infer_structure else {}
    if a.structure_source != "devset1":
        sx["structure_source"] = a.structure_source
    if a.structure_traffic_pin:
        sx["structure_traffic_pin"] = {"path": a.structure_traffic_pin[0], "sha256": a.structure_traffic_pin[1]}
    if a.structure_transforms and not a.infer_structure:
        sys.exit("--structure-transforms needs --infer-structure")
    if a.structure_js:   # set only when on: off passes no new keyword, so the adapter and run_meta are unchanged
        sx["structure_js"] = True
    if a.go_test_baseline == "record":   # before the adapter exists, so before any rule is checked; set only when on
        from adapter.protocol import build as B
        bp = os.path.join(a.work, "go_test_baseline.json")
        if os.path.exists(bp):
            sys.exit("--go-test-baseline record: %s exists; a baseline is recorded once per work dir (pass it as PATH)" % bp)
        bdoc = B.make_baseline(clone, os.path.join(a.work, "baseline_cache"))
        with open(bp, "w") as f:
            json.dump(bdoc, f, indent=1, sort_keys=True)
        sx.update(go_test_baseline=bp, go_test_baseline_sha256=bdoc["sha256"])
    elif a.go_test_baseline is not None:
        sx.update(go_test_baseline=os.path.abspath(a.go_test_baseline), go_test_baseline_sha256=a.go_test_baseline_sha256)
    ad = A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic], m1_arm=arm, **akw, **sx) if not ch else \
        A.ProtocolAdapter(clone, os.path.join(a.work, "adapter"), [a.traffic, a.config_hint_traffic], m1_arm=arm, replay_options=True,
                          **akw, **sx)
    fa = None
    if a.floor_independent_seeds and not a.floor_acquire:
        sys.exit("--floor-independent-seeds needs --floor-acquire")
    if a.floor_acquire:
        if a.labels != "supplied":
            sys.exit("--floor-acquire runs with --labels supplied only")
        from adapter.protocol import build as B
        bclone = os.path.join(a.work, "base_clone")
        if not os.path.exists(bclone):
            CL.materialize(bclone, a.repo, a.base)
        bres = B.compile_tree(bclone, os.path.join(a.work, "base_build"), os.path.join(a.work, "base_cache"))
        if not bres["ok"]:
            sys.exit("--floor-acquire: the base does not build: " + bres["error"])
        fa = {"variant": a.floor_acquire, "base_artifact": os.path.join(a.work, "base_build", "artifact"), "traffic": a.traffic,
              "outdir": os.path.join(a.work, "floor1"),
              **({"independent": True} if a.floor_independent_seeds else {})}
    if a.gate == "stub":
        gate = G.LocalGateStub(holdout_check(A.ProtocolAdapter(clone, os.path.join(a.work, "gate_adapter"), [a.holdout], m1_arm="R-label")))
    else:
        if not a.gate_timeout_s or a.gate_timeout_s <= 0:
            sys.exit("--gate isolated needs --gate-timeout-s (the gate lane's measured worst case)")
        gate = G.GateClient(a.gate_root, timeout_s=a.gate_timeout_s)
    run = E.Run(ad, gate, os.path.join(a.work, "run.jsonl"), cand_cap=a.cand_cap, labels=a.labels,
                expect_cand_cap=a.expect_cand_cap, localize=a.localize,
                length_knowledge=not a.no_length_knowledge, expect_m1_arm=a.expect_m1_arm,
                gate_worst_case_s=a.gate_worst_case_s if a.gate == "isolated" else None, after_reject=a.after_reject,
                witness_order=a.witness_order, threshold_search=a.threshold_search != "off",
                threshold_scope="tree" if a.threshold_search == "tree" else "localized", threshold_status=a.threshold_status, threshold_timeout=a.threshold_timeout, probe_triage=a.probe_triage,
                route_search=a.route_search, typed_admission=a.typed_admission, meters=a.meters, typed_exact_builds=a.typed_exact_builds, triage_group=a.triage_group, floor_acquire=fa, replay_timeout_budget=a.replay_timeout_budget, replay_call_cap=a.replay_call_cap, d0_signal_record=a.d0_signal_record, loc_widen=a.loc_widen, timeout_site=a.timeout_site, parent_relative_cap=a.parent_relative_cap, chunk_walls=a.chunk_walls,
                gap_kind=a.gap_kind, learner_strip=strip_info, candidate_hook=load_hook(a.candidate_hook) if a.candidate_hook else None,
                synth=a.synth, dev_projection=a.dev_projection,
                **({"config_hint": dict(ch, option_inputs=len(ad.option_inputs))} if ch else {}))
    print(json.dumps(run.run(max_rounds=a.max_rounds, need=a.need), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
