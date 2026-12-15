#!/usr/bin/env python3
"""WHOLE-FAMILY dev gaps (WF-1): remove EVERY detection rule of one already-burned family from an isolated detector copy.

Dev only. The spec of each set is private dev data (it names the family), kept outside git with the patches and the traffic;
public records carry only the opaque set id (wf-a, wf-b, ...) and counts (Lee card 14 Dec 16:43Z).

  python3 whole_family.py make  SPEC BASE_TREE OUT_PATCH        write the removal as a unified diff (patch -p1, as dev_run applies it)
  python3 whole_family.py traffic SPEC CASES_JSON OUTDIR [--extra JSONL ...]
                                                                labelled traffic: every default-config stream/datagram case of the
                                                                frozen answers (make_traffic.py rows, its dev/holdout rule), family_case
                                                                marking the family's rows; writes traffic_{dev,holdout}.jsonl + counts.
                                                                --extra: also the family-labelled rows of earlier dev traffic files
                                                                (e.g. spec_gen.py positives), with their own split, ids not repeated
  python3 whole_family.py check SPEC PATCH BASE_TREE TRAFFIC... [--work DIR] [--out REPORT_JSON] [--no-go] [--go-test]
  python3 whole_family.py strip SPEC LEARNER_TREE [--go-only] [--repin-pack] [--tokenize-label [--token TOKEN]] [--out REPORT_JSON]
                                                                LEARNER-SIDE ONLY, after the patch: remove the family's expected
                                                                outputs from the learner's clone (the evaluator's copy stays untouched
                                                                for the 0-regression check). See strip() for what it removes.
  python3 whole_family.py --self-test

SPEC (JSON): {"set": "wf-x", "family": NAME, "base": COMMIT, "identifiers": [lowercase stems of the family's Go identifiers],
              "case_stems": [stems that mark the family's frozen case ids; default: identifiers],
              "ops": [{"op": "delete", "file": F} | {"op": "replace", "file": F, "old": TEXT, "new": TEXT} | {"op": "append", "file": F, "text": TEXT}, ...]}
A replace's old text must occur exactly once and a deleted file must exist; otherwise the spec is wrong (fix the spec, never the patch).

check refuses the gap set unless, on a fresh copy of BASE_TREE:
  C1 the patch applies with `patch -p1` (exactly as run/dev_run.py --knockout-patch applies it) and reproduces from the spec;
  C2 `go build ./...` and `go vet ./...` pass on the pinned Go, offline (GOTOOLCHAIN=local GOPROXY=off, vendored);
  C3 no identifier stem of the family remains in Go code outside string literals and comments (labels are vocabulary, kept);
  C4 on the family's rows of TRAFFIC (label == family or family_case), the base build answers the label and the gap build
     answers it on none of them (the family is gone, not weakened);
  C5 every other row's projection is identical on the base and gap builds (no collateral; refusal condition, plan R2).
  C6 no residue term of the spec (the family's blanked catalog/pack strings, aliases, ports, identifier stems; the bare label is
     masked first and stays) remains in any non-test file under go/ (vendor excluded; JSON, strings and comments included) or in
     migration/fixtures/content.json (the pack's byte-identical copy). *_test.go hits are counted as R (requirement inventory);
     so are files the spec lists in "c6_exempt" (the digest-pinned content pack: a blank changes the release digest that every
     frozen answer records), reported as c6_exempt_residue_R.
  T  (recorded) `go test -short ./...` on the base and the gap tree: tests that fail on the gap tree only (--go-test).
  R  (recorded, never a refusal under scope R1a) residue: occurrences of the family label and stems anywhere under go/ (vendor
     excluded), strings, comments and data files included (content pack, serve catalog profiles, hint and display lists). It is
     known inflation for any operator that reads those files (red-team RT-0 F3); a counted family needs them blanked.
The report holds counts per split and shas only: no family name, no hex.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(HERE)
if EDV0 not in sys.path:
    sys.path.insert(0, EDV0)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    with open(p, "rb") as f:
        return sha256_bytes(f.read())


def load_spec(path):
    with open(path) as f:
        spec = json.load(f)
    for k in ("set", "family", "ops", "identifiers"):
        if k not in spec:
            raise SystemExit("spec %s lacks %r" % (path, k))
    if not re.match(r"^wf-[a-z0-9]+$", spec["set"]):
        raise SystemExit("set id must be opaque (wf-...): %r" % spec["set"])
    return spec


def apply_ops(tree, spec):
    """Apply the spec's ops in place; returns the sorted list of touched files."""
    touched = set()
    for i, op in enumerate(spec["ops"]):
        p = os.path.join(tree, op["file"])
        if op["op"] == "delete":
            if not os.path.isfile(p):
                raise SystemExit("op %d: %s does not exist; fix the spec" % (i, op["file"]))
            os.remove(p)
        elif op["op"] == "replace":
            with open(p) as f:
                s = f.read()
            n = s.count(op["old"])
            if n != 1 or op["old"] == op["new"]:
                raise SystemExit("op %d: old text occurs %d times in %s; fix the spec, never the patch" % (i, n, op["file"]))
            with open(p, "w") as f:
                f.write(s.replace(op["old"], op["new"]))
        elif op["op"] == "append":   # e.g. a generic helper the family's file also served moves next to its other user
            if not os.path.isfile(p) or not op["text"]:
                raise SystemExit("op %d: cannot append to %s; fix the spec" % (i, op["file"]))
            with open(p, "a") as f:
                f.write(op["text"])
        else:
            raise SystemExit("op %d: unknown op %r" % (i, op["op"]))
        touched.add(op["file"])
    return sorted(touched)


def _diff_one(base_tree, new_tree, rel):
    a, b = os.path.join(base_tree, rel), os.path.join(new_tree, rel)
    la = "a/" + rel
    lb = "b/" + rel if os.path.exists(b) else "/dev/null"
    r = subprocess.run(["diff", "-u", "--label", la, "--label", lb, a, b if os.path.exists(b) else "/dev/null"],
                       capture_output=True, text=True)
    if r.returncode not in (0, 1):
        raise SystemExit("diff failed on %s: %s" % (rel, r.stderr))
    return r.stdout


def make_patch(spec, base_tree):
    with tempfile.TemporaryDirectory(prefix="wf_make_") as tmp:
        touched = [op["file"] for op in spec["ops"]]
        for rel in set(touched):
            src = os.path.join(base_tree, rel)
            if os.path.isfile(src):
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                shutil.copy2(src, os.path.join(tmp, rel))
        files = apply_ops(tmp, spec)
        return "".join(_diff_one(base_tree, tmp, rel) for rel in files)


def copy_tree(src, dst):
    shutil.copytree(src, dst, symlinks=True)


def apply_patch(tree, patch_path):
    r = subprocess.run(["patch", "-p1", "--forward", "--batch", "-s", "-d", tree, "-i", os.path.abspath(patch_path)],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr)[-500:]


SEPARATOR = r"[-_\s.]?"


def variant_re(term):
    """Regex source matching a strip term in every spelling variant: hyphen, space, underscore, dot, camel and joined forms
    (with re.I). A one-word alphanumeric term (separators ignored) may have one optional separator between any two characters,
    so "ab-cd" also matches "AbCd", "ab cd", "AB_CD" and "abcd". Longer phrases and terms with other characters (ports,
    descriptions) match exactly. KH finding, 15 Dec: a hyphenated vendor spelling was missed by the exact term list."""
    core = re.sub(r"[-_\s.]+", "", term.lower())
    if not core.isalnum() or len(core) > 40 or len(term.split()) > 2:
        return re.escape(term)
    # joined (also inside identifiers: camel and run-together forms), or separated but then as a whole word, so that
    # ordinary text such as "elif x" or "ok as a" is not read as a separated spelling of a short stem
    return "(?:%s|(?<![a-z0-9])%s(?![a-z0-9]))" % (re.escape(core), SEPARATOR.join(re.escape(c) for c in core))


def terms_re(terms):
    return re.compile("|".join(variant_re(t) for t in sorted(set(terms), key=len, reverse=True)), re.I)


STRING_OR_COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|`[^`]*`|\'(?:\\.|[^\'\\\n])+\'', re.S)


def residual_identifiers(tree, stems):
    """Go files (under go/, vendor excluded) whose code, with strings and comments stripped, still contains a stem."""
    hits = {}
    pat = terms_re(stems)
    for root, dirs, files in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        for fn in files:
            if fn.endswith(".go"):
                p = os.path.join(root, fn)
                with open(p, encoding="utf-8", errors="replace") as f:
                    code = STRING_OR_COMMENT.sub(" ", f.read())
                n = len(pat.findall(code))
                if n:
                    hits[os.path.relpath(p, tree)] = n
    return hits


def residue(tree, terms):
    """{relative path: count} of the terms (case-insensitive) in every file under go/ except vendor/."""
    out = {}
    pat = terms_re(terms)
    for root, dirs, files in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        for fn in files:
            p = os.path.join(root, fn)
            with open(p, encoding="utf-8", errors="replace") as f:
                n = len(pat.findall(f.read()))
            if n:
                out[os.path.relpath(p, tree)] = n
    return dict(sorted(out.items()))


def residue_terms_left(tree, label, terms, exempt=()):
    """C6: {relative path: count} of residue terms in non-test files under go/ (vendor excluded) and the pack copy in migration/,
    and the same for *_test.go files, after masking the bare label."""
    if not terms:
        return {}, {}
    pat = terms_re(terms)
    lab = re.compile(re.escape(label), re.I)
    files = []
    for root, dirs, fns in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        files += [os.path.join(root, f) for f in fns]
    copy = os.path.join(tree, "migration", "fixtures", "content.json")
    if os.path.isfile(copy):
        files.append(copy)
    code, other = {}, {}
    for p in files:
        with open(p, encoding="utf-8", errors="replace") as f:
            n = len(pat.findall(lab.sub(" ", f.read())))
        rel = os.path.relpath(p, tree)
        if n:
            (other if p.endswith("_test.go") or rel in exempt else code)[rel] = n
    return dict(sorted(code.items())), dict(sorted(other.items()))


def go_test_failures(tree, cache):
    from adapter.protocol import build as B
    r = B.go_test(tree, "", cache, packages=("./...",), timeout=3600)
    return r.get("result"), set(r.get("failed") or [])


def go_build_vet(tree, cache):
    from adapter.protocol import build as B
    gr = B.goroot()
    env = B._env(gr, cache)
    out = {}
    for name, argv in (("build", ["go", "build", "./..."]), ("vet", ["go", "vet", "./..."])):
        r = subprocess.run(B._jail(argv), cwd=os.path.join(tree, "go"), env=env, capture_output=True, text=True, timeout=1800,
                           stdin=subprocess.DEVNULL)
        out[name] = {"ok": r.returncode == 0, "tail": "" if r.returncode == 0 else (r.stderr or r.stdout)[-1500:]}
    return out


def load_rows(paths):
    rows = []
    for p in paths:
        with open(p) as f:
            rows.extend(json.loads(x) for x in f if x.strip())
    return rows


def project_rows(binary, rows):
    from adapter.protocol import frames as FR
    from adapter.protocol import observe as OB
    items = []
    for r in rows:
        recs = [(d, bytes.fromhex(h)) for d, h in r["records"]] if r.get("records") else [("C", bytes.fromhex(r["hex"]))]
        items.append((r["input_id"], FR.encode(r.get("transport", "tcp"), recs, int(r.get("server_port") or 0))))
    return OB.project_bytes(binary, items)


def label_of_projection(p):
    """observe.project: '<status>[ <family>]'; identified answers compare by family (versioned labels by their prefix)."""
    parts = p.split(" ", 1)
    return parts[1] if parts[0] == "identified" and len(parts) == 2 else "!" + parts[0].lstrip("!")


def family_matches(label, fam):
    return label == fam or label.split("/")[0] == fam


def compare(rows, base_proj, gap_proj, fam):
    rep = {"family_rows": {}, "other_rows": {}, "other_changed": 0, "family_still_answered": 0, "family_base_not_answered": 0}
    for r in rows:
        split = r.get("split") or "none"
        b, g = base_proj.get(r["input_id"], "!missing"), gap_proj.get(r["input_id"], "!missing")
        is_fam = family_matches(r.get("label") or "", fam) or bool(r.get("family_case"))
        if is_fam:
            s = rep["family_rows"].setdefault(split, {"rows": 0, "base_answers_family": 0, "gap_answers_family": 0, "gap_projection_changed": 0})
            s["rows"] += 1
            bf, gf = family_matches(label_of_projection(b), fam), family_matches(label_of_projection(g), fam)
            s["base_answers_family"] += bf
            s["gap_answers_family"] += gf
            s["gap_projection_changed"] += b != g
            rep["family_still_answered"] += gf
            rep["family_base_not_answered"] += (family_matches(r.get("label") or "", fam) and not bf)
        else:
            s = rep["other_rows"].setdefault(split, {"rows": 0, "changed": 0})
            s["rows"] += 1
            s["changed"] += b != g
            rep["other_changed"] += b != g
    return rep


def traffic_rows(spec, cases_path):
    from dev_gaps import make_traffic as MT
    with open(cases_path, "rb") as f:
        raw = f.read()
    rows = MT.rows(json.loads(raw)["cases"], sha256_bytes(raw), (), spec.get("base", "?"), every=True)
    fam = spec["family"]
    stems = [x.lower() for x in spec.get("case_stems", spec["identifiers"])]   # the family's own negative cases (half, malformed)
    for r in rows:
        case_id = r["source"].rsplit(" id=", 1)[1]
        r["label_source"] = "reference"
        r["family_case"] = fam in case_id or any(st in case_id.lower() for st in stems) or family_matches(r["label"], fam)
    return rows


def detector_labelled(row):
    """RT-1: the row's label came from a detector that still holds the family's rules (spec_gen.py keeps only inputs the base
    build identifies as the family), not from the frozen reference answers (parity cases, pc-*)."""
    return not row["input_id"].startswith("pc-") or "spec_gen" in row.get("source", "") or row.get("label_source") == "detector"


def extra_rows(spec, paths, seen):
    out = []
    for r in load_rows(paths):
        if family_matches(r.get("label") or "", spec["family"]) and r["input_id"] not in seen and r.get("split") in ("dev", "holdout"):
            seen.add(r["input_id"])
            out.append(dict(r, family_case=True, label_source="detector" if detector_labelled(r) else "reference"))
    return out


def write_traffic(spec, cases_path, outdir, extra=()):
    rows = traffic_rows(spec, cases_path)
    rows += extra_rows(spec, extra, set(r["input_id"] for r in rows))
    os.makedirs(outdir, exist_ok=True)
    counts = {}
    for split in ("dev", "holdout"):
        sel = [r for r in rows if r["split"] == split]
        with open(os.path.join(outdir, "traffic_%s.jsonl" % split), "w") as f:
            for r in sel:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        fam_lab = [r for r in sel if family_matches(r["label"], spec["family"])]
        counts[split] = {"rows": len(sel), "family_rows": sum(r["family_case"] for r in sel),
                         "family_labelled_from_cases": sum(1 for r in fam_lab if r["input_id"].startswith("pc-")),
                         "family_labelled_generated": sum(1 for r in fam_lab if not r["input_id"].startswith("pc-")),
                         "family_labelled_by_detector_with_rules": sum(1 for r in fam_lab if detector_labelled(r)),
                         "family_labelled": sum(family_matches(r["label"], spec["family"]) for r in sel),
                         "sha256": sha_file(os.path.join(outdir, "traffic_%s.jsonl" % split))}
    return {"set": spec["set"], "cases_sha256": sha_file(cases_path), "splits": counts,
            "extra_sha256": dict((os.path.basename(os.path.dirname(x)) + "/" + os.path.basename(x), sha_file(x)) for x in extra)}


def check(spec_path, patch_path, base_tree, traffic, work, run_go=True, go_test=False):
    from adapter.protocol import build as B
    spec = load_spec(spec_path)
    os.makedirs(work, exist_ok=True)
    rep = {"set": spec["set"], "base": spec.get("base"), "spec_sha256": sha_file(spec_path), "patch_sha256": sha_file(patch_path),
           "traffic_sha256": dict((os.path.basename(t), sha_file(t)) for t in traffic), "checks": {}}
    with open(patch_path) as f:
        rep["checks"]["C1_reproduces"] = make_patch(spec, base_tree) == f.read()
    gap = os.path.join(work, "gap_tree")
    if os.path.exists(gap):
        shutil.rmtree(gap)
    copy_tree(base_tree, gap)
    ok, msg = apply_patch(gap, patch_path)
    rep["checks"]["C1_applies"] = ok
    if not ok:
        rep["error"] = msg
        return rep
    hits = residual_identifiers(gap, spec["identifiers"])
    rep["checks"]["C3_no_residual_identifiers"] = not hits
    rep["residual_identifier_files"] = len(hits)
    rep["residual_identifier_hits"] = sum(hits.values())
    rep["residue_R"] = residue(gap, [spec["family"]] + spec["identifiers"])
    c6, c6_other = residue_terms_left(gap, spec["family"], spec.get("residue_terms", []), spec.get("c6_exempt", []))
    rep["checks"]["C6_no_residue_terms"] = not c6
    rep["residue_terms"] = len(spec.get("residue_terms", []))
    rep["residue_terms_left"] = c6
    rep["residue_terms_left_in_tests_or_exempt_R"] = c6_other
    if not run_go:
        return rep
    cache = os.path.join(work, "cache")
    bv = go_build_vet(gap, cache)
    rep["checks"]["C2_build"], rep["checks"]["C2_vet"] = bv["build"]["ok"], bv["vet"]["ok"]
    if not (bv["build"]["ok"] and bv["vet"]["ok"]):
        rep["error"] = (bv["build"]["tail"] + bv["vet"]["tail"])[-1500:]
        return rep
    builds = {}
    for name, tree in (("base", base_tree), ("gap", gap)):
        res = B.compile_tree(tree, os.path.join(work, "bin_" + name), cache)
        if not res["ok"]:
            rep["error"] = "%s build: %s" % (name, res["error"][-800:])
            return rep
        builds[name] = res
        rep["%s_binary_sha256" % name] = res["artifact_sha256"]
    rows = load_rows(traffic)
    bp = project_rows(builds["base"]["artifact"], rows)
    gp = project_rows(builds["gap"]["artifact"], rows)
    cmp_ = compare(rows, bp, gp, spec["family"])
    rep.update(cmp_)
    fam_total = sum(s["rows"] for s in cmp_["family_rows"].values())
    base_ans = sum(s["base_answers_family"] for s in cmp_["family_rows"].values())
    rep["checks"]["C4_family_gone"] = fam_total > 0 and base_ans > 0 and cmp_["family_still_answered"] == 0
    rep["checks"]["C5_no_collateral"] = cmp_["other_changed"] == 0
    if go_test:
        rb, fb = go_test_failures(base_tree, cache)
        rg, fg = go_test_failures(gap, cache)
        rep["go_test_T"] = {"base_result": rb, "gap_result": rg, "base_failed": len(fb), "gap_failed": len(fg),
                            "gap_only_failed": sorted(fg - fb), "base_only_failed": sorted(fb - fg)}
    rep["ok"] = all(rep["checks"].values())
    return rep


GZ_MTIME = 0


def _term_re(spec):
    return terms_re([spec["family"]] + spec["identifiers"] + spec.get("variant_terms", []))


def _load_json(p):
    import gzip
    if p.endswith(".gz"):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _dump_json(p, doc):
    import gzip
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    if p.endswith(".gz"):
        with open(p, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=GZ_MTIME, filename="") as f:
                f.write(text.encode("utf-8"))
    else:
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


def strip_json(p, pat):
    """Drop the elements of the document's case/entry lists ("cases", "entries", or a top-level list) whose JSON text names
    the family. Returns (dropped, kept) or None when the file has no such list."""
    doc = _load_json(p)
    keys = [k for k in ("cases", "entries") if isinstance(doc, dict) and isinstance(doc.get(k), list)]
    if isinstance(doc, list):
        kept = [x for x in doc if not pat.search(json.dumps(x))]
        dropped = len(doc) - len(kept)
        doc = kept
    elif keys:
        dropped = kept_n = 0
        for k in keys:
            kept = [x for x in doc[k] if not pat.search(json.dumps(x))]
            dropped += len(doc[k]) - len(kept)
            kept_n += len(kept)
            doc[k] = kept
            if "count" in doc and isinstance(doc["count"], int) and k == "entries":
                doc["count"] = len(kept)
        kept = [None] * kept_n
    else:
        return None
    if dropped:
        _dump_json(p, doc)
    return dropped, len(kept)


def strip_python(p, pat):
    """Replace each top-level function whose text names the family by a stub that returns [] (callers extend lists)."""
    with open(p, encoding="utf-8") as f:
        lines = f.read().split("\n")
    out, i, stubbed = [], 0, 0
    while i < len(lines):
        if lines[i].startswith("def "):
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                j += 1
            while j > i + 1 and not lines[j - 1].strip():
                j -= 1
            block = lines[i:j]
            if pat.search("\n".join(block)):
                head = i
                while not lines[head].rstrip().endswith(":"):
                    head += 1
                out += lines[i:head + 1] + ["    return []"]
                stubbed += 1
            else:
                out += block
            i = j
        else:
            out.append(lines[i])
            i += 1
    if stubbed:
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
    return stubbed


GO_STRING_ITEM = r'"[^"\n]*(?:%s)[^"\n]*"'


def strip_go_test(p, pat):
    """Remove string literals naming the family from Go string-list literals in a _test.go file (test selections)."""
    with open(p, encoding="utf-8") as f:
        s = f.read()
    item = GO_STRING_ITEM % pat.pattern
    new = re.sub(item + r",\s*", "", s, flags=re.I)
    new = re.sub(r",\s*" + item, "", new, flags=re.I)
    new = re.sub(r"\{\s*" + item + r"\s*\}", "{}", new, flags=re.I)
    if new != s:
        with open(p, "w", encoding="utf-8") as f:
            f.write(new)
    return len(re.findall(item, s, re.I)) - len(re.findall(item, new, re.I))


PACK = "go/internal/content/pack.json"
PACK_COPY = "migration/fixtures/content.json"
PACK_PLACEHOLDER = "application"   # content_pack.py check refuses an empty description; a neutral word says nothing


# sha256 of protocol-detector tools/content_pack.py at the pinned bases (e5c0f90 and 352b00c: same bytes). The file is
# executed by repin_pack, so a tree whose copy differs is refused BEFORE any import (CF, #500 review): a candidate or knockout
# that touched tools/ must never get its code run inside the custody step.
CONTENT_PACK_TOOL_SHA256 = "28892557ec8abf0b3228c35619fa2d48616799ee2fb885fbafe77602f4d075a2"


def _load_content_pack_tool(tree, pin=CONTENT_PACK_TOOL_SHA256):
    """The tree's tools/content_pack.py (the base's digest code, CJ1), read once and executed from those bytes only if they match the pin.
    Returns (module, sha256)."""
    import types
    path = os.path.join(tree, "tools", "content_pack.py")
    if not os.path.isfile(path):
        raise SystemExit("--repin-pack needs %s (run it before --go-only removes tools/; strip does that in order)" % path)
    with open(path, "rb") as f:
        data = f.read()   # read once; the hash and the execution use these same bytes (no import of the path, so no
    got = sha256_bytes(data)   # cached .pyc and no window between hashing and loading: CF, #500 review)
    if got != pin:
        raise SystemExit("tools/content_pack.py sha256 %s is not the pinned %s; refusing to execute it" % (got, pin))
    mod = types.ModuleType("wf_content_pack")
    mod.__file__ = path
    name = mod.__name__
    sys.modules[name] = mod   # dataclasses and the like look the module up while it executes
    try:
        exec(compile(data, path, "exec"), mod.__dict__)
    finally:
        sys.modules.pop(name, None)
    return mod, got


def repin_pack(spec, tree, tool_pin=CONTENT_PACK_TOOL_SHA256, rename_to=None, relock_ledger=False):
    """LEARNER SIDE ONLY. Blank the family's application entry in the content pack (description -> placeholder, ports and
    aliases -> []), keep its name and every other field, and recompute the pack's own release block (application_catalog
    component and release digest) with the tree's content_pack.py, so the binary still loads the pack. The lock, history
    and content tests of the learner tree then disagree (learner-side Go tests stay off); raw replay records carry the new
    content digest; the evaluator keeps the real pack. Refuses unless the tool reproduces the pack's stored digests and
    canonical layout first."""
    cp, tool_sha = _load_content_pack_tool(tree, tool_pin)
    path = os.path.join(tree, PACK)
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    pack = json.loads(raw)
    rel = pack["release"]
    if cp.dumps(pack) != raw:
        raise SystemExit("pack.json is not in the tool's canonical layout; refusing to rewrite it")
    if cp.application_component(pack["applications"]) != rel["components"]["application_catalog"] or \
            cp.release_digest(rel["components"]) != rel["digest"]:
        raise SystemExit("the tree's content_pack.py does not reproduce the pack's stored digests; refusing")
    hit = [a for a in pack["applications"] if a["name"] == spec["family"]]
    if len(hit) != 1:
        raise SystemExit("the pack has %d application entries named by the spec's family" % len(hit))
    app, before = hit[0], json.loads(json.dumps(rel))
    app["description"], app["standard_ports"], app["secure_ports"], app["aliases"] = PACK_PLACEHOLDER, [], [], []
    if rename_to:
        if any(a["name"] == rename_to for a in pack["applications"]) or rename_to in pack.get("protocol_names", {}).values():
            raise SystemExit("the token %s already names something in the pack" % rename_to)
        app["name"] = rename_to
        pack["applications"].sort(key=lambda a: a["name"])   # the pack keeps its applications in name order
    rel["components"] = dict(rel["components"], application_catalog=cp.application_component(pack["applications"]))
    rel["digest"] = cp.release_digest(rel["components"])
    text = cp.dumps(pack)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    copy = os.path.join(tree, PACK_COPY)
    copied = os.path.isfile(copy)
    if copied:
        with open(copy, "w", encoding="utf-8") as f:
            f.write(text)
    relocked = relock(tree, cp, before, rel) if relock_ledger else None
    return {"old_release_digest": before["digest"], "new_release_digest": rel["digest"], "relock": relocked,
            "old_application_catalog": before["components"]["application_catalog"],
            "new_application_catalog": rel["components"]["application_catalog"], "copy_rewritten": copied,
            "content_pack_tool_sha256": tool_sha, "old_pack_sha256": sha256_bytes(raw.encode("utf-8")),
            "pack_sha256": sha256_bytes(text.encode("utf-8"))}


LEDGER = "go/internal/content/lock.json"
CATALOG = "go/internal/serve/catalog.json"


def _json_object_span(text, key, value):
    """(start, end) of the one pretty-printed array element whose "key": "value" line is in it (indent 1, elements at two
    spaces), or None."""
    hits = [m.start() for m in re.finditer(r'\n   "%s": "%s",' % (re.escape(key), re.escape(value)), text)]
    if len(hits) != 1:
        return None if not hits else SystemExit
    a = text.rfind("\n  {", 0, hits[0])
    b = text.find("\n  }", hits[0]) + len("\n  }")
    return a, b


def align_catalog(tree, token):
    """Keep the serve catalog consistent with the tokenized engine and pack (its consistency test then passes): drop the
    family-profile element of the token (the engine no longer identifies it) and give the token's application element the
    pack's placeholder description. Returns what changed."""
    path = os.path.join(tree, CATALOG)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        text = f.read()
    out = {"family_profile_dropped": False, "description_aligned": False}
    span = _json_object_span(text, "family", token)
    if span is SystemExit:
        raise SystemExit("the catalog has more than one family element for the token")
    if span:
        a, b = span
        if text[b:b + 1] == ",":
            text = text[:a] + text[b + 1:]
        else:
            comma = text.rfind(",", 0, a)
            text = text[:comma] + text[b:]
        out["family_profile_dropped"] = True
    span = _json_object_span(text, "name", token)
    if span is SystemExit:
        raise SystemExit("the catalog has more than one application element for the token")
    if span:
        a, b = span
        seg = re.sub(r'"description": "(?:\\.|[^"\\])*"', '"description": "%s"' % PACK_PLACEHOLDER, text[a:b], count=1)
        out["description_aligned"] = seg != text[a:b]
        text = text[:a] + seg + text[b:]
    json.loads(text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return out


TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,62}$")


def label_token(spec, token=None):
    """The opaque token that replaces the family's label in the learner tree. A supplied token wins (counted use: the KH's
    salt-derived label, passed with --token or the spec's "token"); the default, for DEV ONLY, comes from the opaque set id
    (never from the family name, which could be matched against a list of candidate names). A token that names the family
    or one of its stems, or is not a plain lower-case label, is refused."""
    tok = token or spec.get("token") or "fam-" + sha256_bytes(spec["set"].encode("ascii"))[:10]
    if not TOKEN_RE.match(tok) or any(t.lower() in tok for t in [spec["family"]] + spec.get("identifiers", [])):
        raise SystemExit("token %r is not an opaque lower-case label" % tok)
    return tok


def tokenize_label(spec, tree, token):
    """Replace every quoted occurrence of the family's label ("label") by "token" in the text files under go/ (vendor
    excluded), except the content pack and its copy: repin_pack renames that entry after it has checked the stored digests.
    Returns {relative path: count}."""
    old, new = ('"%s"' % spec["family"]).encode("utf-8"), ('"%s"' % token).encode("utf-8")
    files = []
    for root, dirs, fns in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        files += [os.path.join(root, f) for f in fns if f.endswith((".go", ".json", ".txt", ".md"))]
    files = [f for f in files if os.path.relpath(f, tree) not in (PACK, PACK_COPY)]
    out = {}
    for p in sorted(files):
        with open(p, "rb") as f:
            data = f.read()
        n = data.count(old)
        if n:
            with open(p, "wb") as f:
                f.write(data.replace(old, new))
            out[os.path.relpath(p, tree)] = n
    return out


def relock(tree, cp, before, after):
    """Make the learner tree's content ledger agree with the re-pinned pack: the lock's last entry takes the new release
    block and pack digest, and every literal of the old release digest, application component or pack digest in a Go file
    under go/ (a test that pins them) takes the new value. Then the tree's own content_pack.py check must pass."""
    path = os.path.join(tree, LEDGER)
    with open(path, encoding="utf-8") as f:
        lock = json.load(f)
    with open(os.path.join(tree, PACK), encoding="utf-8") as f:
        pack = json.load(f)
    last = lock["releases"][-1]
    if last["version"] != pack["release"]["version"] or last["digest"] != before["digest"]:
        raise SystemExit("the lock's last entry is not the pack's release before the re-pin; refusing to relock")
    old_pack_digest = last["pack_digest"]
    for k in ("components", "digest"):
        last[k] = pack["release"][k]
    last["pack_digest"] = cp.pack_digest(pack)
    with open(path, "w", encoding="utf-8") as f:
        f.write(cp.dumps(lock))
    pairs = [(before["digest"], after["digest"]), (before["components"]["application_catalog"], after["components"]["application_catalog"]),
             (old_pack_digest, last["pack_digest"])]
    literals = {}
    for root, dirs, fns in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        for fn in fns:
            if not fn.endswith(".go"):
                continue
            fp = os.path.join(root, fn)
            with open(fp, encoding="utf-8") as f:
                text = f.read()
            new = text
            for a, b in pairs:
                new = new.replace(a, b)
            if new != text:
                with open(fp, "w", encoding="utf-8") as f:
                    f.write(new)
                literals[os.path.relpath(fp, tree)] = sum(text.count(a) for a, _ in pairs)
    problems, _ = cp.check(tree)
    if problems:
        raise SystemExit("content_pack.py check fails after the relock: %s" % "; ".join(problems[:5]))
    return {"lock_rewritten": True, "old_pack_digest": old_pack_digest, "new_pack_digest": last["pack_digest"],
            "pinned_literals_rewritten": literals, "content_pack_check": "ok"}


def strip(spec, tree, go_only=False, repin=False, tool_pin=CONTENT_PACK_TOOL_SHA256, tokenize=False, token=None, counted=False):
    """Learner-side strip of the family's expected outputs and descriptions:
      --go-only  delete everything outside go/ (docs, migration/ fixtures and generators): the adapter's go_only mode reads
                 nothing else and the full Go suite runs on the evaluator side (the E2E-1 setting);
      else       drop the family's elements from every JSON / JSON.gz case or entry list under migration/ and stub every
                 top-level Python function under migration/ that names it (documentation files stay; see residue);
      always     drop string literals naming the family from string lists in go/**/_test.go (test selections);
      --repin-pack  blank the family's content-pack entry and re-pin the pack's own release digest (repin_pack());
      --tokenize-label  (with --repin-pack) replace the quoted label everywhere in go/ and the pack copy by an opaque token
                 (label_token()), then relock the learner's content ledger (lock entry, pinned digest literals) so the tree's
                 content_pack.py check passes, and align the serve catalog (align_catalog()); the traffic's labels must
                 be mapped to the same token by the harness.
      --counted  (CF on #515, F3) refuse unless go_only + repin + tokenize with a SUPPLIED token (the KH's salted label; the
                 set-id default is dev only), and unless the serve catalog's family profile was dropped and its description
                 aligned. The report then says counted: true; the freeze record carries label_token_source and the two booleans.
    Returns counts and the residue (family label and stems, per file) left anywhere in the tree."""
    pat = _term_re(spec)
    rep = {"set": spec["set"], "go_only": go_only, "json": {}, "python": {}, "go_test": {}, "removed_top_level": []}
    if tokenize and not repin:
        raise SystemExit("--tokenize-label renames a pack entry, so it needs --repin-pack")
    if counted:   # checked before the tree is touched
        if not (go_only and repin and tokenize):
            raise SystemExit("--counted needs --go-only --repin-pack --tokenize-label")
        if not (token or spec.get("token")):
            raise SystemExit("--counted needs a supplied token (--token or the spec's token); the set-id default is dev only")
    name = None
    if tokenize:   # the label becomes an opaque token everywhere in the learner tree; the pack is then re-pinned and relocked
        name = label_token(spec, token)
        rep["label_token"] = name
        rep["label_token_source"] = "supplied" if (token or spec.get("token")) else "set-id (dev only)"
        rep["tokenized"] = tokenize_label(spec, tree, name)
    if repin:   # before --go-only removes tools/ (the digest code) and migration/ (the pack copy)
        rep["repin_pack"] = repin_pack(spec, tree, tool_pin, rename_to=name, relock_ledger=tokenize)
    if tokenize:
        rep["catalog"] = align_catalog(tree, name)
    if counted:
        c = rep["catalog"] or {}
        if not (c.get("family_profile_dropped") and c.get("description_aligned")):
            raise SystemExit("--counted: the serve catalog was not aligned (%r); the freeze record needs both booleans true" % (c,))
        rep["counted"] = True
    if go_only:
        for name in sorted(os.listdir(tree)):
            if name != "go" and not name.startswith(".evo_"):
                p = os.path.join(tree, name)
                shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
                rep["removed_top_level"].append(name)
    else:
        for root, dirs, files in os.walk(os.path.join(tree, "migration")):
            for fn in sorted(files):
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, tree)
                if fn.endswith((".json", ".json.gz")):
                    r = strip_json(p, pat)
                    if r and r[0]:
                        rep["json"][rel] = {"dropped": r[0], "kept": r[1]}
                elif fn.endswith(".py"):
                    n = strip_python(p, pat)
                    if n:
                        rep["python"][rel] = n
    for root, dirs, files in os.walk(os.path.join(tree, "go")):
        dirs[:] = [d for d in dirs if d != "vendor"]
        for fn in files:
            if fn.endswith("_test.go"):
                n = strip_go_test(os.path.join(root, fn), pat)
                if n:
                    rep["go_test"][os.path.relpath(os.path.join(root, fn), tree)] = n
    res = {}
    for root, dirs, files in os.walk(tree):
        dirs[:] = [d for d in dirs if d not in ("vendor", ".git")]
        for fn in files:
            p = os.path.join(root, fn)
            try:
                if fn.endswith(".gz"):
                    import gzip
                    with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                        text = f.read()
                else:
                    with open(p, encoding="utf-8", errors="replace") as f:
                        text = f.read()
            except (OSError, EOFError):
                continue
            n = len(pat.findall(text))
            if n:
                res[os.path.relpath(p, tree)] = n
    rep["residue_after_strip"] = dict(sorted(res.items()))
    return rep


def self_test():
    with tempfile.TemporaryDirectory(prefix="wf_selftest_") as tmp:
        base = os.path.join(tmp, "base")
        os.makedirs(os.path.join(base, "go", "x"))
        os.makedirs(os.path.join(base, "go", "vendor", "v"))
        with open(os.path.join(base, "go", "x", "reg.go"), "w") as f:
            f.write('package x\n\nvar reg = map[string]int{"keep": 1, "zork-proto": 2}\n\nfunc init() { reg["zork-proto"] = zorkCheck() }\n')
        with open(os.path.join(base, "go", "x", "zork.go"), "w") as f:
            f.write("package x\n\n// zork parser\nfunc zorkCheck() int { return 2 }\n")
        with open(os.path.join(base, "go", "vendor", "v", "zork.go"), "w") as f:
            f.write("package v\n\nfunc Zork() {}\n")
        os.makedirs(os.path.join(base, "go", "cat"))
        with open(os.path.join(base, "go", "cat", "catalog.json"), "w") as f:
            f.write('[{"name": "zork-proto", "description": "Zork wire, port 4242"}]\n')
        with open(os.path.join(base, "go", "x", "reg_test.go"), "w") as f:
            f.write('package x\n\nvar names = []string{"test_zork_rules"}\n')
        spec = {"set": "wf-t", "family": "zork-proto", "base": "t", "identifiers": ["zork"],
                "residue_terms": ["Zork wire, port 4242", "zork"], "ops": [
            {"op": "replace", "file": "go/cat/catalog.json", "old": '"description": "Zork wire, port 4242"', "new": '"description": ""'},
            {"op": "delete", "file": "go/x/zork.go"},
            {"op": "replace", "file": "go/x/reg.go", "old": '\n\nfunc init() { reg["zork-proto"] = zorkCheck() }\n', "new": "\n"}]}
        sp = os.path.join(tmp, "spec.json")
        with open(sp, "w") as f:
            json.dump(spec, f)
        patch = make_patch(load_spec(sp), base)
        assert "+++ /dev/null" in patch and "-func init()" in patch, patch
        pp = os.path.join(tmp, "p.patch")
        with open(pp, "w") as f:
            f.write(patch)
        rep = check(sp, pp, base, [], os.path.join(tmp, "work"), run_go=False)
        assert rep["checks"] == {"C1_reproduces": True, "C1_applies": True, "C3_no_residual_identifiers": True,
                                 "C6_no_residue_terms": True}, rep
        assert rep["residue_terms_left_in_tests_or_exempt_R"] == {"go/x/reg_test.go": 1}, rep
        assert residue_terms_left(base, "zork-proto", ["zork"], ["go/x/zork.go"])[1] == {"go/x/reg_test.go": 1, "go/x/zork.go": 2}
        # the bare label is masked; a residue term left in a data file is caught
        assert residue_terms_left(base, "zork-proto", ["Zork wire, port 4242", "zork"])[0] == {
            "go/cat/catalog.json": 1, "go/x/reg.go": 1, "go/x/zork.go": 2}
        # the label string "zork-proto" stays (vocabulary); vendor is ignored; a remaining identifier is caught
        assert residual_identifiers(base, ["zork"]) == {"go/x/reg.go": 1, "go/x/zork.go": 1}
        # an ambiguous or missing replace is refused
        bad = dict(spec, ops=[{"op": "replace", "file": "go/x/reg.go", "old": "zork-proto", "new": ""}])
        try:
            make_patch(bad, base)
            raise AssertionError("ambiguous replace accepted")
        except SystemExit as e:
            assert "occurs 2 times" in str(e)
        try:
            load_spec_obj = dict(spec, set="zork-proto")
            with open(sp, "w") as f:
                json.dump(load_spec_obj, f)
            load_spec(sp)
            raise AssertionError("non-opaque set id accepted")
        except SystemExit as e:
            assert "opaque" in str(e)
        # compare: family gone, others unchanged; a collateral change and a surviving answer are counted
        rows = [{"input_id": "a", "label": "zork-proto", "split": "dev"}, {"input_id": "b", "label": "keep", "split": "holdout"},
                {"input_id": "c", "label": "!unknown", "family_case": True, "split": "dev"}]
        c = compare(rows, {"a": "identified zork-proto", "b": "identified keep", "c": "unknown"},
                    {"a": "unknown", "b": "identified keep", "c": "unknown"}, "zork-proto")
        assert c["family_still_answered"] == 0 and c["other_changed"] == 0 and c["family_rows"]["dev"]["rows"] == 2, c
        c = compare(rows, {"a": "identified zork-proto", "b": "identified keep", "c": "unknown"},
                    {"a": "identified zork-proto/2", "b": "unknown", "c": "unknown"}, "zork-proto")
        assert c["family_still_answered"] == 1 and c["other_changed"] == 1, c
        # spelling variants (KH, 15 Dec): hyphen, space, underscore, camel and joined forms of a term are all found
        vr = terms_re(["zorkwire", "zork-proto"])
        for planted in ("Zork-Wire", "ZORK WIRE", "zork_wire", "ZorkWire", "zorkwire", "Zork Proto", "ZorkProto", "zork.proto"):
            assert vr.search("see %s here" % planted), planted
        assert not vr.search("zor kk wire") and not terms_re(["tcp/4242"]).search("tcp 4242")
        assert terms_re(["zorkwire"]).search("var zorkwireDecoder") and not terms_re(["lifk"]).search("elif k[") \
            and not terms_re(["kasa"]).search("ok as a string")
        doc = os.path.join(tmp, "docvar")
        os.makedirs(os.path.join(doc, "go"))
        with open(os.path.join(doc, "README.md"), "w") as f:
            f.write("The Zork-Proto vendor.\n")
        assert strip(dict(spec, set="wf-t"), doc)["residue_after_strip"] == {"README.md": 1}
        # strip: JSON case lists, Python generators and Go test selections lose the family; other entries stay
        lt = os.path.join(tmp, "learner")
        copy_tree(base, lt)
        os.makedirs(os.path.join(lt, "migration", "fixtures"))
        os.makedirs(os.path.join(lt, "migration", "parity"))
        _dump_json(os.path.join(lt, "migration", "fixtures", "cases.json"),
                   {"cases": [{"id": "d/zork-proto-1", "label": "zork-proto"}, {"id": "d/keep-1", "label": "keep"}]})
        _dump_json(os.path.join(lt, "migration", "fixtures", "g.json.gz"), {"count": 2, "entries": [{"out": "keep"}, {"out": "ZORK"}]})
        with open(os.path.join(lt, "migration", "parity", "cases.py"), "w") as f:
            f.write('def a():\n    return [1]\n\n\ndef zork_cases(seed=1,\n               n=2):\n    """zork vectors"""\n    return ["zork"]\n')
        with open(os.path.join(lt, "go", "x", "sel_test.go"), "w") as f:
            f.write('package x\n\nvar fam = []string{"keep", "zork-proto", "other"}\nvar t = []string{"test_zork_rules"}\n')
        r = strip(dict(spec, set="wf-t"), lt)
        assert r["json"] == {"migration/fixtures/cases.json": {"dropped": 1, "kept": 1}, "migration/fixtures/g.json.gz": {"dropped": 1, "kept": 1}}, r
        assert r["python"] == {"migration/parity/cases.py": 1} and r["go_test"] == {"go/x/reg_test.go": 1, "go/x/sel_test.go": 2}, r
        with open(os.path.join(lt, "go", "x", "sel_test.go")) as f:
            assert '[]string{"keep", "other"}' in f.read() and True
        with open(os.path.join(lt, "migration", "parity", "cases.py")) as f:
            py = f.read()
        compile(py, "cases.py", "exec")
        assert "zork" not in py.split("def zork_cases")[1].split(":", 1)[1] and "return [1]" in py, py
        assert _load_json(os.path.join(lt, "migration", "fixtures", "g.json.gz"))["count"] == 1
        assert "migration/fixtures/cases.json" not in r["residue_after_strip"], r
        r = strip(dict(spec, set="wf-t"), lt, go_only=True)
        assert r["removed_top_level"] == ["migration"] and not os.path.exists(os.path.join(lt, "migration")), r
    print("whole_family self-test ok")


def main(argv):
    if argv == ["--self-test"]:
        self_test()
    elif len(argv) == 4 and argv[0] == "make":
        patch = make_patch(load_spec(argv[1]), argv[2])
        with open(argv[3], "w") as f:
            f.write(patch)
        print(json.dumps({"patch": argv[3], "sha256": sha_file(argv[3]), "lines": patch.count("\n")}))
    elif len(argv) >= 4 and argv[0] == "traffic" and (len(argv) == 4 or argv[4] == "--extra"):
        print(json.dumps(write_traffic(load_spec(argv[1]), argv[2], argv[3], argv[5:]), indent=1, sort_keys=True))
    elif len(argv) >= 3 and argv[0] == "strip":
        rest = argv[3:]
        out = rest[rest.index("--out") + 1] if "--out" in rest else None
        token = rest[rest.index("--token") + 1] if "--token" in rest else None
        if token and "--tokenize-label" not in rest:
            sys.exit("--token goes with --tokenize-label")
        rep = strip(load_spec(argv[1]), argv[2], go_only="--go-only" in rest, repin="--repin-pack" in rest,
                    tokenize="--tokenize-label" in rest, token=token, counted="--counted" in rest)
        s = json.dumps(rep, indent=1, sort_keys=True)
        if out:
            with open(out, "w") as f:
                f.write(s + "\n")
        print(s)
    elif len(argv) >= 5 and argv[0] == "check":
        args, work, out, run_go, go_test = [], None, None, True, False
        it = iter(argv[1:])
        for a in it:
            if a == "--work":
                work = next(it)
            elif a == "--out":
                out = next(it)
            elif a == "--no-go":
                run_go = False
            elif a == "--go-test":
                go_test = True
            else:
                args.append(a)
        spec, patch, base, traffic = args[0], args[1], args[2], args[3:]
        rep = check(spec, patch, base, traffic, work or tempfile.mkdtemp(prefix="wf_check_"), run_go, go_test)
        s = json.dumps(rep, indent=1, sort_keys=True)
        if out:
            with open(out, "w") as f:
                f.write(s + "\n")
        print(s)
        sys.exit(0 if rep.get("ok") or (not run_go and all(rep["checks"].values())) else 1)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
