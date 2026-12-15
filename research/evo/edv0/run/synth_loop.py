"""SYNTH-1 in the loop (dev-only, R, opt-in; SYNTH0_DESIGN rev 0.6 sections 4-7).

From the gap's acquired STRUCT-0 records (adapter --infer-structure, knowledge kind "structure"), SYNTH-1 builds at most 6
candidate profile/1 documents (run/synth.py). The ONE shared compiler (profile1/compile.py) compiles each one into a sparse copy
of the files it touches, and the change becomes a unified diff against the current tree. Each diff is an ordinary loop
candidate (template "synth"): one build and one dev replay, charged against the gap's cap, then the usual dev check, witness
recheck and gate. There is no SYNTH-specific acceptance rule.

The compiler runs code-only (PI nopack ruling: catalog=False): no content-pack or serve-catalog entry is written, and the label
comes from the rule code alone, never from catalog residue. Refusals, each recorded with a reason and never built:
- nopack (defence in depth): any diff touching pack.json, catalog.json or a lock.json.
- a diff touching a frozen path (the adapter's own check).
"""
import difflib
import hashlib
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "profile1"))
import compile as P1  # noqa: E402  (the ONE shared profile/1 compiler)

try:
    from . import synth as SY
except ImportError:  # run as a script / flat import
    import synth as SY

NOPACK = (P1.PACK, P1.CATALOG, "go/internal/content/lock.json")
FILES = tuple(sorted({P1.FRAMED, P1.HOOK, P1.DISPATCH, P1.PACK, P1.CATALOG} | {v[0] for v in P1.HOOKS.values()}))
TEMPLATE = "synth"
SL_NOPACK_RX = re.compile(r"(^|/)(pack\.json|catalog\.json|lock\.json)$")


def _diff_paths(diff):
    return [ln[6:].strip() for ln in diff.splitlines() if ln.startswith("+++ b/") or ln.startswith("--- a/")]
DECODE = ("text", "json", "tv")   # profile/1 decode atoms (their menu is SUPPLIED designer knowledge)


def structure_records(knowledge):
    """The structure/1 records among the gap's knowledge (adapter --infer-structure), in order."""
    return [k["payload"] for k in knowledge if k.get("kind") == "structure" and isinstance(k.get("payload"), dict)]


def _unified(rel, before, after):
    a = before.splitlines(True) if before is not None else []
    return "".join(difflib.unified_diff(a, after.splitlines(True), "a/" + rel if before is not None else "/dev/null", "b/" + rel))


def compile_diff(file_text, doc):
    """(diff, report, refusal): compile one profile into a sparse copy of the compiler's files read through file_text(rel).
    refusal is None, or a short reason (nopack) and then diff is None."""
    before = {}
    for rel in FILES:
        try:
            before[rel] = file_text(rel)
        except (OSError, ValueError):
            before[rel] = None
    tmp = tempfile.mkdtemp(prefix="synth_loop_")
    try:
        for rel, text in before.items():
            if text is not None:
                p = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as f:
                    f.write(text)
        os.makedirs(os.path.join(tmp, os.path.dirname(P1.FRAMED)), exist_ok=True)
        rep = P1.apply(tmp, [doc], catalog=False)   # code-only (PI nopack ruling): never writes a pack or catalog entry
        # every file of the sparse copy is compared, not only the report's "touched" list (which never names pack/catalog)
        changed = []
        for rel in sorted(set(FILES) | set(rep.get("touched") or [])):
            p = os.path.join(tmp, rel)
            after = open(p).read() if os.path.exists(p) else None
            if after != before.get(rel):
                changed.append((rel, after))
        if any(rel in NOPACK for rel, _ in changed):   # defence in depth
            return None, rep, "nopack: the compile touches the content pack, catalog or lock"
        parts = [_unified(rel, before.get(rel), after) for rel, after in changed]
        return "".join(parts), rep, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)



# fixed text of the skip rule below (CF 15 Dec): goes verbatim into the entrant declaration and the prereg; check_setup holds
# its own copy and a test pins the two equal
SEPARATED_RULE = ("a STRUCT-0 record that reports separated false (its own conjunction leaves labelled negatives) and does "
                  "not abstain is skipped; the gap abstains when every record is skipped")


def candidates(file_text, knowledge, cap=SY.CAP):
    """(cands, log): loop candidates from the gap's structure records, in the declared CAND_L order. log holds counts and
    refusal reasons only (no bytes, no label)."""
    recs = structure_records(knowledge)
    log = {"records": len(recs), "candidates": 0, "refused": [], "abstain": None}
    if not recs:
        log["abstain"] = "no structure record in the gap's knowledge (needs --infer-structure)"
        return [], log
    targets = sorted({r.get("target") for r in recs if r.get("target")})
    if len(targets) != 1:
        log["abstain"] = "structure records name %d targets" % len(targets)
        return [], log
    # a record whose own conjunction leaves negatives (STRUCT-0 "separated": false) is skipped: its rule would match labelled
    # negatives by construction, so a charged build of it can only fail the dev check (PI 15 Dec; counts only in the log)
    skip = [r for r in recs if r.get("separated") is False and not r.get("abstain")]
    if skip:
        log["skipped_not_separated"] = [{"cluster": bool(r.get("cluster")), "neg_fp": r.get("neg_fp"), "n_neg": r.get("n_neg"),
                                         "n_pos": r.get("n_pos")} for r in skip]
    recs = [r for r in recs if r not in skip]
    unsplit = [r for r in recs if not r.get("cluster") and not r.get("abstain")][:1]
    parts = [r for r in recs if r.get("cluster") and not r.get("abstain")][:SY.MAX_CLAUSES]
    if skip and not unsplit and not parts:
        log["abstain"] = "every structure record reports separated false (%d skipped)" % len(skip)
        return [], log
    try:
        cl = SY.candidate_list(unsplit, parts, cap)
    except SY.Abstain as e:
        log["abstain"] = e.args[0]
        return [], log
    out = []
    for c in cl:
        doc, dropped = SY.to_profile(targets[0], c)
        if not doc["clauses"] or not all(x["atoms"] for x in doc["clauses"]):
            log["refused"].append({"id": c["id"], "why": "a clause lost every atom"})
            continue
        diff, rep, why = compile_diff(file_text, doc)
        if not why and any(SL_NOPACK_RX.search(p) for p in _diff_paths(diff)):
            why = "nopack: the diff touches the content pack, catalog or lock"
        if why:
            log["refused"].append({"id": c["id"], "why": why})
            continue
        supplied = ["transform_menu"] if any(a["a"] in DECODE for x in doc["clauses"] for a in x["atoms"]) else []
        out.append({"candidate_id": "s" + hashlib.sha256(diff.encode()).hexdigest()[:16], "diff": diff, "template": TEMPLATE,
                    "meta": {"value": None, "value_source": "synth", "lib_freq": 0, "synth_id": c["id"], "synth_rank": c["rank"],
                             "synth_source": c.get("source"), "dropped": len(dropped),
                             "dropped_why": SY.dropped_why(dropped), "supplied": supplied,
                             "capacity_high": c["capacity_high"], "profile_sha256": P1.sha256_profile(doc),
                             "dispatch": rep["labels"][0]["dispatch"] if rep["labels"] else {},
                             "inputs": {"value": "acquired", "label": "supplied"}}})
    log["candidates"] = len(out)
    return out, log
