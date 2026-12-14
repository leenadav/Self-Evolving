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


STRING_OR_COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|`[^`]*`|\'(?:\\.|[^\'\\\n])+\'', re.S)


def residual_identifiers(tree, stems):
    """Go files (under go/, vendor excluded) whose code, with strings and comments stripped, still contains a stem."""
    hits = {}
    pat = re.compile("|".join(re.escape(s) for s in stems), re.I)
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
    pat = re.compile("|".join(re.escape(t) for t in terms), re.I)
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
    pat = re.compile("|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)), re.I)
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
