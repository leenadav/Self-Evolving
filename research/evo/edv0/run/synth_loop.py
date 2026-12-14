"""SYNTH-1 in the loop (dev-only, R, opt-in; SYNTH0_DESIGN rev 0.6 sections 4-7).

From the gap's acquired STRUCT-0 records (adapter --infer-structure, knowledge kind "structure"), SYNTH-1 builds at most 6
candidate profile/1 documents (run/synth.py). The ONE shared compiler (profile1/compile.py) compiles each one into a sparse copy
of the files it touches, and the change becomes a unified diff against the current tree. Each diff is an ordinary loop
candidate (template "synth"): one build and one dev replay, charged against the gap's cap, then the usual dev check, witness
recheck and gate. There is no SYNTH-specific acceptance rule.

Refusals, each recorded with a reason and never built:
- nopack (PI ruling): a candidate whose compile would add a content-pack or serve-catalog entry, or touch the content lock.
  Under R1a the label T is SUPPLIED; the catalog residue of the removed family is a known inflation.
- a diff touching a frozen path (the adapter's own check).
"""
import difflib
import hashlib
import os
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
        rep = P1.apply(tmp, [doc])
        if any(e.get("catalog") != "present" for e in rep["labels"]):
            return None, rep, "nopack: the compile would add a content-pack or catalog entry"
        touched = list(rep.get("touched") or [])
        if any(t in NOPACK for t in touched):
            return None, rep, "nopack: the compile touches the content pack, catalog or lock"
        parts = []
        for rel in touched:
            with open(os.path.join(tmp, rel)) as f:
                after = f.read()
            if after != before.get(rel):
                parts.append(_unified(rel, before.get(rel), after))
        return "".join(parts), rep, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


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
    unsplit = [r for r in recs if not r.get("cluster") and not r.get("abstain")][:1]
    parts = [r for r in recs if r.get("cluster") and not r.get("abstain")][:SY.MAX_CLAUSES]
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
        if why:
            log["refused"].append({"id": c["id"], "why": why})
            continue
        supplied = ["transform_menu"] if any(a["a"] in DECODE for x in doc["clauses"] for a in x["atoms"]) else []
        out.append({"candidate_id": "s" + hashlib.sha256(diff.encode()).hexdigest()[:16], "diff": diff, "template": TEMPLATE,
                    "meta": {"value": None, "value_source": "synth", "lib_freq": 0, "synth_id": c["id"], "synth_rank": c["rank"],
                             "synth_source": c.get("source"), "dropped": len(dropped), "supplied": supplied,
                             "capacity_high": c["capacity_high"], "profile_sha256": P1.sha256_profile(doc),
                             "dispatch": rep["labels"][0]["dispatch"] if rep["labels"] else {},
                             "inputs": {"value": "acquired", "label": "supplied"}}})
    log["candidates"] = len(out)
    return out, log
