#!/usr/bin/env python3
"""Assert that several runs (dev_run.py outputs of different arms, and SYSTEM's run_meta if given as JSON) used the
SAME adapter setting (CF freeze condition 2): adapter_kwargs equal, and adapter_meta equal on every key except the
per-run ones listed in RUN_KEYS; knowledge_sha256_by_gap must agree on every gap that both runs acquired.

    python3 -B check_setup.py RUN1.json RUN2.json [...]      exit 0 and "setup equal" or exit 1 with the differences
    python3 -B check_setup.py --plan-compare PC.json [...]   assert a WITH-localize plan_compare output shows the arms' move space
        equals SYSTEM's (CF ruling, PI 05:28Z): on every gap only_system = 0, only_arm = 0, the arm's pre-truncation list
        (order included) equals SYSTEM's, knowledge sha equal, triage and plan equal
    python3 -B check_setup.py --system-order PC.json SYSTEM_RUN.jsonl   STATIC-SYSTEM-ORDER (history []) reproduces SYSTEM's
        logged order of its first gap, id for id (repeats reduced to the first copy)
    python3 -B check_setup.py --counted RUN.json [...] [--state DEV_LOGS WITNESSES LEDGER...] [--system-run-start RS.json]
        replay-timeout budget (SYSTEM's --replay-timeout-budget): absent in every run = off; a run that has it needs the
        same N in every run and in SYSTEM's run_start record (RS.json, the first record of run.jsonl); --counted always needs
        --system-run-start, compared even when SYSTEM's budget is off
        RS.json also checks every run's --loc-widen rule and --replay-call-cap (replay_call_cap_s) and --parent-relative-cap against SYSTEM's, and with --counted that every run was started
        with --expect-d0-tree and ran on SYSTEM's run_start tree
        the --state files are found by the shas the runs name; every item in them must be a dev gap of the run (fail closed)
    python3 -B check_setup.py --counted RUN.json [...]       also assert each run is on the counted E2E-1 setting (CF 01:58Z):
        adapter_kwargs go_only True, local_go_test "off", protocols_md given; run_meta go_only True, local_verify replay only,
        m1_vocabulary "exact", protocols_md_sha256 = the declared sha (below), m1_arm R-label (labels supplied) or R-none
        (withheld), check cap <= adapter_meta.m2_max_candidates (SYSTEM's list cap, 200)
    --counted also needs --protocols-sha256 SHA --protocols-record REC.json (v8 R5, CF 14 Dec 21:28Z), fail closed:
        SHA is the supplied PROTOCOLS.md of the counted run (the stripped file); REC.json is the ledgered record that pins it
        (the freeze record, key protocols_md_sha256) and must carry the same value; SHA must not be the dev pack's
        PROTOCOLS_SHA256; every run's adapter_meta and SYSTEM's run_start adapter_meta must name SHA; the file each run's
        adapter_kwargs.protocols_md points to is read and its bytes must hash to SHA (unreadable = refused)
        and SYSTEM's run_start must not carry a dev-only VS-1 option (gap_kind, candidate_hook, learner_strip; CF R1)
    --counted, SYNTH-1 (CF C2/C3/C6, 15 Dec): SYSTEM's run_start synth is absent (off) or exactly "auto", dev_projection is
        "engine" if and only if synth is "auto", and no arm run records either key (the arms run no synthesis: declared
        asymmetry). With synth "auto" also, fail closed:
        --system-ledger RUN.jsonl --system-ledger-sha256 SHA  SYSTEM's run.jsonl and the sha the counted closure record
            pins for it (they must match); its first record must equal RS.json; exactly one synth_in record per acquired gap
            (knowledge_hash records); each carries synth_flag "auto", n_targets (recomputed from the gap's knowledge_in
            structure records), n_candidates (= len(candidate_ids)), n_answered (attested by the run) and an order that
            AUTO_ORDER recomputes from those counts (independent of the run's own code)
        --auto-rule-docs DECL.md PREREG.md  the entrant declaration and the prereg text; each must contain AUTO_RULE
            and SEPARATED_RULE verbatim (runs of whitespace compared as one space)
        SYSTEM's infer_structure source must be "staged" (C4), it must not carry the dev-only js key (--structure-js; fail
        closed: refused whenever the key is present, whatever its value; KH on #510), and no arm records infer_structure;
        then also, fail closed:
        F1 (FREEZE-ALLOW-1): run_start adapter_meta.infer_structure.pinned_traffic must equal the freeze record's
        structure_traffic_pin {path, sha256}, whose sha must equal --staged-traffic and dev_split_traffic_sha256.
        F2: no trace of run/synth_select.py (a synth_select name, dev_half or dev_split_seed) in run_start or any arm run.
        FRAME-1: the freeze record's profile1_compile_sha256 equals this checkout's profile1/compile.py (the pinned compiler
        only), and SYSTEM's ledger shows no TCP payload frame (the clause field, its compile-report note or its Go names).
        --staged-traffic FILE  the pinned dev split file, read on the checker side only (never the run's stage/). The freeze
            record (--protocols-record) pins its bytes sha, the sha256 of the staging code (corpus.py, frames.py, families.py),
            the recomputed message sha, labelled sha ("transport:message-hex:label"), rows read and inputs left out, and
            traffic_checker_side_only true; check_setup re-stages FILE in a temp dir and every structure_read record of the
            ledger must equal the recompute (full set read)
"""
import hashlib
import json
import os
import re
import sys

PER_GAP_KEYS = ("pre_truncation_sha256", "knowledge_sha256", "n_vacuous_last")   # dev_run per_gap, compared where both searched
RUN_KEYS = ("knowledge_sha256_by_gap",)    # filled during a run; compared gap by gap where both have the gap


def setup_of(d):
    meta = d.get("adapter_meta") if "adapter_meta" in d else d
    return d.get("adapter_kwargs"), meta or {}


PROTOCOLS_SHA256 = "cf282324f04ebae351c6736b1afe7ac76f39b0a33c153adaeef142b0121538c6"   # dev pack PROTOCOLS_e5c0f90.md; never counted (R5)
SHA256_RE = re.compile(r"[0-9a-f]{64}")
DEV_ONLY_RUN_START_KEYS = ("gap_kind", "candidate_hook", "learner_strip")   # CF R1: VS-1 dev-only options, refused in counted runs
M1_ARM = {"supplied": "R-label", "withheld": "R-none"}
ADAPTER_SETTING_KEYS = ("go_only", "local_verify", "protocols_md_sha256", "go_test_subset_sha256")   # v8 R4, SYSTEM vs arm


def counted_errors(name, d, declared):
    """Differences of one run output from the counted E2E-1 adapter setting (empty: counted). `declared` is the ledgered
    PROTOCOLS.md sha of the counted run (protocols_errors checks it against its record and the file bytes)."""
    kw, m = setup_of(d)
    kw, errs = kw or {}, []
    for k, want in (("go_only", True), ("local_go_test", "off")):
        if kw.get(k) != want:
            errs.append("%s: adapter_kwargs.%s=%r, counted needs %r" % (name, k, kw.get(k), want))
    if not kw.get("protocols_md"):
        errs.append("%s: adapter_kwargs.protocols_md missing" % name)
    want_arm = M1_ARM.get(d.get("labels", "supplied"))
    for k, ok, want in (("go_only", m.get("go_only") is True, True),
                        ("local_verify", str(m.get("local_verify", "")).startswith("replay only"), "replay only ..."),
                        ("m1_vocabulary", m.get("m1_vocabulary") == "exact", "exact"),
                        ("protocols_md_sha256", m.get("protocols_md_sha256") == declared, declared),
                        ("m1_arm", m.get("m1_arm") == want_arm, want_arm)):
        if not ok:
            errs.append("%s: run_meta.%s=%r, counted needs %r" % (name, k, m.get(k), want))
    if not (d.get("arm_localize") or {}).get("applied"):       # CF 05:28Z: localize on for every arm, from the run record
        errs.append("%s: arm_localize.applied=%r in the run record, counted needs True" % (name, (d.get("arm_localize") or {}).get("applied")))
    m2 = m.get("m2_max_candidates")
    if not isinstance(d.get("cap"), int) or not isinstance(m2, int) or d["cap"] > m2:   # CF 08:30Z (C): orders match only
        errs.append("%s: check cap %r vs m2_max_candidates %r, counted needs cap <= m2_max_candidates" % (name, d.get("cap"), m2))
    if kw.get("infer_structure") or kw.get("structure_transforms") or "infer_structure" in m:   # KH on #493 condition 1
        errs.append("%s: STRUCT-0 infer_structure is on (adapter_kwargs or run_meta.infer_structure); it reads project-folder dev "
                    "set 1 traffic, which a counted learner must not see: counted needs it off" % name)
    for g, pg in sorted((d.get("per_gap") or {}).items()):     # CF 05:07Z: no silent skip of the supplied-knowledge compare
        if not pg.get("supplied_knowledge_sha256"):
            errs.append("%s: per_gap[%s].supplied_knowledge_sha256 missing, counted needs it on every searched gap" % (name, g))
    return errs


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def protocols_errors(runs, run_start, declared, record_path):
    """v8 R5 (CF 14 Dec 21:28Z), fail closed. The counted run's supplied PROTOCOLS.md is a ledgered input: `declared`
    (--protocols-sha256) must be a sha256, must not be the dev pack's PROTOCOLS_SHA256 (the stripped file never hashes to
    it), and must equal the value the ledgered record (--protocols-record, key protocols_md_sha256) pins; a sha typed only on
    the command line proves nothing. Every run's adapter_kwargs.protocols_md is read and its bytes must hash to it
    (unreadable = refused; the path string is never trusted), and SYSTEM's run_start adapter_meta must name it.
    Returns (errors, info lines)."""
    errs, info = [], []
    if not declared:
        errs.append("--counted needs --protocols-sha256 (the ledgered sha of the counted run's supplied PROTOCOLS.md)")
    elif not SHA256_RE.fullmatch(declared):
        errs.append("--protocols-sha256 %r is not a lower-case sha256" % declared)
    elif declared == PROTOCOLS_SHA256:
        errs.append("--protocols-sha256 is the dev pack's PROTOCOLS.md (%s); a counted run needs the stripped file's sha" % PROTOCOLS_SHA256)
    if not record_path:
        errs.append("--counted needs --protocols-record (the ledgered record that pins protocols_md_sha256)")
    else:
        try:
            rec_sha = file_sha256(record_path)
            with open(record_path) as f:
                rec = json.load(f)
        except (OSError, ValueError) as e:
            errs.append("--protocols-record %s unreadable: %s" % (record_path, e))
        else:
            info.append("protocols record %s sha256 %s" % (record_path, rec_sha))
            pinned = rec.get("protocols_md_sha256") if isinstance(rec, dict) else None
            if not pinned:
                errs.append("--protocols-record %s has no protocols_md_sha256" % record_path)
            elif pinned != declared:
                errs.append("--protocols-sha256 %r differs from the record's protocols_md_sha256 %r" % (declared, pinned))
    for n, d in runs:
        path = (setup_of(d)[0] or {}).get("protocols_md")
        if not path:
            continue                             # counted_errors reports the missing path
        try:
            got = file_sha256(path)
        except OSError as e:
            errs.append("%s: adapter_kwargs.protocols_md %s unreadable (%s); a counted run hashes the file it read" % (n, path, e.__class__.__name__))
            continue
        if got != declared:
            errs.append("%s: adapter_kwargs.protocols_md %s hashes to %s, declared %r" % (n, path, got, declared))
    sys_meta = ((run_start or {}).get("payload") or {}).get("adapter_meta")
    if isinstance(sys_meta, dict) and sys_meta.get("protocols_md_sha256") != declared:
        errs.append("SYSTEM run_start adapter_meta.protocols_md_sha256=%r, declared %r" % (sys_meta.get("protocols_md_sha256"), declared))
    return errs, info


def dev_only_errors(runs, run_start):
    """CF R1: a counted run refuses SYSTEM's dev-only VS-1 options (recorded in run_start only when on) and any arm run
    that records one."""
    errs = []
    pl = (run_start or {}).get("payload") or {}
    for k in DEV_ONLY_RUN_START_KEYS:
        if k in pl:
            errs.append("SYSTEM run_start has %s (dev-only VS-1 option): refused in a counted run" % k)
        for n, d in runs:
            if k in d or k in setup_of(d)[1]:
                errs.append("%s: records %s (dev-only VS-1 option): refused in a counted run" % (n, k))
    return errs


SYNTH_SELECT_KEYS = ("dev_half", "dev_split_seed")   # what a synth_select dev-split selection writes into a manifest


def synth_select_errors(runs, run_start):
    """F2 (FREEZE-ALLOW-1 review, KH): a counted run refuses any trace of run/synth_select.py (the dev-A selection, SELECTED-ON):
    a key or string naming synth_select, or the dev-split keys it writes (dev_half, dev_split_seed), anywhere in SYSTEM's
    run_start payload or in an arm run's record. Fail closed: the key's presence is enough, whatever its value."""
    errs = []

    def scan(x, where, out):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in SYNTH_SELECT_KEYS or "synth_select" in str(k):
                    out.append("%s.%s" % (where, k))
                scan(v, "%s.%s" % (where, k), out)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                scan(v, "%s[%d]" % (where, i), out)
        elif isinstance(x, str) and "synth_select" in x:
            out.append(where)
    for name, obj in [("SYSTEM run_start", (run_start or {}).get("payload") or {})] + list(runs):
        hits = []
        scan(obj, "", hits)
        for h in hits:
            errs.append("%s%s: shows synth_select (dev-split selection, SELECTED-ON): refused in a counted run" % (name, h))
    return errs


PIN_KEY = "structure_traffic_pin"   # freeze record: {"path", "sha256"} of the ONE traffic file STRUCT-0 may read (FREEZE-ALLOW-1)


def pin_errors(record, run_start, traffic_path):
    """F1 (FREEZE-ALLOW-1 review, KH), fail closed: SYSTEM's run_start adapter_meta.infer_structure.pinned_traffic must exist and
    equal the freeze record's structure_traffic_pin ({"path", "sha256"}, both compared), and the pinned sha must equal the
    --staged-traffic file's bytes and the record's dev_split_traffic_sha256 (one file, pinned once)."""
    meta = ((run_start or {}).get("payload") or {}).get("adapter_meta") or {}
    inf = meta.get("infer_structure") if isinstance(meta, dict) else None
    run_pin = inf.get("pinned_traffic") if isinstance(inf, dict) else None
    rec_pin = (record or {}).get(PIN_KEY)
    errs = []
    if not (isinstance(rec_pin, dict) and set(rec_pin) == {"path", "sha256"}):
        return ["freeze record lacks %s {path, sha256} (FREEZE-ALLOW-1)" % PIN_KEY]
    if not isinstance(run_pin, dict):
        return ["SYSTEM run_start adapter_meta.infer_structure.pinned_traffic missing: a counted run pins its traffic (FREEZE-ALLOW-1)"]
    if run_pin != rec_pin:
        errs.append("SYSTEM run_start pinned_traffic %r != freeze record %s %r" % (run_pin, PIN_KEY, rec_pin))
    if rec_pin["sha256"] != (record or {}).get("dev_split_traffic_sha256"):
        errs.append("freeze record %s sha256 != dev_split_traffic_sha256 (one dev split file)" % PIN_KEY)
    if not traffic_path:
        return errs + ["the traffic pin check needs --staged-traffic (the pinned file, checker side)"]
    try:
        tsha = file_sha256(traffic_path)
    except OSError as e:
        return errs + ["--staged-traffic %s unreadable (%s)" % (traffic_path, e.__class__.__name__)]
    if tsha != rec_pin["sha256"]:
        errs.append("--staged-traffic sha256 %s != pinned_traffic sha256 %s" % (tsha, rec_pin["sha256"]))
    return errs


AUTO_RULE = ("first iff one STRUCT-0 target with >=1 synthesis candidate and 0 staged dev rows answered with it by the "
             "anchor build")   # = Run.AUTO_RULE (research/evo/edv0/run/edv0.py); a test pins the two equal
SEPARATED_RULE = ("a STRUCT-0 record that reports separated false (its own conjunction leaves labelled negatives) and does "
                  "not abstain is skipped; the gap abstains when every record is skipped")   # = synth_loop.SEPARATED_RULE, pinned
SYNTH_KEYS = ("synth", "dev_projection")
FIXED_RULES = (("AUTO_RULE", AUTO_RULE), ("SEPARATED_RULE", SEPARATED_RULE))


def auto_order(n_targets, n_candidates, n_answered):
    """AUTO_RULE recomputed from the recorded counts (CF C3); n_answered None = not computed, which is 'after'."""
    return "first" if (n_targets == 1 and n_candidates >= 1 and n_answered == 0) else "after"


def synth_errors(runs, run_start):
    """CF C2: in a counted run synthesis is off or 'auto', engine projection goes with 'auto' only, and the arms record
    neither. Returns (errors, synth value of SYSTEM's run_start)."""
    errs = []
    pl = (run_start or {}).get("payload") or {}
    synth, proj = pl.get("synth"), pl.get("dev_projection")
    if synth is not None and synth != "auto":
        errs.append("SYSTEM run_start synth=%r: a counted run allows only 'auto' (or off)" % synth)
    if (synth == "auto") != (proj == "engine") or (proj is not None and proj != "engine"):
        errs.append("SYSTEM run_start synth=%r dev_projection=%r: counted needs dev_projection 'engine' if and only if synth 'auto'"
                    % (synth, proj))
    for n, d in runs:
        for k in SYNTH_KEYS:
            if k in d or k in setup_of(d)[1]:
                errs.append("%s: records %s: the arms run no synthesis in a counted run" % (n, k))
    for n, meta in [(n, setup_of(d)[1]) for n, d in runs]:
        if isinstance(meta, dict) and meta.get("infer_structure"):
            errs.append("%s: records infer_structure: the arms read no STRUCT-0 in a counted run" % n)
    src = structure_source_of(run_start)
    if synth == "auto" and src != "staged":
        errs.append("SYSTEM run_start infer_structure source %r: a counted --synth auto run reads only its staged dev rows (C4)" % src)
    if src is not None and synth != "auto":
        errs.append("SYSTEM run_start infer_structure without synth 'auto': refused in a counted run")
    inf = (pl.get("adapter_meta") or {}).get("infer_structure") if isinstance(pl.get("adapter_meta"), dict) else None
    if (isinstance(inf, dict) and "js" in inf) or "structure_js" in pl:   # KH on #510: dev-only, fail closed on the key
        errs.append("SYSTEM run_start infer_structure.js present: --structure-js is dev-only, refused in a counted run")
    return errs, synth


def structure_source_of(run_start):
    """SYSTEM's STRUCT-0 source from run_start adapter_meta: None (off), "devset1" or "staged"."""
    meta = ((run_start or {}).get("payload") or {}).get("adapter_meta") or {}
    inf = meta.get("infer_structure") if isinstance(meta, dict) else None
    return (inf.get("source") or "devset1") if isinstance(inf, dict) else None


def load_ledger(path):
    with open(path, "rb") as f:
        return [json.loads(line) for line in f.read().decode().splitlines() if line.strip()]


def system_ledger_errors(ledger_path, run_start, ledger_sha=None):
    """CF C3, fail closed: SYSTEM's ledger hashes to the sha the counted closure records (--system-ledger-sha256), starts with the
    given run_start, has exactly one synth_in record per acquired gap (the knowledge_hash records), and every synth_in order is
    AUTO_ORDER of its counts. n_targets is recomputed from the gap's knowledge_in structure records; n_candidates is checked
    against candidate_ids; n_answered is attested by the run (the anchor build's answers are not in the ledger). Returns
    (errors, info lines)."""
    errs, info = [], []
    if not ledger_path:
        return ["--counted with synth 'auto' needs --system-ledger (SYSTEM's run.jsonl)"], info
    if not ledger_sha:
        return ["--counted with synth 'auto' needs --system-ledger-sha256 (the ledger sha the counted closure records)"], info
    try:
        with open(ledger_path, "rb") as f:
            raw = f.read()
        recs = [json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    except (OSError, ValueError) as e:
        return ["--system-ledger %s unreadable (%s)" % (ledger_path, e.__class__.__name__)], info
    lsha = hashlib.sha256(raw).hexdigest()
    info.append("system ledger: %s sha256 %s, %d records" % (ledger_path, lsha, len(recs)))
    if lsha != ledger_sha:
        errs.append("--system-ledger sha256 %s != --system-ledger-sha256 %s (the closure's record)" % (lsha, ledger_sha))
    if not recs or recs[0] != run_start:
        errs.append("--system-ledger: first record differs from --system-run-start")
    acquired, synth_gaps, targets = set(), [], {}
    for r in recs:
        p = r.get("payload") or {}
        if p.get("stage") == "knowledge_hash":
            acquired.add(p.get("gap"))
        elif p.get("stage") == "knowledge_in":
            k = p.get("record") or {}
            if k.get("kind") == "structure" and isinstance(k.get("payload"), dict) and k["payload"].get("target"):
                targets.setdefault(p.get("gap"), set()).add(k["payload"]["target"])
        elif p.get("stage") == "synth_in":
            synth_gaps.append(p.get("gap"))
    if sorted(synth_gaps) != sorted(acquired):
        errs.append("synth_in coverage: %d records over %d gaps, %d acquired gaps (knowledge_hash): need exactly one per acquired gap"
                    % (len(synth_gaps), len(set(synth_gaps)), len(acquired)))
    n = n_first = 0
    for r in recs:
        p = r.get("payload") or {}
        if p.get("stage") != "synth_in":
            continue
        n += 1
        g = p.get("gap")
        if "n_targets" in p and p["n_targets"] != len(targets.get(g, ())):
            errs.append("synth_in gap %s: n_targets %r, the gap's knowledge_in structure records name %d"
                        % (g, p["n_targets"], len(targets.get(g, ()))))
        miss = [k for k in ("n_targets", "n_candidates", "n_answered", "order", "candidate_ids") if k not in p]
        if p.get("synth_flag") != "auto" or miss:
            errs.append("synth_in gap %s: synth_flag=%r, missing %s" % (g, p.get("synth_flag"), miss))
            continue
        if p["n_candidates"] != len(p["candidate_ids"]):
            errs.append("synth_in gap %s: n_candidates %r != %d candidate ids" % (g, p["n_candidates"], len(p["candidate_ids"])))
        want = auto_order(p["n_targets"], p["n_candidates"], p["n_answered"])
        if p["order"] != want:
            errs.append("synth_in gap %s: order %r, AUTO_ORDER of (%r, %r, %r) is %r"
                        % (g, p["order"], p["n_targets"], p["n_candidates"], p["n_answered"], want))
        n_first += p["order"] == "first"
    info.append("synth_in: %d records, order recomputed from the counts (first %d, after %d); n_targets recomputed, n_answered "
                "attested by the run" % (n, n_first, n - n_first))
    return errs, info


def _norm_ws(t):
    return " ".join(t.split())


def auto_rule_doc_errors(docs):
    """CF C6, fail closed: the entrant declaration and the prereg each contain AUTO_RULE and SEPARATED_RULE verbatim."""
    if not docs or len(docs) != 2:
        return ["--counted with synth 'auto' needs --auto-rule-docs DECL.md PREREG.md (entrant declaration, prereg text)"]
    errs = []
    for p in docs:
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            errs.append("--auto-rule-docs %s unreadable (%s)" % (p, e.__class__.__name__))
            continue
        for name, rule in FIXED_RULES:
            if _norm_ws(rule) not in _norm_ws(text):
                errs.append("%s does not contain %s verbatim" % (p, name))
    return errs


EDV0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "evo", "edv0")
STAGING_FILES = ("adapter/protocol/corpus.py", "adapter/protocol/frames.py", "adapter/protocol/families.py")
READ_AUDIT_SCOPE = ("the structure read audit sees the Python process only (audit events open, os.listdir, os.scandir), compares "
                    "realpaths, and classes .py/.pyc/.so opens as code; it relies on the learner being unable to change adapter code")
STAGED_RECORD_KEYS = ("read_audit_scope", "dev_split_traffic_sha256", "dev_split_messages_sha256", "dev_split_labelled_sha256", "dev_split_n_rows_read",
                      "dev_split_n_left_out", "staging_code_sha256", "traffic_checker_side_only")


def _message(records):
    """First non-empty client record (own copy of struct0.message for decoded records)."""
    return next((b for d, b in records if d == "C" and b), b"")


def staged_set(traffic_path, edv0_root=EDV0):
    """C4 (CF 15 Dec, option A): stage the pinned traffic file on the checker side, in a temp dir, with the edv0 staging code
    (corpus.jsonl_items + corpus.stage + frames.decode; labels by families.expected_projection inside stage), and return the
    counts and shas over what STRUCT-0 reads in staged mode. The line formulas and the label form are this file's own copies."""
    import shutil
    import tempfile
    sys.path.insert(0, os.path.abspath(edv0_root))
    try:
        from adapter.protocol import corpus as CO, frames as FR
        tmp = tempfile.mkdtemp(prefix="check_setup_stage_")
        try:
            meta = CO.stage(CO.jsonl_items(traffic_path), tmp)
            rows, left, n_labelled = [], 0, 0
            for m in meta:
                lab = m.get("label")
                d = None
                if lab:
                    with open(os.path.join(tmp, "inputs", m["input_id"] + ".bin"), "rb") as f:
                        d = FR.decode(f.read())
                n_labelled += 1 if lab else 0
                if not lab or d is None:
                    left += 1
                    continue
                rows.append((d[0], _message(d[2]).hex(), lab.split(" ", 1)[1] if lab.startswith("identified ") else lab))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    finally:
        sys.path.pop(0)

    def h(lines):
        return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()
    return {"n_inputs": len(meta), "n_labelled": n_labelled, "n_rows_read": len(rows), "n_left_out": left,
            "messages_sha256": h("%s:%s" % (t, m) for t, m, _ in rows), "labelled_sha256": h("%s:%s:%s" % r for r in rows)}


PROFILE1_PIN_KEY = "profile1_compile_sha256"   # freeze record: sha256 of research/evo/edv0/profile1/compile.py (FRAME-1, KH)
PAYLOAD_MARKS = ("frame payload:", '"frame": "payload"', '"frame":"payload"', "profile1End(", "p1NeedPayload(", "EndInput(")


def profile1_errors(record, ledger_path, edv0_root=EDV0):
    """FRAME-1 (KH conditions on the TCP payload frame), fail closed: a counted synth 'auto' run compiles with the pinned compiler
    only (the freeze record's profile1_compile_sha256 equals this checkout's profile1/compile.py; a changed compiler needs a new
    freeze), and no candidate in SYSTEM's ledger carries a TCP payload clause (dev-only): its frame field, its compile-report
    note or its Go names anywhere in the ledger text are refused. Returns errors."""
    errs = []
    pin = (record or {}).get(PROFILE1_PIN_KEY)
    try:
        got = file_sha256(os.path.join(edv0_root, "profile1", "compile.py"))
    except OSError as e:
        got = "unreadable (%s)" % e.__class__.__name__
    if not pin:
        errs.append("freeze record lacks %s (the compiler a counted run may use)" % PROFILE1_PIN_KEY)
    elif pin != got:
        errs.append("profile1/compile.py sha256 %s, freeze record pins %s: a changed compiler needs a new freeze" % (got, pin))
    try:
        with open(ledger_path, "rb") as f:
            text = f.read().decode("utf-8", "replace")
    except (TypeError, OSError) as e:
        return errs + ["SYSTEM ledger unreadable for the payload-frame scan (%s)" % e.__class__.__name__]
    hits = sorted({m for m in PAYLOAD_MARKS if m in text})
    if hits:
        errs.append("SYSTEM ledger shows a TCP payload frame (%s): FRAME-1 is dev-only, refused in a counted run" % ", ".join(hits))
    return errs


def staged_errors(record, traffic_path, ledger_recs, edv0_root=EDV0):
    """C4, fail closed: the freeze record pins the dev split (traffic bytes, staging code, recomputed shas and counts, and that the
    traffic file is read on the checker side only); check_setup re-stages the pinned file and every structure_read record in
    SYSTEM's ledger must equal the recompute (full set read). Never reads the run's stage/. Returns (errors, info lines)."""
    errs, info = [], []
    miss = [k for k in STAGED_RECORD_KEYS if k not in (record or {})]
    if miss:
        return ["freeze record lacks %s (staged structure source, C4)" % ", ".join(miss)], info
    if _norm_ws(str(record["read_audit_scope"])) != _norm_ws(READ_AUDIT_SCOPE):
        errs.append("freeze record: read_audit_scope must state READ_AUDIT_SCOPE verbatim")
    if record["traffic_checker_side_only"] is not True:
        errs.append("freeze record: traffic_checker_side_only must be true (the dev split file never enters the learner namespace)")
    if not traffic_path:
        return errs + ["staged structure source needs --staged-traffic (the pinned dev split file, checker side)"], info
    try:
        tsha = file_sha256(traffic_path)
    except OSError as e:
        return errs + ["--staged-traffic %s unreadable (%s)" % (traffic_path, e.__class__.__name__)], info
    if tsha != record["dev_split_traffic_sha256"]:
        return errs + ["--staged-traffic sha256 %s, freeze record pins %s" % (tsha, record["dev_split_traffic_sha256"])], info
    pins = record["staging_code_sha256"] if isinstance(record["staging_code_sha256"], dict) else {}
    for rel in STAGING_FILES:
        got = file_sha256(os.path.join(edv0_root, rel))
        if pins.get(rel) != got:
            errs.append("staging code %s sha256 %s, freeze record pins %r: a changed file needs a new freeze" % (rel, got, pins.get(rel)))
    if errs:
        return errs, info
    got = staged_set(traffic_path, edv0_root)
    info.append("staged dev split (checker side): %(n_inputs)d inputs, %(n_rows_read)d read, %(n_left_out)d left out" % got)
    want = {"messages_sha256": "dev_split_messages_sha256", "labelled_sha256": "dev_split_labelled_sha256",
            "n_rows_read": "dev_split_n_rows_read", "n_left_out": "dev_split_n_left_out"}
    for k, rk in want.items():
        if got[k] != record[rk]:
            errs.append("recomputed %s %r != freeze record %s %r" % (k, got[k], rk, record[rk]))
    ledger_keys = {"rows_read_messages_sha256": "messages_sha256", "rows_read_labelled_sha256": "labelled_sha256",
                   "n_rows_read": "n_rows_read", "n_rows_left_out": "n_left_out"}
    n = 0
    for r in ledger_recs or []:
        p = r.get("payload") or {}
        if p.get("stage") != "structure_read":
            continue
        n += 1
        for lk, gk in ledger_keys.items():
            if p.get(lk) != got[gk]:
                errs.append("structure_read gap %s: %s %r, recomputed %r (a run that read another or a partial set fails)"
                            % (p.get("gap"), lk, p.get(lk), got[gk]))
        # KH Q-a (2): the run's read audit (paths the runtime reported opened in the structure step) shows no read outside stage/
        # and one read per labelled staged input
        if p.get("reads_outside_stage") != 0 or p.get("reads_in_stage") != got["n_labelled"]:
            errs.append("structure_read gap %s: read audit reads_outside_stage=%r reads_in_stage=%r, needs 0 and %d (labelled inputs)"
                        % (p.get("gap"), p.get("reads_outside_stage"), p.get("reads_in_stage"), got["n_labelled"]))
    if n == 0:
        errs.append("SYSTEM ledger has no structure_read record: nothing shows what STRUCT-0 read")
    info.append("structure_read: %d ledger records compared with the recompute" % n)
    return errs, info


def timeout_budget_of(d):
    """The replay-timeout budget a run was on: an arms dev_run output (top level, set only when on) or SYSTEM's run_start
    record (payload key, set only when on). None = off."""
    if "payload" in d:
        return (d.get("payload") or {}).get("replay_timeout_budget")
    return d.get("replay_timeout_budget")


def timeout_budget_errors(runs, system_run_start=None, counted=False):
    """Absent everywhere: off, no error. Otherwise the same N in every run and in SYSTEM's run_start when given. --counted
    always needs SYSTEM's run_start (--system-run-start), and its value is compared even when it is None (off), so a
    SYSTEM-on / arms-off mismatch cannot pass silently (KH on #443 7e763807)."""
    errs = []
    if counted and system_run_start is None:
        errs.append("--counted needs SYSTEM's run_start (--system-run-start): the replay-timeout budget must be compared with SYSTEM's")
    vals = [(n, timeout_budget_of(d)) for n, d in runs]
    if system_run_start is not None:
        vals.append(system_run_start)
    if len(set(v for _, v in vals)) > 1:
        errs.append("replay_timeout_budget differs: %s" % ", ".join("%s=%r" % nv for nv in vals))
    return errs


def system_run_start_errors(runs, run_start, counted=False):
    """Every arm run against SYSTEM's run_start record (KH notes on #431):
    (a) the --loc-widen rule (absent = "none" on both sides; SYSTEM writes the key only when on) equals SYSTEM's;
    (d) the adapter setting: go_only, local_verify, protocols_md_sha256 and go_test_subset_sha256 of SYSTEM's run_start adapter_meta
        equal each run's adapter_meta (v8 R4: a counted SYSTEM run uses --e2e1-protocols-md, as the arms); with --counted a run_start
        without adapter_meta is refused;
    (c) SYSTEM's --replay-call-cap (run_start replay_call_cap_s, absent = off) equals the run's (absent = off; ARMS-COST-PARITY);
    (d) SYSTEM's --parent-relative-cap (run_start parent_relative_cap, absent = off) equals the run's (absent = off). chunk_walls
        is record-only (it changes no verdict) and is not compared;
    (b) --counted: every run was started with --expect-d0-tree (dev_run refuses a mismatch) and its D0 tree
        (gate_setting.d0_tree) equals SYSTEM's run_start tree, so the arms ran on SYSTEM's D0 (the 7 Dec tree lesson)."""
    pl = (run_start or {}).get("payload") or {}
    errs = []
    sys_rule = pl.get("loc_widen") or "none"
    for n, d in runs:
        rule = d.get("loc_widen") or "none"
        if rule != sys_rule:
            errs.append("loc_widen: %s=%r vs SYSTEM run_start %r" % (n, rule, sys_rule))
    sys_meta = pl.get("adapter_meta")             # (d) the adapter setting (v8 R4): SYSTEM's run_start adapter_meta vs each run's
    if isinstance(sys_meta, dict):
        for n, d in runs:
            m = setup_of(d)[1]
            for k in ADAPTER_SETTING_KEYS:
                if m.get(k) != sys_meta.get(k):
                    errs.append("adapter_meta.%s: %s=%r vs SYSTEM run_start %r (SYSTEM's --e2e1-protocols-md must match the arms' "
                                "adapter setting)" % (k, n, m.get(k), sys_meta.get(k)))
    elif counted:
        errs.append("SYSTEM run_start has no adapter_meta: the adapter setting cannot be compared")
    sys_cap = pl.get("replay_call_cap_s")         # (c) SYSTEM writes it only when --replay-call-cap is on; absent = off
    for n, d in runs:
        cap = d.get("replay_call_cap_s")          # the arm's dev_run --replay-call-cap, recorded only when on
        if cap != sys_cap:
            errs.append("replay_call_cap_s: %s=%r vs SYSTEM run_start %r (arms and SYSTEM need the same --replay-call-cap)" % (n, cap, sys_cap))
    sys_prc = pl.get("parent_relative_cap")       # (d) SYSTEM's --parent-relative-cap (#471): its run_start dict, absent = off
    for n, d in runs:
        prc = d.get("parent_relative_cap")        # the arms have no such setting today, so a SYSTEM cap is always refused
        if prc != sys_prc:
            errs.append("parent_relative_cap: %s=%r vs SYSTEM run_start %r (the arms do not honour --parent-relative-cap)" % (n, prc, sys_prc))
    if counted:
        sys_tree = pl.get("tree")
        if not sys_tree:
            errs.append("SYSTEM run_start has no tree: --counted needs it to check the arms' D0")
        for n, d in runs:
            if not (d.get("expect_d0_tree") or {}).get("equal"):
                errs.append("%s: --counted needs a run started with --expect-d0-tree (SYSTEM's recorded D0)" % n)
            tree = (d.get("gate_setting") or {}).get("d0_tree")
            if sys_tree and tree != sys_tree:
                errs.append("d0_tree: %s=%r vs SYSTEM run_start %r" % (n, tree, sys_tree))
    return errs


D0_RECORD_KEYS = ("d0_tree", "d0_strip_report_sha256")   # the freeze record's pins of the KH's pre-stripped D0 (REHEARSAL-1)


def d0_check_errors(d0chk, run_start, record):
    """--counted (REHEARSAL-1 items 2 and 5): SYSTEM's WORK/d0_check.json (dev_run --expect-d0-tree, --d0-strip-report) shows the
    run started on the D0 the freeze record pins: equal true, its d0_tree is SYSTEM's run_start tree and the record's d0_tree,
    its strip report sha is the record's d0_strip_report_sha256, and the report says counted, supplied token, catalog aligned,
    residue 0. Fails closed on a missing file, record or key."""
    if not isinstance(d0chk, dict):
        return ["--counted needs --system-d0-check (SYSTEM's WORK/d0_check.json from dev_run --expect-d0-tree --d0-strip-report)"]
    errs = []
    tree = ((run_start or {}).get("payload") or {}).get("tree")
    if d0chk.get("equal") is not True or not d0chk.get("expect_d0_tree"):
        errs.append("d0_check: SYSTEM was not started with --expect-d0-tree")
    if not tree or d0chk.get("d0_tree") != tree:
        errs.append("d0_check: d0_tree %r is not SYSTEM's run_start tree %r" % (d0chk.get("d0_tree"), tree))
    miss = [k for k in D0_RECORD_KEYS if not (record or {}).get(k)]
    if miss:
        errs.append("freeze record lacks %s (the KH's D0 pins)" % ", ".join(miss))
    else:
        if d0chk.get("d0_tree") != record["d0_tree"]:
            errs.append("d0_check: d0_tree %r is not the freeze record's d0_tree %r" % (d0chk.get("d0_tree"), record["d0_tree"]))
    sr = d0chk.get("strip_report") or {}
    if not miss and sr.get("sha256") != record["d0_strip_report_sha256"]:
        errs.append("d0_check: strip report sha %r is not the freeze record's %r" % (sr.get("sha256"), record["d0_strip_report_sha256"]))
    if not (sr.get("counted") is True and sr.get("label_token_source") == "supplied" and sr.get("catalog_aligned") is True
            and sr.get("residue_files") == 0):
        errs.append("d0_check: the strip report is not counted-shaped (counted, supplied token, catalog aligned, residue 0): %r" % (sr,))
    return errs


def run_start_errors_from_file(runs, rs_path, counted=False):
    with open(rs_path) as f:
        return system_run_start_errors(runs, json.load(f), counted)


GAP_KEY_RE = re.compile(r"G[0-9a-f]{16}")     # SYSTEM's gap_key form
FORBIDDEN = ("e2e1_hidden", "hidden_gap", "task_source_sealed", "m5_selection_sealed", "baseline_prompts_")


def _strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            for s in _strings(v):
                yield s
    elif isinstance(x, list):
        for v in x:
            for s in _strings(v):
                yield s
    elif x is not None:
        yield str(x)


def accepted_gap_ids(d, peers=()):
    """The dev gap ids a run's state may name: the run's dev set (dev_set_gap_ids, every M1 gap of its traffic) if it
    records one; else its own gap_ids when it searched the whole set; else (a --only-gaps run, e.g. leave-one-gap-out)
    the gap_ids of a whole-set peer run on the same traffic (same traffic_sha256). None when there is no such source."""
    if d.get("dev_set_gap_ids"):
        return set(d["dev_set_gap_ids"]), "dev_set_gap_ids"
    if not d.get("only_gaps") and d.get("gap_ids"):
        return set(d["gap_ids"]), "gap_ids"
    full = [p for p in peers if not p.get("only_gaps") and p.get("gap_ids") and d.get("traffic_sha256")
            and p.get("traffic_sha256") == d.get("traffic_sha256")]
    sets = {tuple(sorted(p.get("dev_set_gap_ids") or p["gap_ids"])) for p in full}
    if len(sets) == 1:
        return set(sets.pop()), "whole-set peer on the same traffic"
    return None, "no whole-set run on the same traffic" if not sets else "whole-set peers disagree"


def consumed_ledger_shas(d):
    """The dev ledger shas the run consumed, from its own ledger (build_state's acquire event), plus any file shas the
    run record names."""
    out = []
    for e in (d.get("ledger") or {}).get("events", []):
        if e.get("op") == "acquire":
            out += list(e.get("dev_ledger_sha256") or [])
    return sorted(set(out) | set(d.get("dev_ledgers_sha256") or []))


def provenance_errors(name, d, state_paths, peers=()):
    """CF/PI 08:30Z (A), fail closed: the files behind an arm's dev-derived state (dev logs, witnesses, dev ledgers) are
    found among `state_paths` by the sha256 the run record names (the ledgers by the shas the run's own acquire event
    records), so the check binds to what the run consumed, not to which file was passed. Every item they name (log
    "item", witness "gap", ledger event "item") and every SYSTEM gap key anywhere in them must be one of the run's dev
    gaps (accepted_gap_ids); a hidden or sealed path name fails. The hidden ids are not known here, so this is the
    inverse check. Returns (errors, number of items checked)."""
    errs, n = [], 0
    accepted, src = accepted_gap_ids(d, peers)
    want = [("dev logs", d.get("dev_logs_sha256")), ("witnesses", d.get("witnesses_sha256"))]
    want = [(k, x) for k, x in want if x]
    led = consumed_ledger_shas(d)
    if want and not led:
        errs.append("%s: dev-derived state but no dev ledger sha in the run (fail closed)" % name)
    want += [("dev ledger", x) for x in led]
    if not want:
        return errs, 0
    if not accepted:
        return errs + ["%s: no dev gap list to check the state against: %s (fail closed)" % (name, src)], 0
    by_sha = {}
    for p in state_paths:
        with open(p, "rb") as f:
            by_sha[hashlib.sha256(f.read()).hexdigest()] = p
    for kind, sha in want:
        if sha not in by_sha:
            errs.append("%s: %s file sha256 %s not given (fail closed)" % (name, kind, sha))
            continue
        with open(by_sha[sha]) as f:
            obj = json.load(f)
        if kind == "dev logs":
            named = [lg.get("item") for lg in obj]
        elif kind == "witnesses":
            named = [w.get("gap") for w in obj]
        else:
            named = [e["item"] for e in obj.get("events", []) if "item" in e]
        for it in named:
            n += 1
            if it not in accepted:
                errs.append("%s: %s names item %r, not a dev gap of this run" % (name, kind, it))
        for s in _strings(obj):
            for g in GAP_KEY_RE.findall(s):
                n += 1
                if g not in accepted:
                    errs.append("%s: %s refers to gap key %s, not a dev gap of this run" % (name, kind, g))
            if any(t in s for t in FORBIDDEN):
                errs.append("%s: %s refers to a hidden or sealed location" % (name, kind))
    return errs, n


DETECTOR_KEYS = ("tree_id", "knowledge_sha256_by_gap")   # end-of-run detector state and the adapter's own gap index (g01...)


def admitted_prefix(d):
    """Items observed before the run's first admission (None: the run admitted nothing). Up to there the detector is D0 in
    every arm; after an admission it differs per arm, so per-gap lists and knowledge are compared on that prefix only."""
    ev = ((d.get("ledger") or {}).get("events")) or []
    out = []
    for e in ev:
        if e.get("op") == "admit":
            return out
        if e.get("op") == "observe" and e.get("item") not in out:
            out.append(e.get("item"))
    return None


def compare_detail(runs):
    """runs: [(name, dict)]. Returns (differences, coverage). Per pair (first run vs each other run), per gap searched in both:
    - the supplied-knowledge sha is compared on every gap;
    - on the pre-admission prefix (gaps observed before the EARLIEST first admission of the two runs; all gaps when neither
      admitted) the detector is D0 in both, so tree_id and every PER_GAP_KEYS field are compared, with no exception;
    - after it, a gap is compared on every field only where both runs recorded the same tree_id; otherwise it is listed as
      not compared ("different detector tree", or "tree_id not recorded"), never skipped silently.
    A gap searched in one run only is listed as not compared too. coverage: [{pair, compared: [...], not_compared: [...]}]."""
    diffs, coverage = [], []
    (n0, d0), rest = runs[0], runs[1:]
    kw0, m0 = setup_of(d0)
    pre0 = admitted_prefix(d0)
    if m0 == {}:
        diffs.append("%s: no adapter_meta" % n0)
    for n, d in rest:
        kw, m = setup_of(d)
        if kw != kw0:
            diffs.append("adapter_kwargs %s=%r vs %s=%r" % (n0, kw0, n, kw))
        if m == {}:
            diffs.append("%s: no adapter_meta" % n)
        pre = admitted_prefix(d)
        moved = pre0 is not None or pre is not None
        for k in sorted(set(m0) | set(m)):
            if moved and k in DETECTOR_KEYS:          # end-of-run detector state; covered per gap below
                continue
            if k in RUN_KEYS:
                a, b = m0.get(k) or {}, m.get(k) or {}
                for g in sorted(set(a) & set(b)):
                    if a[g] != b[g]:
                        diffs.append("%s[%s]: %s=%s vs %s=%s" % (k, g, n0, a[g], n, b[g]))
            elif m0.get(k) != m.get(k):
                diffs.append("adapter_meta.%s: %s=%r vs %s=%r" % (k, n0, m0.get(k), n, m.get(k)))
        if d0.get("loc_widen", "none") != d.get("loc_widen", "none"):   # SYSTEM's --loc-widen rule (PR C): one for every arm
            diffs.append("loc_widen: %s=%r vs %s=%r" % (n0, d0.get("loc_widen", "none"), n, d.get("loc_widen", "none")))
        if "gap_ids" in d0 and "gap_ids" in d:
            if d0.get("only_gaps") or d.get("only_gaps"):     # a --only-gaps run observes a subset of the dev set
                sub, sup = (d0, d) if d0.get("only_gaps") and not d.get("only_gaps") else (d, d0)
                if not set(sub["gap_ids"]) <= set(sup["gap_ids"]) or (
                        sub.get("only_gaps") and set(sub["gap_ids"]) != set(sub["only_gaps"].split(","))):
                    diffs.append("gap_ids: %s=%r vs %s=%r (an --only-gaps run must observe exactly its gaps, "
                                 "inside the other run's set)" % (n0, d0["gap_ids"], n, d["gap_ids"]))
            elif d0["gap_ids"] != d["gap_ids"]:
                diffs.append("gap_ids: %s=%r vs %s=%r" % (n0, d0["gap_ids"], n, d["gap_ids"]))
        p0, p = d0.get("per_gap") or {}, d.get("per_gap") or {}
        prefix = None if not moved else set(pre0 if pre0 is not None else p0) & set(pre if pre is not None else p)
        cov = {"pair": [n0, n], "compared": [], "not_compared": []}
        for g in sorted(set(p0) ^ set(p)):
            cov["not_compared"].append({"gap": g, "why": "searched in one run only"})
        for g in sorted(set(p0) & set(p)):
            a, b = p0[g], p[g]
            if "supplied_knowledge_sha256" in a or "supplied_knowledge_sha256" in b:
                if a.get("supplied_knowledge_sha256") != b.get("supplied_knowledge_sha256"):
                    diffs.append("per_gap[%s].supplied_knowledge_sha256: %s=%s vs %s=%s" % (
                        g, n0, a.get("supplied_knowledge_sha256"), n, b.get("supplied_knowledge_sha256")))
            if prefix is None or g in prefix:
                where = "pre-admission"
            elif a.get("tree_id") is not None and a.get("tree_id") == b.get("tree_id"):
                where = "same detector tree"
            else:
                why = "tree_id not recorded" if a.get("tree_id") is None or b.get("tree_id") is None else "different detector tree"
                cov["not_compared"].append({"gap": g, "why": why})
                continue
            cov["compared"].append({"gap": g, "where": where})
            if a.get("tree_id") != b.get("tree_id"):
                diffs.append("per_gap[%s].tree_id: %s=%s vs %s=%s" % (g, n0, a.get("tree_id"), n, b.get("tree_id")))
            for f in PER_GAP_KEYS:
                if a.get(f) != b.get(f):
                    diffs.append("per_gap[%s].%s: %s=%s vs %s=%s" % (g, f, n0, a.get(f), n, b.get(f)))
        coverage.append(cov)
    return diffs, coverage


def compare(runs):
    """runs: [(name, dict)]. Returns a list of difference strings (empty: equal)."""
    return compare_detail(runs)[0]


def plan_compare_errors(name, out):
    """Differences of one plan_compare output from move-space equality with SYSTEM (empty: equal on every gap)."""
    errs = []
    if not (out.get("arm_localize") or {}).get("applied"):
        errs.append("%s: plan_compare ran without localize; the equality check needs the arms localized" % name)
    rows = out.get("rows") or []
    if not rows:
        errs.append("%s: no gaps" % name)
    for r in rows:
        c, k = r.get("cands") or {}, r.get("knowledge") or {}
        for f, ok in (("only_system", c.get("only_system") == 0), ("only_arm", c.get("only_arm") == 0),
                      ("arm_pre_truncation_list_eq_system", c.get("arm_pre_truncation_list_eq_system") is True),
                      ("knowledge_sha256", k.get("arm_knowledge_sha256") is not None
                       and k.get("arm_knowledge_sha256") == k.get("system_knowledge_sha256")),
                      ("triage", (r.get("triage") or {}).get("arm") == (r.get("triage") or {}).get("system")),
                      ("plan", (r.get("plan") or {}).get("arm_eq_system") is True),
                      ("system_probes (SYSTEM would run a charged probe the arms do not: needs_probe and the adapter has probe())",
                       isinstance(r.get("needs_probe"), bool) and isinstance(r.get("adapter_has_probe"), bool)
                       and r.get("system_probes") is False
                       and not (r["needs_probe"] and r["adapter_has_probe"]))):   # CF 08:35Z: either missing fails
            if not ok:
                errs.append("%s: gap %s: %s differs from SYSTEM" % (name, r.get("gap"), f))
    return errs


def first_order_record(log_path):
    """SYSTEM's first `order` record of a run log (the first gap, searched with an empty history)."""
    with open(log_path) as f:
        for line in f:
            pl = (json.loads(line).get("payload") or {}) if line.strip() else {}
            if isinstance(pl, dict) and pl.get("stage") == "order":
                return pl
    return None


def system_order_errors(pc, log_path):
    """Engineer/PI 05:53Z: STATIC-SYSTEM-ORDER with history [] must reproduce, id for id, SYSTEM's logged order on the first
    gap of a real SYSTEM run. SYSTEM's order keeps byte-identical repeats of a diff; the arms keep the first copy, so
    SYSTEM's order is reduced to the first occurrence of each diff (via plan_compare's id -> diff map) before comparing."""
    rec = first_order_record(log_path)
    if rec is None:
        return ["%s: no order record" % log_path], None
    row = [r for r in pc.get("rows") or [] if r.get("gap") == rec.get("gap")]
    if not row:
        return ["plan_compare has no row for SYSTEM's first gap %s" % rec.get("gap")], None
    row = row[0]
    if row.get("static_order_ids") is None:
        return ["plan_compare row %s has no static_order_ids" % rec.get("gap")], None
    dsha = {}
    for i, d in zip(row["system_list_ids"], row["system_list_diff_sha256"]):
        dsha.setdefault(i, d)
    sys_ids, seen = [], set()
    for x in rec.get("order") or []:
        cid = x[0] if isinstance(x, list) else x
        key = dsha.get(cid, "id:" + str(cid))
        if key in seen:
            continue
        seen.add(key)
        sys_ids.append(cid)
    arm = row["static_order_ids"]
    info = {"gap": rec.get("gap"), "n_system_order": len(rec.get("order") or []), "n_system_dedup": len(sys_ids), "n_arm": len(arm)}
    if arm != sys_ids:
        k = next((j for j, (a, b) in enumerate(zip(arm, sys_ids)) if a != b), min(len(arm), len(sys_ids)))
        return ["STATIC-SYSTEM-ORDER differs from SYSTEM's order on %s at position %d (arm %s, SYSTEM %s; lengths %d vs %d)"
                % (rec.get("gap"), k, arm[k] if k < len(arm) else None, sys_ids[k] if k < len(sys_ids) else None,
                   len(arm), len(sys_ids))], info
    return [], info


def main(argv=None):
    paths = list(argv if argv is not None else sys.argv[1:])
    if paths and paths[0] == "--system-order":
        with open(paths[1]) as f:
            pc = json.load(f)
        errs, info = system_order_errors(pc, paths[2])
        if errs:
            print("\n".join(errs))
            return 1
        print("STATIC-SYSTEM-ORDER reproduces SYSTEM's logged order id for id: gap %(gap)s, %(n_arm)d candidates "
              "(SYSTEM %(n_system_order)d with repeats, %(n_system_dedup)d without)" % info)
        return 0
    if paths and paths[0] == "--plan-compare":
        errs, n = [], 0
        for p in paths[1:]:
            with open(p) as f:
                out = json.load(f)
            n += len(out.get("rows") or [])
            errs += plan_compare_errors(p, out)
        if errs or not paths[1:]:
            print("\n".join(errs or ["give plan_compare outputs"]))
            return 1
        print("move space equal to SYSTEM (with localize): %d files, %d gaps; only_system 0, only_arm 0, list, order, "
              "knowledge, triage and plan identical on every gap" % (len(paths) - 1, n))
        return 0
    counted = "--counted" in paths
    paths = [p for p in paths if p != "--counted"]
    declared = record = None
    for opt in ("--protocols-sha256", "--protocols-record"):
        if opt in paths:
            i = paths.index(opt)
            if i + 1 >= len(paths):
                raise SystemExit("%s needs a value" % opt)
            if opt == "--protocols-sha256":
                declared = paths[i + 1]
            else:
                record = paths[i + 1]
            paths = paths[:i] + paths[i + 2:]
    ledger, docs = None, None
    if "--system-ledger" in paths:               # --system-ledger RUN.jsonl: SYSTEM's run.jsonl (CF C3)
        i = paths.index("--system-ledger")
        if i + 1 >= len(paths):
            raise SystemExit("--system-ledger needs a value")
        ledger = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
    ledger_sha = None
    if "--system-ledger-sha256" in paths:        # the SYSTEM ledger sha the counted closure records (CF on #507, point 3)
        i = paths.index("--system-ledger-sha256")
        if i + 1 >= len(paths):
            raise SystemExit("--system-ledger-sha256 needs a value")
        ledger_sha = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
    staged_traffic = None
    if "--staged-traffic" in paths:              # --staged-traffic FILE: the pinned dev split file, read on the checker side (C4)
        i = paths.index("--staged-traffic")
        if i + 1 >= len(paths):
            raise SystemExit("--staged-traffic needs a value")
        staged_traffic = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
    if "--auto-rule-docs" in paths:              # --auto-rule-docs DECL.md PREREG.md (CF C6)
        i = paths.index("--auto-rule-docs")
        if i + 2 >= len(paths):
            raise SystemExit("--auto-rule-docs needs two files")
        docs = paths[i + 1:i + 3]
        paths = paths[:i] + paths[i + 3:]
    d0chk_path = None
    if "--system-d0-check" in paths:             # --system-d0-check FILE: SYSTEM's WORK/d0_check.json (REHEARSAL-1)
        i = paths.index("--system-d0-check")
        if i + 1 >= len(paths):
            raise SystemExit("--system-d0-check needs a value")
        d0chk_path = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
    sys_rs = None
    if "--system-run-start" in paths:            # --system-run-start RS.json: SYSTEM's run_start record (one JSON object)
        i = paths.index("--system-run-start")
        rs_path = paths[i + 1]
        paths = paths[:i] + paths[i + 2:]
        sys_rs = (rs_path, timeout_budget_of(json.load(open(rs_path))))
    state = []
    if "--state" in paths:                       # --state FILE...: the dev logs, witnesses and ledgers behind the runs
        i = paths.index("--state")
        paths, state = paths[:i], paths[i + 1:]
    if len(paths) < (1 if counted else 2):
        raise SystemExit("give at least two run outputs (or --counted and one)")
    runs = [(p, json.load(open(p))) for p in paths]
    diffs, coverage = compare_detail(runs) if len(runs) > 1 else ([], [])
    diffs += timeout_budget_errors(runs, sys_rs, counted)
    if sys_rs is not None:                       # loc_widen always; with --counted also the D0 tree
        diffs += run_start_errors_from_file(runs, sys_rs[0], counted)
    if counted:
        rs_obj = json.load(open(sys_rs[0])) if sys_rs is not None else None
        e, info = protocols_errors(runs, rs_obj, declared, record)
        diffs += e + dev_only_errors(runs, rs_obj)
        try:
            with open(record) as f:
                d0_rec = json.load(f)
        except (TypeError, OSError, ValueError):
            d0_rec = None                        # d0_check_errors fails closed on a missing record
        try:
            with open(d0chk_path) as f:
                d0chk = json.load(f)
        except (TypeError, OSError, ValueError):
            d0chk = None
        diffs += d0_check_errors(d0chk, rs_obj, d0_rec)
        e, synth = synth_errors(runs, rs_obj)
        diffs += e + synth_select_errors(runs, rs_obj)
        if synth == "auto":
            try:
                with open(record) as f:
                    pin_rec = json.load(f)
            except (TypeError, OSError, ValueError):
                pin_rec = None                   # pin_errors fails closed on a missing record
            diffs += pin_errors(pin_rec, rs_obj, staged_traffic)
            e, more = system_ledger_errors(ledger, rs_obj, ledger_sha)
            diffs += e + auto_rule_doc_errors(docs) + profile1_errors(pin_rec, ledger)
            info = list(info) + more
            if structure_source_of(rs_obj) == "staged" and not e:
                try:
                    with open(record) as f:
                        rec = json.load(f)
                except (TypeError, OSError, ValueError):
                    rec = None                   # protocols_errors already names a missing record; staged_errors fails closed
                e, more = staged_errors(rec, staged_traffic, load_ledger(ledger))
                diffs += e
                info = list(info) + more
        elif ledger or docs or staged_traffic:
            diffs.append("--system-ledger / --auto-rule-docs / --staged-traffic given but SYSTEM's run_start has no synth 'auto'")
        for line in info:
            print(line)
        n_items, n_state = 0, 0
        for n, d in runs:
            diffs += counted_errors(n, d, declared)
            e, k = provenance_errors(n, d, state, [r for _, r in runs])
            diffs += e
            n_items += k
            n_state += 1 if k else 0
        print("provenance: %d runs with dev-derived state, %d items checked against the run's own dev gap list" % (n_state, n_items))
    nc = sum(len(c["compared"]) for c in coverage)
    nn = sum(len(c["not_compared"]) for c in coverage)
    for c in coverage:
        for x in c["not_compared"]:
            print("not compared: %s vs %s gap %s: %s" % (c["pair"][0], c["pair"][1], x["gap"], x["why"]))
    if diffs:
        print("\n".join(diffs))
        return 1
    print("setup equal: %d runs%s; per-gap pairs compared %d, not compared %d" % (
        len(paths), " (counted setting, arm_localize applied in every run record)" if counted else "", nc, nn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
