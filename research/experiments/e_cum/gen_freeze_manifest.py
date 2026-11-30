#!/usr/bin/env python3
"""Writes PILOT_FREEZE_MANIFEST.md: every artifact PREREG_E_CUM section 10 says is hash-frozen before the pilot, with its sha256
computed from `git show origin/main:PATH` (never typed in), its owner and its status. Standard library only.
  python3 -I gen_freeze_manifest.py [--ref origin/main] [--out FILE] | --self-test
Statuses: frozen (on the ref and, where the registration states a hash, equal to it), mismatch (on the ref, different from the stated hash),
pending (exists but not final: unmerged, not registered, or awaiting a decision), missing (not on the ref)."""
import hashlib, subprocess, sys

def git(*a):
    return subprocess.run(["git"] + list(a), capture_output=True)

PR_REFS = {274: "pr/274"}     # git fetch origin pull/274/head:refs/remotes/pr/274  (rev 5 of PREREG_E_CUM, not yet merged)

def sha_at(ref, path):
    r = git("show", "%s:%s" % (ref, path))
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None

def run_at(ref, path, *args):
    """The last stdout line of `python3 -B path args` on a clean export of the file (for --schema / --claims hashes)."""
    import tempfile, os
    r = git("show", "%s:%s" % (ref, path))
    if r.returncode != 0:
        return None
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, os.path.basename(path))
        open(p, "wb").write(r.stdout)
        o = subprocess.run([sys.executable, "-I", "-B", p] + list(args), capture_output=True, text=True, cwd=d)
        lines = o.stdout.strip().splitlines()
        return lines[-1].strip() if o.returncode == 0 and lines else None

E1 = "research/experiments/e_cum/"; EC = "research/rnd/ecum/"; TS = "research/rnd/t_space/"; FA = "research/falsification/"
M11 = "research/theory/math/scripts/m11/"
# (artifact, path, owner, stated sha256 or None, status override or None, note)
def lib_stated(ref):
    """File -> sha256 stated in section 1 of PREREG_LIBRARY_SEALED at the ref (lines like - `two_edit.py` `HASH`)."""
    import re
    t = git("show", "%s:research/rnd/two_edit/PREREG_LIBRARY_SEALED.md" % ref).stdout.decode()
    return dict(re.findall(r"`([A-Za-z_./]+\.py)` `([0-9a-f]{64})`", t))

ROWS = [
 ("PREREG_E_CUM (this registration)", E1 + "PREREG_E_CUM.md", "PI / theorist", None, "pending", "pending Lee (rev 5, #274); the sha on main is the merged revision, not rev 5"),
 ("Interleave (guard)", EC + "interleave.py", "Integration engineer", "6a0f711cd97516b6edfa32e59816c5f30cf86af1859dd1903f9c6bc77bf381df", None, "stated in MF3_STATEMENT.md"),
 ("Harness", EC + "harness.py", "Integration engineer", None, None, "no stated hash"),
 ("Solver (A0 pipeline on T)", EC + "solver.py", "Integration engineer", None, None, "no stated hash"),
 ("Harm stop (E2)", EC + "harm_stop.py", "Integration engineer / key holder runs it", None, None, "no stated hash"),
 ("Audit input writer", EC + "audit_input.py", "Integration engineer", None, None, "no stated hash"),
 ("Accept log", EC + "accept_log.py", "Integration engineer", None, None, "no stated hash"),
 ("Null-store test", EC + "null_store.py", "Integration engineer", None, None, "no stated hash"),
 ("Representation interface", EC + "representations.py", "Integration engineer", None, None, "registers kentries/1, kjoint/1 and plib/1 (#286)"),
 ("Shared base", EC + "SHARED_BASE.json", "Integration engineer", None, None, "no stated hash"),
 ("MF3 statement", EC + "MF3_STATEMENT.md", "Integration engineer", None, None, "checked against MF3_STATEMENT.sha256 below"),
 ("K-builder schema hash file", EC + "K_SCHEMA.txt", "Integration engineer", None, None, "compared with `k_builder.py --schema` below"),
 ("Representation 1 kentries/1: builder", EC + "k_builder.py", "Integration engineer", None, None, ""),
 ("Representation 2 kjoint/1: builder", EC + "kjoint_builder.py", "Integration engineer", None, None, ""),
 ("Representation 3 plib/1: builder", EC + "plib.py", "Integration engineer", None, None, "registered in representations.py by #286"),
 ("Representation 3 plib/1: schema hash file", EC + "PLIB_SCHEMA.txt", "Integration engineer", None, None, "compared with `plib.py --schema` below"),
 ("CF audit tool `ecum_audit_cf.py`", EC + "ecum_audit_cf.py", "Contract falsifier", None, None, "CF audit tool v6 (#288); compared with ecum_audit_cf.sha256 below"),
 ("CF audit tool hash file", EC + "ecum_audit_cf.sha256", "Contract falsifier", None, None, "#288"),
 ("Guard audit: production script", "research/baselines/agent_authored/ecum_guard_audit/audit.py", "Baselines author", None, None, "re-pinned to interleave 6a0f711c in #273"),
 ("Guard audit: production results", "research/baselines/agent_authored/ecum_guard_audit/results/audit_prod_seed5.json", "Baselines author", None, None, ""),
 ("Guard audit: all-representations script (#283)", "research/baselines/agent_authored/ecum_guard_audit/rep_audit.py", "Baselines author", None, None, "#283, with plib/1 added in 30594a2: all three representations pass"),
 ("Guard audit: all-representations results (#283), json", "research/baselines/agent_authored/ecum_guard_audit/results/rep_audit_seed5.json", "Baselines author", None, None, "one pair with the script and the summary"),
 ("Guard audit: all-representations results (#283), summary", "research/baselines/agent_authored/ecum_guard_audit/results/rep_audit_seed5.summary.txt", "Baselines author", None, None, "one pair with the script and the json"),
 ("Power script", E1 + "e_cum_power.py", "Theorist", None, None, "no stated hash"),
 ("Oracle-ceiling script", M11 + "oracle.py", "Math lane", "8d1d4fdd3b4b5f0a171359003ddb3c4a561399e87b3a1f5a569f766b4a6fc8ee", None, "stated in section 10 (PR #243)"),
 ("Oracle-ceiling: abl.py", M11 + "abl.py", "Math lane", None, None, "named in section 10, no stated hash"),
 ("Oracle-ceiling: inf.py", M11 + "inf.py", "Math lane", None, None, "named in section 10, no stated hash"),
 ("T-space grammar t_space.py", TS + "t_space.py", "R&D (T-space)", "a905a773b364e9980d4131e5ff15a9c91268f1b92855e7c9441dcb56e72f9d0e", None, "stated in section 10"),
 ("T-space adapter t_adapter.py", TS + "t_adapter.py", "R&D (T-space)", "6b0dc4b2dbb369d771cc02c9a17810a26ddb7891f9243ede3ab98f0997ebe342", None, "stated in section 10"),
 ("T-space coverage.py", TS + "coverage.py", "R&D (T-space)", "889ca3aa04c37532b08df955c1e121fba4145b820132e52f05e696a15a8bec4a", None, "stated in section 10"),
 ("T-space grammar hash file", TS + "GRAMMAR.sha256", "R&D (T-space)", None, None, ""),
 ("T-space demo coverage file", TS + "coverage_demo_rev1.json", "R&D (T-space)", None, None, ""),
 ("MF9 level-labelling rule `mf9_label.py`", "research/falsification/mf9_label.py", "Key holder", "d37294a9c9fd882d408fc8e12adf1d61ba0401b00fa71aed2fa194ff9c1f4822", None, "stated in section 10; added by this PR, so its sha is computed from this PR's head and is on main when #287 merges"),
 ("T label commitments", FA + "T_LABELS_COMMITMENTS.md", "Key holder", "907d2fcb68829f7412d4f4fb2caa2ad6edf800ae5364b960a50c21eb3ac17c84", None, "stated in section 10"),
 ("T out-of-space coverage commitments", FA + "T_OOS_COMMITMENTS.md", "Key holder", "bcb5c8da31224331992e252682d01dc29e915d20753e5ecc9d2f684084e9912d", None, "stated in section 10"),
 ("T pools 3 and 4 commitments", FA + "T_SUPPLY_2_COMMITMENTS.md", "Key holder", "a9d6d9c875f496f871154a20a9397dacf69c52db9492324c207d8e4e60578f3a", None, "stated in section 10"),
 ("PREREG_LIBRARY_SEALED (rev 2.1, #285)", "research/rnd/two_edit/PREREG_LIBRARY_SEALED.md", "Math lane", None, None, "T supply section (#285)"),
 ("Library code `two_edit.py` (sealed prereg section 1)", "research/rnd/two_edit/two_edit.py", "Math lane", "LIB:two_edit.py", None, "T supply section"),
 ("Library code `cross_donor.py` (sealed prereg section 1)", "research/rnd/two_edit/cross_donor.py", "Math lane", "LIB:cross_donor.py", None, "T supply section"),
 ("Library code `library.py` (sealed prereg section 1)", "research/rnd/two_edit/library.py", "Math lane", "LIB:library.py", None, "T supply section"),
 ("Library code `lib_compose.py` (sealed prereg section 1)", "research/rnd/two_edit/lib_compose.py", "Math lane", "LIB:lib_compose.py", None, "T supply section"),
 ("Library script `lib_lib.py` (#285)", "research/rnd/two_edit/lib_lib.py", "Math lane", "LIB:lib_lib.py", None, "T supply section"),
 ("T pool commitments (pools 1 and 2)", FA + "T_COMMITMENTS.md", "Key holder", None, None, "named for completeness; section 10 does not state a hash"),
]
# artifacts section 10 lists that do not exist as files yet (produced at or after the pilot, never before)
FUTURE = [
 ("K-builder schema hash (before T's tasks exist)", "see the representation rows"), ("The store representation chosen by the pilot", "pilot output"),
 ("The gate", "key holder"), ("The six arms' code and tree hashes", "key holder, after the pilot"), ("tau and S_max", "frozen with the K-builder; S_max is 262144 in kentries/1"),
 ("The scoring script with its bootstrap seed", "key holder"), ("The chain assembly and disjointness report", "key holder"),
 ("The shuffled and irrelevant seeds", "key holder"), ("The arm-to-companion-set assignment", "key holder"), ("The exclusion list", "key holder"), ("The pilot report", "pilot"),
]

def build(ref):
    pr274 = sha_at(PR_REFS[274], E1 + "PREREG_E_CUM.md")
    out = ["# E-CUM pilot freeze manifest", "",
           "Generated by `gen_freeze_manifest.py` from `%s` (commit %s). Every sha256 below is computed from the file at that ref; none is copied from a message." % (ref, git("rev-parse", ref).stdout.decode().strip()),
           "Statuses: **frozen** = on the ref and equal to a hash the registration states; **recorded** = on the ref with no stated hash (this table is its first record, and freezing it means freezing this value); **mismatch** = on the ref but not equal to the stated hash; **pending** = exists but not final; **missing** = not on the ref.", "",
           "| Artifact | Path | sha256 on the ref | Owner | Status | Note |", "|---|---|---|---|---|---|"]
    counts = {}
    ROWS2 = [r for r in ROWS]
    ROWS2.insert(1, ("PREREG_E_CUM rev 5 (the file the pilot freezes), from PR #274 head", E1 + "PREREG_E_CUM.md", "PI / theorist", None, "pending", "pending Lee; sha computed at `%s`; replaces the row above once #274 merges" % PR_REFS[274]))
    LS = lib_stated(ref)
    for name, path, owner, stated, override, note in ROWS2:
        if stated and stated.startswith("LIB:"): stated = LS.get(stated[4:])
        h = sha_at(PR_REFS[274], path) if "rev 5" in name else (sha_at("HEAD", path) if "mf9_label" in name else sha_at(ref, path))
        if h is None: st = "missing"
        elif stated and h != stated: st = "mismatch"
        elif override: st = override
        elif stated: st = "frozen"
        else: st = "recorded"
        if stated and h and h == stated: note = (note + "; " if note else "") + "equals the stated hash"
        if stated and h and h != stated: note = (note + "; " if note else "") + "stated " + stated
        counts[st] = counts.get(st, 0) + 1
        out.append("| %s | `%s` | %s | %s | **%s** | %s |" % (name, path, "`%s`" % h if h else "-", owner, st, note))
    out.append("| T pools 5 and 6 commitments | (not yet committed) | - | Key holder | **not yet to be frozen** | the key holder has not committed pools 5 and 6; add the row's path and hash when it does |")
    counts["not yet to be frozen"] = counts.get("not yet to be frozen", 0) + 1
    out += ["", "## Derived hashes (computed by running the file at the ref under `python3 -I -B`)", "", "| Quantity | Value | Compared with |", "|---|---|---|"]
    for name, path in (("kentries/1", EC + "k_builder.py"), ("kjoint/1", EC + "kjoint_builder.py"), ("plib/1", EC + "plib.py")):
        for flag in ("--schema", "--claims"):
            v = run_at(ref, path, flag)
            out.append("| %s `%s` | %s | %s |" % (name, flag, "`%s`" % v if v else "-", ""))
    import re
    au = git("show", "%s:research/baselines/agent_authored/ecum_guard_audit/audit.py" % ref).stdout.decode()
    m_pin = re.search(r'PROD_SHA = os.environ.get\("ECUM_PROD_SHA", "([0-9a-f]{64})"\)', au)
    il = sha_at(ref, EC + "interleave.py")
    out.append("| interleave.py sha256 pinned by `ecum_guard_audit/audit.py` | %s | `%s` |" % ("equal to the interleave on the ref" if m_pin and m_pin.group(1) == il else "DIFFERENT or not found", m_pin.group(1) if m_pin else "-"))
    sch = run_at(ref, EC + "k_builder.py", "--schema")
    ks = (git("show", "%s:%sK_SCHEMA.txt" % (ref, EC)).stdout.decode().split() or [""])[0]
    out.append("| kentries/1 `--schema` against `K_SCHEMA.txt` | %s | %s |" % ("equal" if sch == ks else "DIFFERENT", "`%s`" % ks))
    pl = run_at(ref, EC + "plib.py", "--schema"); pls = (git("show", "%s:%sPLIB_SCHEMA.txt" % (ref, EC)).stdout.decode().split() or [""])[0]
    out.append("| plib/1 `--schema` against `PLIB_SCHEMA.txt` | %s | %s |" % ("equal" if pl == pls else "DIFFERENT", "`%s`" % pls))
    cf = (git("show", "%s:%secum_audit_cf.sha256" % (ref, EC)).stdout.decode().split() or [""])[0]
    out.append("| ecum_audit_cf.py against ecum_audit_cf.sha256 | %s | `%s` |" % ("equal" if cf and cf == sha_at(ref, EC + "ecum_audit_cf.py") else "DIFFERENT", cf or "-"))
    m = git("show", "%s:%sMF3_STATEMENT.sha256" % (ref, EC)).stdout.decode().strip().split()
    mh = sha_at(ref, EC + "MF3_STATEMENT.md")
    out.append("| MF3_STATEMENT.md against MF3_STATEMENT.sha256 | %s | `%s` |" % ("equal" if m and m[0] == mh else "DIFFERENT", m[0] if m else "-"))
    out += ["", "`--marginals` is a per-store reading (`--marginals --in STORE --out JSON`), not a fixed artifact: it has no hash here; the audit's point 8 reads it on each store.", "",
            "## Artifacts section 10 lists that do not exist as files yet", "", "| Artifact | Producer |", "|---|---|"]
    out += ["| %s | %s |" % x for x in FUTURE]
    out += ["", "## Counts", "", ", ".join("%s: %d" % (k, v) for k, v in sorted(counts.items())) + ".", "",
            "Regenerate with `python3 -I research/experiments/e_cum/gen_freeze_manifest.py --out research/experiments/e_cum/PILOT_FREEZE_MANIFEST.md` after fetching the ref; the contract falsifier's freeze checklist is this table at the commit that is frozen."]
    return "\n".join(out) + "\n"

def selftest():
    h = sha_at("HEAD", "research/experiments/e_cum/gen_freeze_manifest.py")
    assert h is None or len(h) == 64
    assert sha_at("HEAD", "no/such/file") is None
    print("gen_freeze_manifest self-test ok")

if __name__ == "__main__":
    if "--self-test" in sys.argv: selftest(); sys.exit()
    ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "origin/main"
    txt = build(ref)
    if "--out" in sys.argv: open(sys.argv[sys.argv.index("--out") + 1], "w").write(txt)
    else: print(txt)
