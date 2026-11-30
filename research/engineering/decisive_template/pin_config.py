"""Fill the decisive config template at the draw (template, unpinned until then).

  python3 -I -B pin_config.py --template decisive_config.template.json --repo REPO_ROOT --values draw.json --out run.json
  python3 -I -B pin_config.py --template decisive_config.template.json --repo REPO_ROOT --hashes   (print tree hashes only)

draw.json maps each placeholder (DRAW_*, PIN_* other than PIN_TREE_SHA) to its value; a list value replaces a
one-element list holding the placeholder. Its "_checks" object holds fill-time check values that are not copied into
the config (gate_t_build_sha256, e0_file; see fill_checks). program_dir becomes absolute under REPO_ROOT and program_sha256 is the
harness tree hash of the include-filtered copy (harness_v2.copy_program, then arm_harness.tree_sha), the same
computation the harness checks. The output is refused while any placeholder remains, while an arm is marked NOT BUILT,
or when system ids repeat. --omit ARM=REASON drops an arm and records it with its reason in the output's _omitted list
(--omit A1 alone records the PI's ruling: A1 deferred, H-A2-2 not read until A1 is frozen)."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "arm_harness"))
import harness_v2  # noqa: E402
import arm_harness as v1  # noqa: E402
from arm_harness import tree_sha  # noqa: E402


def tree_hash(program_dir, include):
    dst = os.path.join(tempfile.mkdtemp(prefix="pin-"), "p")
    harness_v2.copy_program(program_dir, dst, include)
    return tree_sha(dst)


def placeholders(x, found=None):
    found = [] if found is None else found
    if isinstance(x, dict):
        for k, v in x.items():
            if not k.startswith("_"):
                placeholders(v, found)
    elif isinstance(x, list):
        for v in x:
            placeholders(v, found)
    elif isinstance(x, str) and (x.startswith("DRAW_") or x.startswith("PIN_")):
        found.append(x)
    return found


def fill(x, values):
    if isinstance(x, dict):
        return {k: fill(v, values) for k, v in x.items()}
    if isinstance(x, list):
        out = []
        for v in x:  # a placeholder element whose value is a list is spliced in place
            if isinstance(v, str) and isinstance(values.get(v), list):
                out += list(values[v])
            else:
                out.append(fill(v, values))
        return out
    if isinstance(x, str) and x in values:
        return values[x]
    return x


A1_DEFERRED = "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"  # PI ruling, 2026-11-29


def fill_checks(cfg, checks):
    """Fill-time consistency (contract falsifier, #195 scan): in a decisive config forbid.sha256 and forbid.markers are
    non-empty, and the gate's T build hash, the engine's rebuild.received_artifact_sha256 and the E0 file name
    e0/<name>.json all name the same artifact. checks: {"gate_t_build_sha256", "e0_file"} from the values file's
    "_checks"; the engine file is read from the filled config and must match engine_sha256."""
    problems = []
    if not cfg.get("decisive", True):
        return problems
    for k in ("sha256", "markers"):
        if not [x for x in cfg.get("forbid", {}).get(k, []) if str(x).strip()]:
            problems.append("decisive config: forbid.%s is empty" % k)
    t = str(checks.get("gate_t_build_sha256") or "")
    e0 = str(checks.get("e0_file") or "")
    if not t or not e0:
        problems.append("decisive config: _checks needs gate_t_build_sha256 and e0_file")
        return problems
    eng_path = cfg.get("engine")
    try:
        raw = open(eng_path, "rb").read()
    except (OSError, TypeError):
        return problems + ["engine file %r cannot be read" % eng_path]
    if hashlib.sha256(raw).hexdigest() != cfg.get("engine_sha256"):
        problems.append("engine file sha256 != engine_sha256")
    recv = str((json.loads(raw).get("rebuild") or {}).get("received_artifact_sha256") or "")
    m = re.match(r"^(?:.*/)?e0/([0-9a-f]{64})\.json$", e0)
    name = m.group(1) if m else None
    if name is None:
        problems.append("e0_file must be e0/<sha256>.json, got %r" % e0)
    if not (t == recv == name):
        problems.append("gate T build %s, engine received_artifact_sha256 %s and E0 name %s differ" % (t, recv or None, name))
    return problems


def name_false_positives(cfg):
    """forbid.names is a substring test on every path name under the mounted roots (arm_harness.name_scan). A name
    that matches a path of this host's system roots (say "gko" in .../Hongkong_Post_Root_CA_3.crt, or "hidden" in Go's
    embed testdata) makes the harness refuse every run, so the fill refuses it instead, naming the first hit."""
    roots = [r for r in list(cfg.get("system_ro", v1.SYSTEM_RO)) + list(cfg.get("tools_ro", [])) if os.path.lexists(r)]
    problems = []
    for n in cfg.get("forbid", {}).get("names", []):
        hits = v1.name_scan(roots, [n], [])
        if hits:
            problems.append("forbid name %r matches a host system path (%d hits, first %s): every run would be "
                            "refused; use a more specific name" % (n, len(hits), hits[0].split(": ", 1)[-1]))
    return problems


def pin(template, repo, values, omit=()):
    """omit: {arm name: reason}; every omission must carry its reason, which the config records."""
    cfg = json.loads(json.dumps(template))
    omit = dict(omit)
    problems = ["omitting %s needs a reason" % k for k, v in sorted(omit.items()) if not str(v or "").strip()]
    cfg["arms"] = [a for a in cfg["arms"] if a["name"] not in omit]
    if omit:
        cfg["_omitted"] = [{"arm": k, "reason": omit[k]} for k in sorted(omit)]
    for a in cfg["arms"]:
        if "NOT BUILT" in a.get("_status", ""):
            problems.append("arm %s is not built" % a["name"])
            continue
        a["program_dir"] = os.path.join(os.path.abspath(repo), a["program_dir"])
        a["program_sha256"] = tree_hash(a["program_dir"], a["program_include"])
    checks = values.get("_checks", {})
    cfg = fill(cfg, {k: v for k, v in values.items() if k != "_checks"})
    cfg.pop("_status", None)
    problems += ["placeholder left: " + p for p in sorted(set(placeholders(cfg)))]
    sids = [a.get("system_id") for a in cfg["arms"]]
    if len(set(sids)) != len(sids) or None in sids:
        problems.append("system ids must be distinct: %s" % sids)
    if not [p for p in problems if p.startswith("placeholder left")]:
        problems += fill_checks(cfg, checks)
        decisive = cfg.get("decisive", True)
        extra = values.get("PIN_FORBID_NAMES_EXTRA")
        if decisive and not (isinstance(extra, list) and [x for x in extra if str(x).strip()]):
            problems.append("decisive config: PIN_FORBID_NAMES_EXTRA (the key holder's custody names) is empty")
        if decisive and values.get("_scan_host", True) is not True:
            problems.append("decisive config: _scan_host may not be turned off")
        if values.get("_scan_host", True):
            problems += name_false_positives(cfg)
    return cfg, problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--values")
    ap.add_argument("--out")
    ap.add_argument("--omit", action="append", default=[], help="ARM=REASON; --omit A1 alone records the PI's A1 deferral")
    ap.add_argument("--hashes", action="store_true")
    a = ap.parse_args(argv)
    t = json.load(open(a.template))
    if a.hashes:
        for arm in t["arms"]:
            if "NOT BUILT" not in arm.get("_status", ""):
                print(arm["name"], tree_hash(os.path.join(a.repo, arm["program_dir"]), arm["program_include"]))
        return 0
    omit = {}
    for o in a.omit:
        k, _, v = o.partition("=")
        omit[k] = v if v else (A1_DEFERRED if k == "A1" else "")
    cfg, problems = pin(t, a.repo, json.load(open(a.values)) if a.values else {}, omit)
    if problems:
        print("\n".join("refused: " + p for p in problems), file=sys.stderr)
        return 2
    with open(a.out, "w") as f:
        json.dump(cfg, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
