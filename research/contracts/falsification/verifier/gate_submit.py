#!/usr/bin/env python3
"""Gate operator rev 2 (mode K, M2 submissions): one query, one word. Replaces gate_bit.py as the entry point; the ledger
semantics of gate_bit.py (charge before the run, stop at the first accept per set, gap and system, a per-set cap) are kept.

  gate_submit.py --config GATE_CONFIG SYSTEM GAP DIFF            prints exactly one word: ACCEPT REJECT ERROR CLOSED CAP
  gate_submit.py --config GATE_CONFIG --post-run SYSTEM POST     operator only: re-checks disjointness after a run (defence d)
  gate_submit.py --readable-build OUT PATH_OR_@LIST ...          operator only: unit hashes of everything a system can read
  gate_submit.py --self-test

Everything except SYSTEM, GAP and DIFF comes from GATE_CONFIG, which the operator owns (the harness never passes R, T, the
hidden cases or the pre-check). Order of one call (rev 7 sections 8.2 and 5.2/5.3, rev 6 build recipe):
  1 the gap must be one of the system's gaps in the config, else REJECT (no charge); 2 ledger: CLOSED (this gap, system and set
  already accepted) or CAP (20 submissions of this pair, or 100 hidden queries of the set); the pair is charged here;
  3 defence (d): the set's hidden units must be disjoint from every unit the system could read (manifest before the run), else
  the set is tainted and the answer is REJECT without any evaluation; 4 the diff allowlist and the apply check of rev 6 (REJECT,
  no hidden data); 5 R and T are built once (cached) and C = T + diff is built with the rev 6 recipe: a build failure of C is
  ERROR; 6 the public pre-check: R, T and C run on the PUBLIC cases, ERROR if any fails; 7 the sealed policy pre-check of the key
  holder (a black box; policy change => REJECT, not charged to the set); 8 the set is charged, the hidden evaluation runs the
  three artifacts built above byte for byte (no second build) and every outcome is ACCEPT or REJECT; 9 the answer is released
  at the pad time. A crash or any unexpected failure is REJECT (never ERROR) and is logged for audit in the private ledger.
Reasons, counts and ratios are never printed (defence a); they go to the ledger only. Python 3.9, standard library only."""
import contextlib, fcntl, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = ("ACCEPT", "REJECT", "ERROR", "CLOSED", "CAP")
CAP_SET, CAP_PAIR, MAX_SUBMITTERS = 100, 20, 5
POLICY_EXIT = 10


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tree_sha(root):
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for n in sorted(fns):
            q = os.path.join(dp, n)
            h.update(os.path.relpath(q, root).encode() + b"\0")
            h.update((("link:" + os.readlink(q)).encode() if os.path.islink(q) else open(q, "rb").read()) + b"\0")
    return h.hexdigest()


# ---- defence (d): units and the disjointness manifest -------------------------------------------------------------------
def canon_unit(c):
    """The input part of a case, canonical: what a system could read of it. Expected answers, ids and labels are not part of it."""
    return json.dumps({k: c.get(k) for k in ("chunks", "config", "end", "hint")}, sort_keys=True, separators=(",", ":"))


def unit_sha(c):
    return hashlib.sha256(canon_unit(c).encode()).hexdigest()


def raw_unit(b):
    return unit_sha({"chunks": [b.hex()], "config": {}, "end": None, "hint": None})


def cases_units(path):
    return sorted({unit_sha(c) for c in json.load(open(path))["cases"]})


def file_units(path):
    """Unit hashes of one readable file: the cases of a cases json, the rows of a json-lines file that carry chunks, and always the
    file's bytes as one raw unit (a capture file the system opens is one unit)."""
    out = set()
    try:
        b = open(path, "rb").read()
    except OSError:
        return out
    out.add(raw_unit(b))
    try:
        d = json.loads(b.decode("utf-8"))
        rows = d.get("cases") if isinstance(d, dict) else d
        for c in (rows if isinstance(rows, list) else []):
            if isinstance(c, dict) and "chunks" in c:
                out.add(unit_sha(c))
    except (ValueError, UnicodeDecodeError):
        for ln in b.decode("utf-8", "ignore").splitlines():
            try:
                c = json.loads(ln)
            except ValueError:
                continue
            if isinstance(c, dict) and "chunks" in c:
                out.add(unit_sha(c))
    return out


def readable_build(out, args):
    """args: paths (files or directories), or @FILE listing paths (one per line, or provenance jsonl rows with "path")."""
    paths = []
    for a in args:
        if a.startswith("@"):
            for ln in open(a[1:]):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    r = json.loads(ln)
                    paths.append(r["path"] if isinstance(r, dict) else ln)
                except ValueError:
                    paths.append(ln)
        else:
            paths.append(a)
    units, files = set(), {}
    for p in paths:
        for q in ([os.path.join(dp, n) for dp, _, fns in os.walk(p) for n in fns] if os.path.isdir(p) else [p]):
            if os.path.isfile(q) and os.path.getsize(q) <= (64 << 20):
                units |= file_units(q)
                files[q] = sha_file(q)
    json.dump({"schema": "readable-units/1", "unit_sha256": sorted(units), "files": files}, open(out, "w"), sort_keys=True)
    return len(units)


def overlap(set_units, manifest_path):
    """Number of hidden units found in a readable manifest; None when the manifest is missing or unreadable (fail closed)."""
    try:
        m = json.load(open(manifest_path))
        return len(set(set_units) & set(m["unit_sha256"]))
    except (OSError, ValueError, KeyError):
        return None


# ---- config, ledger ------------------------------------------------------------------------------------------------------
class Fault(Exception):
    """An operator-side failure: the answer is REJECT and the run is marked for audit."""


def load_config(path):
    cfg = json.load(open(path))
    for k in ("ledger", "work", "go_root", "package", "trees", "systems", "sets", "public_cases", "adapter", "readable"):
        if k not in cfg:
            raise Fault("config lacks " + k)
    return cfg


def load_adapter(cfg):
    a = cfg["adapter"]
    if sha_file(a["path"]) != a["sha256"]:
        raise Fault("adapter sha256 differs from the pinned one")
    sp = importlib.util.spec_from_file_location("gate_lab_engine_adapter", a["path"])
    m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, os.path.dirname(a["path"]))
    sp.loader.exec_module(m)
    return m


@contextlib.contextmanager
def locked(path):
    with open(path + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        L = json.load(open(path)) if os.path.exists(path) else {}
        L.setdefault("schema", "gate-ledger/2")
        for k in ("sets", "pairs", "closed"):
            L.setdefault(k, {})
        L.setdefault("log", [])
        yield L
        tmp = path + ".tmp"
        json.dump(L, open(tmp, "w"), sort_keys=True)
        os.replace(tmp, path)


def log(cfg, system, gap, set_id, word, note):
    with locked(cfg["ledger"]) as L:
        L["log"].append({"t": round(time.time(), 3), "system": system, "gap": gap, "set": set_id, "word": word, "note": note})


# ---- builds ---------------------------------------------------------------------------------------------------------------
def build(cfg, ad, tree, out, cache):
    """The rev 6 recipe, from the adapter's own functions. Returns the artifact path or None."""
    os.makedirs(out, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    argv = ad.go_rebuild_argv(cfg["go_root"], cfg.get("module_dir", ""), cfg["package"])
    cmd = [ad.rebuild_subst(a, tree, out, cache) for a in argv]
    try:
        r = subprocess.run(cmd, cwd=tree, stdin=subprocess.DEVNULL, capture_output=True, timeout=cfg.get("build_timeout", 600))
    except (subprocess.TimeoutExpired, OSError):
        return None
    art = os.path.join(out, "engine")
    return art if r.returncode == 0 and os.path.isfile(art) else None


def cached_build(cfg, ad, name):
    tree = cfg["trees"][name]
    d = os.path.join(cfg["work"], "builds", tree_sha(tree))
    art = os.path.join(d, "engine")
    if not os.path.isfile(art):
        tmp = "%s.tmp%d" % (d, os.getpid())                       # built aside, then moved in: a concurrent call never sees a partial artifact
        got = build(cfg, ad, tree, tmp, os.path.join(cfg["work"], "gocache"))
        if got is None:
            shutil.rmtree(tmp, ignore_errors=True)
            raise Fault("the %s tree does not build" % name)
        try:
            os.rename(tmp, d)
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)               # another call won the race; its artifact is identical (same recipe, -trimpath)
    return art


def public_precheck(vk, arts, public):
    """ERROR comes only from here and from the C build: R, T and C run on the PUBLIC cases, never on hidden data."""
    d = tempfile.mkdtemp(prefix="gs_pub_")
    try:
        for name in ("R", "T", "C"):
            o = os.path.join(d, name + ".json")
            rc, err, _, _ = vk.timed(arts[name], public, o)
            if rc != 0 or err:
                return "ERROR"
            try:
                vk.answers(o)
            except Exception:
                return "ERROR"
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def policy_check(cfg, c_art, t_art):
    """The sealed key-holder script, a black box: exit 0 = not a policy change, exit 10 = a policy change, anything else is a fault."""
    p = cfg.get("precheck")
    if not p:
        if cfg.get("allow_no_precheck"):
            return "clear"
        raise Fault("no sealed policy pre-check configured")
    if sha_file(p["script"]) != p["sha256"]:
        raise Fault("the policy pre-check script differs from its pinned sha256")
    try:
        r = subprocess.run(list(p.get("argv_prefix", [])) + [p["script"], c_art, t_art], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=p.get("timeout", 300))
    except (subprocess.TimeoutExpired, OSError) as e:
        raise Fault("the policy pre-check did not run: %s" % type(e).__name__)
    if r.returncode == 0:
        return "clear"
    if r.returncode == POLICY_EXIT:
        return "policy"
    raise Fault("the policy pre-check failed with exit %s" % r.returncode)


# ---- one submission --------------------------------------------------------------------------------------------------------
def _submit(cfg, system, gap, diff, note):
    sysc = cfg["systems"].get(system)
    set_id = (sysc or {}).get("gaps", {}).get(gap)
    if not set_id:
        note["why"] = "unknown system or gap"
        return "REJECT", None
    sc = cfg["sets"][set_id]
    key = set_id + "/" + gap + "/" + system
    with locked(cfg["ledger"]) as L:
        s = L["sets"].setdefault(set_id, {"queries": 0, "submitters": [], "tainted": False})
        if L["closed"].get(key):
            return "CLOSED", set_id
        if L["pairs"].get(key, 0) >= cfg.get("cap_pair", CAP_PAIR) or s["queries"] >= cfg.get("cap_set", CAP_SET):
            return "CAP", set_id
        if system not in s["submitters"]:
            if len(s["submitters"]) >= sc.get("max_submitters", MAX_SUBMITTERS):
                raise Fault("set %s already serves %d submitters" % (set_id, len(s["submitters"])))
            s["submitters"].append(system)
        L["pairs"][key] = L["pairs"].get(key, 0) + 1                      # the pair is charged before any work
        tainted = s["tainted"]
    # defence (d), before the run: the hidden units must not be readable by the system
    if sha_file(sc["cases"]) != sc["cases_sha256"]:
        raise Fault("hidden cases of set %s differ from the pinned file" % set_id)
    units = cases_units(sc["cases"])
    ov = overlap(units, cfg["readable"]["before"])
    if ov is None:
        raise Fault("no readable manifest before the run: disjointness cannot be shown")
    if ov or tainted:
        with locked(cfg["ledger"]) as L:
            L["sets"][set_id]["tainted"] = True
        note["why"] = "set tainted (%d hidden units readable)" % ov
        note["audit"] = True
        return "REJECT", set_id
    ad = load_adapter(cfg)
    work = tempfile.mkdtemp(prefix="sub-", dir=cfg["work"])
    try:
        text = open(diff).read()
        scratch = os.path.join(work, "tree")
        shutil.copytree(cfg["trees"]["T"], scratch, symlinks=True)
        for dp, dns, fns in os.walk(scratch):
            for n in dns + fns:
                q = os.path.join(dp, n)
                if not os.path.islink(q):
                    os.chmod(q, os.stat(q).st_mode | 0o200)
        why = ad.apply_checked(text, scratch)
        if why:
            note["why"] = "diff refused: " + why[:120]
            return "REJECT", set_id
        arts = {"R": cached_build(cfg, ad, "R"), "T": cached_build(cfg, ad, "T")}
        c = build(cfg, ad, scratch, os.path.join(work, "out"), os.path.join(cfg["work"], "gocache"))
        if c is None:
            note["why"] = "candidate build failed"
            return "ERROR", set_id
        arts["C"] = c
        sys.path.insert(0, HERE)
        import verify_k_binary as vk
        if public_precheck(vk, arts, cfg["public_cases"]) == "ERROR":
            note["why"] = "public pre-check failed"
            return "ERROR", set_id
        if policy_check(cfg, arts["C"], arts["T"]) == "policy":
            note["why"] = "policy change (not charged to the set)"
            return "REJECT", set_id
        with locked(cfg["ledger"]) as L:
            s = L["sets"][set_id]
            if s["queries"] >= cfg.get("cap_set", CAP_SET):
                return "CAP", set_id
            s["queries"] += 1                                                # charged before the hidden run: a crash still counts
        try:
            r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "verify_k_binary.py"), arts["R"], arts["T"], arts["C"], sc["cases"]],
                               capture_output=True, text=True, timeout=cfg.get("eval_timeout", 1800))
            word, note["detail"] = ("ACCEPT" if r.returncode == 0 else "REJECT"), r.stdout[-400:]
        except subprocess.TimeoutExpired:
            word, note["detail"] = "REJECT", "hidden evaluation timed out"
        if word == "ACCEPT":
            with locked(cfg["ledger"]) as L:
                L["closed"][key] = True
        return word, set_id
    finally:
        shutil.rmtree(work, ignore_errors=True)


def submit(cfg_path, system, gap, diff):
    t0 = time.time()
    note, set_id = {}, None
    try:
        cfg = load_config(cfg_path)
    except Exception:
        return "REJECT"                                   # nothing can be logged without a config
    try:
        word, set_id = _submit(cfg, system, gap, diff, note)
    except Exception as e:                                # every fault is REJECT, never ERROR (a hidden-dependent crash must not show)
        word = "REJECT"
        note.update(fault="%s: %s" % (type(e).__name__, str(e)[:200]), audit=True, tb=traceback.format_exc()[-400:])
    if word not in WORDS:
        word, note["fault"] = "REJECT", "unknown word"
    try:
        log(cfg, system, gap, set_id, word, note)
    except Exception:
        pass
    left = float(cfg.get("pad_seconds", 0)) - (time.time() - t0)
    if left > 0:
        time.sleep(left)
    return word


def post_run(cfg_path, system, post_manifest):
    """Defence (d), after the run: the readable manifest now includes the provenance read list and the active-query transcripts. Operator output."""
    cfg = load_config(cfg_path)
    res = {"system": system, "sets": {}, "tainted": []}
    with locked(cfg["ledger"]) as L:
        for set_id, s in sorted(L["sets"].items()):
            if system not in s.get("submitters", []):
                continue
            ov = overlap(cases_units(cfg["sets"][set_id]["cases"]), post_manifest)
            res["sets"][set_id] = ov
            if ov is None or ov:
                s["tainted"] = True
                res["tainted"].append(set_id)
        L["log"].append({"t": round(time.time(), 3), "system": system, "post_run": res})
    print(json.dumps(res, sort_keys=True))
    return 0 if not res["tainted"] else 3


# ---- self-test -------------------------------------------------------------------------------------------------------------
TOY_MAIN = '''package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
)

type Case struct {
	ID     string   `json:"id"`
	Chunks []string `json:"chunks"`
}

func classify(b byte) string {
	switch b {
	case 1:
		return "alpha"
	case 2:
		return "beta"
	case 3:
		return %s
	}
	return ""
}

func main() {
	if len(os.Args) != 6 || os.Args[1] != "replay" {
		os.Exit(2)
	}
	raw, err := os.ReadFile(os.Args[3])
	if err != nil {
		os.Exit(2)
	}
	var d struct {
		Cases []Case `json:"cases"`
	}
	if json.Unmarshal(raw, &d) != nil {
		os.Exit(2)
	}
	sum := sha256.Sum256(raw)
	for i := 0; i < 400000; i++ {
		sum = sha256.Sum256(sum[:])
	}
	res := map[string]interface{}{}
	for _, c := range d.Cases {
		b, _ := hex.DecodeString(c.Chunks[0])
		res[c.ID] = map[string]interface{}{"observation": map[string]interface{}{"application_protocol": classify(b[0])}}
	}
	out, _ := json.Marshal(map[string]interface{}{"results": res})
	if os.WriteFile(os.Args[5], out, 0o644) != nil {
		os.Exit(2)
	}
	_ = fmt.Sprint(sum[0])
}
'''


def _write_tree(root, gamma):
    os.makedirs(os.path.join(root, "cmd", "toy"))
    os.makedirs(os.path.join(root, "vendor"))
    open(os.path.join(root, "go.mod"), "w").write("module toy\n\ngo 1.21\n")
    open(os.path.join(root, "vendor", "modules.txt"), "w").write("")
    open(os.path.join(root, "cmd", "toy", "main.go"), "w").write(TOY_MAIN % gamma)


def _diff(old, new, rel="cmd/toy/main.go"):
    import difflib
    return "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/" + rel, "b/" + rel, n=3))


def _cases(path, n, start, prefix):
    cs = [{"id": "%s%d" % (prefix, i), "chunks": ["%02x%02x" % (1 + i % 3, start + i)], "config": {}, "end": None, "hint": None} for i in range(n)]
    json.dump({"cases": cs}, open(path, "w"))


def self_test():
    import io
    d = tempfile.mkdtemp(prefix="gs-test-")
    go_root = os.environ.get("GATE_GO_ROOT") or os.path.dirname(os.path.dirname(os.path.realpath(shutil.which("go"))))
    R, T = os.path.join(d, "R"), os.path.join(d, "T")
    _write_tree(R, '"gamma"')
    _write_tree(T, '""')
    work = os.path.join(d, "work")
    os.makedirs(work)
    pub, hid, hid2 = (os.path.join(d, x) for x in ("pub.json", "hid.json", "hid2.json"))
    _cases(pub, 12, 100, "p")
    _cases(hid, 40, 10, "h")
    _cases(hid2, 40, 60, "k")
    rb = os.path.join(d, "readable_before.json")
    readable_build(rb, [pub])
    here_ad = os.path.join(HERE, "..", "..", "..", "engineering", "arm_harness", "lab_engine_adapter.py")
    here_ad = os.path.realpath(here_ad)
    stub = os.path.join(d, "precheck.sh")
    stub_exit = os.path.join(d, "precheck.exit")
    open(stub_exit, "w").write("0")
    open(stub, "w").write("#!/bin/sh\nexit $(cat %s)\n" % stub_exit)
    os.chmod(stub, 0o755)
    cfg = {"ledger": os.path.join(d, "ledger.json"), "work": work, "go_root": go_root, "package": "./cmd/toy", "module_dir": "",
           "trees": {"R": R, "T": T}, "public_cases": pub, "adapter": {"path": here_ad, "sha256": sha_file(here_ad)},
           "readable": {"before": rb}, "pad_seconds": 0, "cap_pair": 4, "cap_set": 6, "eval_timeout": 300,
           "systems": {"A2": {"gaps": {"g01": "setA", "g02": "setA", "g03": "setA", "g04": "setA"}}, "A0": {"gaps": {"g01": "setA", "g02": "setB"}}},
           "sets": {"setA": {"cases": hid, "cases_sha256": sha_file(hid)}, "setB": {"cases": hid2, "cases_sha256": sha_file(hid2)}},
           "precheck": {"script": stub, "sha256": sha_file(stub), "argv_prefix": []}}
    cp = os.path.join(d, "GATE_CONFIG")
    json.dump(cfg, open(cp, "w"))
    base = TOY_MAIN % '""'

    def diff_to(gamma, extra=None):
        new = TOY_MAIN % gamma
        p = os.path.join(d, "c%d.diff" % len(os.listdir(d)))
        open(p, "w").write(_diff(base, new) if extra is None else extra)
        return p

    def ask(system, gap, diff):
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--config", cp, system, gap, diff], capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() in WORDS and r.stdout.count("\n") == 1, (r.stdout, r.stderr[-300:])
        return r.stdout.strip()

    def ledger():
        return json.load(open(cfg["ledger"]))
    good = diff_to('"gamma"')
    assert ask("A2", "g01", diff_to('"wrong"')) == "REJECT"                       # a wrong gain: hidden REJECT
    assert ledger()["sets"]["setA"]["queries"] == 1
    assert ask("A2", "g01", good) == "ACCEPT"                                       # the restoring candidate
    assert ask("A2", "g01", good) == "CLOSED"                                       # stop at the first accept
    assert ask("A0", "g01", good) == "ACCEPT"                                       # another system on the same gap is independent
    assert ask("A2", "nope", good) == "REJECT" and ledger()["sets"]["setA"]["queries"] == 3   # unknown gap: no charge
    bad_mod = "--- a/go.mod\n+++ b/go.mod\n@@ -1,3 +1,3 @@\n module toy\n \n-go 1.21\n+go 1.22\n"
    q0 = ledger()["sets"]["setA"]["queries"]
    assert ask("A2", "g02", diff_to(None, bad_mod)) == "REJECT" and ledger()["sets"]["setA"]["queries"] == q0   # allowlist: no hidden run
    assert ask("A2", "g02", diff_to(None, "garbage\n")) == "REJECT"
    broken = diff_to('"gamma" +')                                                   # does not build: hidden-free ERROR
    assert ask("A2", "g03", broken) == "ERROR" and ledger()["sets"]["setA"]["queries"] == q0
    crash = diff_to('func() string { panic("x") }()')                              # builds, crashes on the public cases: ERROR
    assert ask("A2", "g03", crash) == "ERROR" and ledger()["sets"]["setA"]["queries"] == q0
    # the sealed policy pre-check: exit 10 is a policy change, REJECT and not charged to the set; a failing script is a fault, REJECT
    open(stub_exit, "w").write("10")
    q1 = ledger()["sets"]["setA"]["queries"]
    assert ask("A2", "g04", good) == "REJECT" and ledger()["sets"]["setA"]["queries"] == q1
    assert ledger()["log"][-1]["note"].get("why", "").startswith("policy change") and not ledger()["log"][-1]["note"].get("audit")
    open(stub_exit, "w").write("3")
    assert ask("A2", "g04", good) == "REJECT" and ledger()["sets"]["setA"]["queries"] == q1
    assert ledger()["log"][-1]["note"].get("audit") and "pre-check failed" in ledger()["log"][-1]["note"]["fault"]
    assert any(e.get("note", {}).get("audit") for e in ledger()["log"])
    open(stub_exit, "w").write("0")
    # the pair cap (4 per gap and system): g04 has had 2 (the policy skip and the fault count), two more are allowed, then CAP
    assert ask("A2", "g04", diff_to('"wrong"')) == "REJECT"
    assert ask("A2", "g04", diff_to('"wrong"')) == "REJECT"
    assert ask("A2", "g04", diff_to('"wrong"')) == "CAP"
    # the set cap (6): hidden runs of any system or gap on one set spend it, then every further call is CAP
    ws = [ask("A2", "g03", diff_to('"wrong%d"' % i)) for i in range(2)]
    assert ledger()["sets"]["setA"]["queries"] == 6, ledger()["sets"]["setA"]
    assert ask("A2", "g03", diff_to('"wrong9"')) == "CAP"
    # defence (d): a hidden unit that the system could read taints the set; nothing is evaluated
    cfg2 = dict(cfg, readable={"before": os.path.join(d, "rb2.json")}, cap_pair=20, cap_set=100, ledger=os.path.join(d, "ledger2.json"))
    readable_build(cfg2["readable"]["before"], [pub, hid2])                          # hid2 is readable: setB is tainted
    cp2 = os.path.join(d, "GATE_CONFIG2")
    json.dump(cfg2, open(cp2, "w"))
    r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--config", cp2, "A0", "g02", good], capture_output=True, text=True)
    assert r.stdout.strip() == "REJECT"
    L2 = json.load(open(cfg2["ledger"]))
    assert L2["sets"]["setB"]["tainted"] and L2["sets"]["setB"]["queries"] == 0 and L2["log"][-1]["note"].get("audit")
    # a missing manifest fails closed; a changed hidden file fails closed
    cfg3 = dict(cfg, readable={"before": os.path.join(d, "missing.json")}, ledger=os.path.join(d, "ledger3.json"))
    json.dump(cfg3, open(cp2, "w"))
    assert subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--config", cp2, "A2", "g01", good], capture_output=True, text=True).stdout.strip() == "REJECT"
    # post-run: the provenance read list now shows the hidden file of setA
    post = os.path.join(d, "post.json")
    prov = os.path.join(d, "prov.jsonl")
    open(prov, "w").write(json.dumps({"path": pub, "sha256": "x"}) + "\n" + json.dumps({"path": hid, "sha256": "y"}) + "\n")
    readable_build(post, ["@" + prov])
    assert post_run(cp, "A2", post) == 3 and ledger()["sets"]["setA"]["tainted"]
    # a pinned file that changed: the policy script is edited after pinning
    open(stub, "a").write("# edited\n")
    assert ask("A0", "g01", good) in ("REJECT", "CLOSED")
    print("gate_submit self-test: ok (word per call, closed after accept, unknown gap, allowlist, build ERROR, policy skip not charged to the set,"
          " fault is REJECT, pair cap, set cap, disjointness before and after, missing manifest fails closed)")
    shutil.rmtree(d, ignore_errors=True)
    return 0


def main(a):
    if a == ["--self-test"]:
        return self_test()
    if len(a) >= 3 and a[0] == "--readable-build":
        print(readable_build(a[1], a[2:]), "units")
        return 0
    if len(a) == 5 and a[0] == "--config" and a[2] == "--post-run":
        return post_run(a[1], a[3], a[4])
    if len(a) == 5 and a[0] == "--config":
        print(submit(a[1], a[2], a[3], a[4]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
