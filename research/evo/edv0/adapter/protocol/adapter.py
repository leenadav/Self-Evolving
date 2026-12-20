"""ProtocolAdapter: the protocol-detection side of EDv0 (INTERFACE.md §2). Python 3.9, standard library only, no LLM, no network.

It wraps the isolated detector clone (clone.py), the hermetic build (build.py), the replay observer (observe.py), the perf probe (perf.py),
introspection (introspect.py) and the M1 and M2 pipelines of research/engineering (run unchanged, as subprocesses, through an
interface/1 manifest whose executor is `observe.py exec <artifact> {input}` and whose `rebuild` entry is `build.py`).

Work directory layout (all under `workdir`): stage/ (staged inputs, M1 index and labels, private family map), cache/ (Go build cache),
builds/<tree_id>/ (the build of each clone state), cand/<n>/ (candidate builds), m1/ and m2/ (pipeline runs), obs/ (projections by
artifact sha256)."""
import difflib
import hashlib
import inspect
import json
import math
import os
import shutil
import subprocess
import sys
import time

from adapter.protocol import build as B
from adapter.protocol import clone as CL
from adapter.protocol import corpus as CO
from adapter.protocol import families as F
from adapter.protocol import frames as FR
from adapter.protocol import introspect as IN
from adapter.protocol import observe as OB
from adapter.protocol import perf as PF

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINEERING = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "engineering"))
M1 = os.path.join(ENGINEERING, "m1_pipeline", "m1.py")
M2 = os.path.join(ENGINEERING, "m2_pipeline", "m2.py")
VERDICTS = ("VALID", "INVALID", "UNKNOWN")
SOURCE_ROOT = "go/internal"  # what M1 scans and M2 edits: the detector's own code (no tools/, migration/ or cmd/ Python and fixtures)
MAX_WITNESSES = 20


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def length_record(payloads):
    """Acquired traffic_field knowledge from the gap's own inputs: their distinct first-payload lengths (all of them when there
    are at most 4, else the minimum and the maximum). A bound that rejects exactly these inputs needs one of them. Written
    after the ko-lifx dev failure (circular for ko-lifx, n=1); scope in e2e1_prereg/NOTE_LENGTH_KNOWLEDGE_RULE.md."""
    ls = sorted({len(p) for p in payloads if p})
    if not ls:
        return None
    vals = ls if len(ls) <= 4 else [ls[0], ls[-1]]
    return {"kind": "traffic_field", "provenance": "acquired", "source": "traffic: the gap's own inputs",
            "payload": {"field": "first_payload_length", "values": vals, "source": "the gap's own inputs"}}


BYTE_OFFSETS, BYTE_MAX_DISTINCT = 16, 8


def byte_values_record(payloads):
    """Acquired traffic knowledge from the gap's own inputs (PI 22:29Z, shared; from the loop lane's patch be7bb1e9): for each offset
    k < 16, the distinct values of byte k across their first payloads (all of them when there are at most 8, else min and max).
    Code-independent, so the record and the knowledge-list hash are the same for every arm. Kept per offset (no flat "values"),
    so it never enters the shared value list; the shared value-set extension uses offset k only for an operand that indexes [k].
    Written after the ko-tacacs dev failure (post-hoc, n=1)."""
    by = {}
    for k in range(BYTE_OFFSETS):
        vs = sorted({p[k] for p in payloads if p and len(p) > k})
        if vs:
            by[str(k)] = vs if len(vs) <= BYTE_MAX_DISTINCT else [vs[0], vs[-1]]
    if not by:
        return None
    return {"kind": "byte_values", "provenance": "acquired", "source": "traffic: the gap's own inputs",
            "payload": {"field": "first_payload_byte", "by_offset": by, "source": "the gap's own inputs"}}


def e2e1_kwargs(protocols_md):
    """The ProtocolAdapter keyword arguments of the E2E-1 setting (PI and CF, 30 Nov), for SYSTEM and every baseline arm alike, so
    they cannot drift: go/ only, replay-only local verify (the go test runs at the gate), the supplied PROTOCOLS.md. m1_arm is the
    caller's (it follows the arm's labels condition); everything else stays at the adapter's defaults."""
    if not protocols_md:
        raise ValueError("E2E-1 needs the supplied PROTOCOLS.md path (the same file for every arm)")
    return {"go_only": True, "local_go_test": "off", "protocols_md": protocols_md}


def _knowledge_error(e):
    return {"kind": "knowledge_error", "provenance": "acquired", "source": "traffic: the gap's own inputs",
            "payload": {"rules": ["first_payload_length", "first_payload_byte"], "error": "%s: %s" % (type(e).__name__, str(e)[:200])}}


def knowledge_sha256(records):
    """Hash of one gap's acquire() knowledge list, order kept (the CF's equal-hash check across arms): sha256 of
    core.store.canonical(list), the value the EDv0 driver logs as knowledge_hash."""
    from core import store as ST
    return hashlib.sha256(ST.canonical(records).encode("utf-8")).hexdigest()


def _entropy_ratio(b):
    b = b[:256]
    if len(b) < 32:
        return 0.0
    counts = {}
    for x in b:
        counts[x] = counts.get(x, 0) + 1
    h = -sum(c / len(b) * math.log2(c / len(b)) for c in counts.values())
    return h / math.log2(min(len(b), 256))


def _outcome(projection):
    """A projection or label in projection form -> {outcome, family?}."""
    head = projection.split(";", 1)[0].strip()
    if head.startswith("!"):
        st, _, detail = head[1:].partition(" ")
        d = {"outcome": st}
        if detail:
            d["detail"] = detail
        return d
    st, _, fam = head.partition(" ")
    d = {"outcome": st}
    if "+" in fam:
        d["family"], d["server_family"] = fam.split("+", 1)
    elif fam:
        d["family"] = fam
    return d


_NO_MATCH = (None, "", "none", "no_match", "unknown")


def _signal_flags(res):
    """FIXED_RULES_ADDENDUM1 (a)/(c1)/(c2) for one raw replay result (None = no result); see ProtocolAdapter.signal_flags."""
    if isinstance(res, dict) and res.get("unresolved"):
        return {"u"}            # past the isolation cap: unknown, neither (a) nor clean
    if not isinstance(res, dict) or res.get("error") or res.get("timeout"):
        return {"a"}
    out = set()
    for r in res.get("records") or []:
        st = r.get("engine_status")
        c, s = r.get("client_protocol") or "", r.get("server_protocol") or ""
        if (st == "identified" and not c and not s) or (st in _NO_MATCH and (c or s)):
            out.add("c1")
        if st == "identified" and (r.get("reasons") or []):
            out.add("c2")
    return out


SIGNAL_RULES = "FIXED_RULES_ADDENDUM1 5417fbca"
SIGNAL_ISOLATION_CAP_S = 900   # CF 11 Dec, fixed before any count: total wall for one-input isolation replays per artifact


def _signal_replay(artifact, cases, timeout, cap_s=SIGNAL_ISOLATION_CAP_S):
    """{case id: raw result}, the number of one-input isolation replays, and the ids left UNRESOLVED. A chunk that times out or
    has any failing case is replayed one case at a time (60 s each); a case that still times out gets {"timeout": True}. Once
    the isolation replays of this call have used cap_s seconds of wall time, every case not yet isolated is UNRESOLVED
    ({"unresolved": True}): it counts as neither (a) nor clean, so the (a) count is then a lower bound."""
    raw, iso, unresolved, spent = {}, 0, [], 0.0
    for i in range(0, len(cases), OB.CHUNK):
        chunk = cases[i:i + OB.CHUNK]
        try:
            got = OB.run_cases(artifact, chunk, timeout=timeout)
        except subprocess.TimeoutExpired:
            got = {}
        if all(c["id"] in got and not (got[c["id"]] or {}).get("error") for c in chunk):
            raw.update(got)
            continue
        for c in chunk:
            if spent >= cap_s:
                raw[c["id"]] = {"unresolved": True}
                unresolved.append(c["id"])
                continue
            iso += 1
            t0 = time.time()
            try:
                raw[c["id"]] = OB.run_cases(artifact, [c], timeout=60).get(c["id"])
            except subprocess.TimeoutExpired:
                raw[c["id"]] = {"timeout": True}
            spent += time.time() - t0
    return raw, iso, unresolved


def _signal_reader_version():
    """sha256[:8] of this reader's own code (flags + replay) and the constants it uses (_NO_MATCH, the isolation cap), so a cached
    signals file from another definition is never reused."""
    return hashlib.sha256((inspect.getsource(_signal_flags) + inspect.getsource(_signal_replay) + repr(_NO_MATCH)
                           + repr(SIGNAL_ISOLATION_CAP_S)).encode()).hexdigest()[:8]


class ReadAudit(object):
    """C4 (KH Q-a condition 2): the paths the Python runtime reports opened (audit events "open", "os.listdir", "os.scandir") while
    the block runs, observed by an audit hook rather than claimed by the code that reads. One process-wide hook is installed once;
    it records only while a ReadAudit is active. Subprocesses' own opens are not seen (none run inside the structure step). Paths are
    compared as realpaths; .py/.pyc/.so opens are classed as code (the learner cannot change adapter code; check_setup's freeze record
    states this scope as READ_AUDIT_SCOPE)."""
    _installed, _active = False, []

    def __enter__(self):
        if not ReadAudit._installed:
            sys.addaudithook(ReadAudit._hook)
            ReadAudit._installed = True
        self.paths = set()
        ReadAudit._active.append(self)
        return self

    def __exit__(self, *exc):
        ReadAudit._active.remove(self)
        return False

    @staticmethod
    def _hook(event, args):
        if not ReadAudit._active or event not in ("open", "os.listdir", "os.scandir") or not args:
            return
        p = args[0]
        if isinstance(p, (bytes, os.PathLike)):
            p = os.fsdecode(p)
        if isinstance(p, str):
            for a in ReadAudit._active:
                a.paths.add(os.path.realpath(p))   # realpath: a symlink into or out of stage/ is judged by its target


CODE_SUFFIXES = (".py", ".pyc", ".so")   # module files opened by an import inside the step: code, listed apart, never data


def classify_reads(paths, stage_dir):
    """(stage, code, outside): paths under stage_dir, module files, and everything else (a staged structure step refuses any)."""
    real = os.path.realpath(stage_dir)
    root = real + os.sep
    stage = sorted(os.path.relpath(p, real) for p in paths if p.startswith(root))
    rest = [p for p in paths if not p.startswith(root)]
    return stage, sorted(p for p in rest if p.endswith(CODE_SUFFIXES)), sorted(p for p in rest if not p.endswith(CODE_SUFFIXES))


def labelled_rows_sha(rows):
    """C4 (CF 15 Dec): sha256 of the sorted "transport:message hex:label" lines of the rows STRUCT-0 read, labels as staged. check_setup
    recomputes it on the checker side from the pinned traffic file with its own copy of this formula."""
    from structure import struct0 as SX
    return hashlib.sha256("\n".join(sorted("%s:%s:%s" % (r["transport"], SX.message(r).hex(), r["label"]) for r in rows)).encode()).hexdigest()


def _stage_failure(iid, proj):
    """Why the replay stage failed for this input (a crash, or no result at all), else None. "!input" (bytes that cannot form a
    session) is failed traffic, not a stage failure."""
    if iid not in proj:
        return "no replay result for this input"
    if proj[iid] == "!error":
        return "detector replay crashed or returned no results"
    return None


def _encryption_name(result):
    recs = (result or {}).get("records") or [] if isinstance(result, dict) else []
    e = recs[0].get("encryption") if recs else None
    if isinstance(e, dict):
        e = e.get("protocol") or "unnamed"
    return str(e) if e else None


def _encryption_indicator(ids, enc):
    """Acquired basis for "encrypted": the detector's own encryption layer on more than half of the gap's inputs. Never entropy."""
    names = [enc.get(i) for i in ids if enc.get(i)]
    if not ids or len(names) * 2 <= len(ids):
        return None
    top = max(sorted(set(names)), key=names.count)
    return "detector encryption layer %s on %d of %d gap inputs (acquired: replay of the current build)" % (top, names.count(top), len(ids))


def _reroot(diff):
    """An M2 diff (paths relative to SOURCE_ROOT) as a diff against the clone root."""
    out = []
    for line in diff.splitlines(True):
        for pre in ("--- a/", "+++ b/"):
            if line.startswith(pre):
                line = pre + SOURCE_ROOT + "/" + line[len(pre):]
                break
        else:
            for pre in ("--- ", "+++ "):
                if line.startswith(pre) and not line.startswith(pre + "/dev/null") and not line[len(pre):].startswith(("a/", "b/")):
                    line = pre + SOURCE_ROOT + "/" + line[len(pre):]
                    break
        out.append(line)
    return "".join(out)


STRUCTURE_REFUSED_UID = 62200   # research/evo/gate/supervisor.py LEARNER_UID (a test asserts they are equal)


class ProtocolAdapter(object):
    def __init__(self, clone_dir, workdir, traffic, m1_arm="R-label", m2_max_candidates=200, perf_sample=600, go_packages=("./internal/...",),
                 m1_vocab="exact", go_only=False, local_go_test="full", go_test_subset=None, protocols_md=None, replay_options=False,
                 infer_structure=False, structure_transforms=False, structure_source="devset1", structure_js=False,
                 structure_traffic_pin=None, go_test_baseline=None, go_test_baseline_sha256=None):
        if structure_js and not (infer_structure and structure_transforms):
            raise ValueError("structure_js needs structure_transforms")
        if infer_structure and structure_source != "staged" and os.getuid() == STRUCTURE_REFUSED_UID:
            # KH on #493 condition 1: dev set 1 is never read in the learner namespace. Lifted for "staged" only (KH Q-a, 15 Dec): it
            # reads the run's own staged dev rows, audited per gap (structure_read reads) and re-checked by check_setup (C4)
            raise ValueError("infer_structure refused: uid %d is the isolated gate's learner uid (counted runs must not read "
                             "project-folder dev traffic; only structure_source 'staged' is allowed there)" % STRUCTURE_REFUSED_UID)
        # go_only: read nothing of the clone outside go/ (perf on dev-flow workloads only; PROTOCOLS.md only from protocols_md).
        # protocols_md: the supplied PROTOCOLS.md (a path); default the clone's own copy, none under go_only.
        # local_go_test: "full" (go test of the whole clone), "subset" (go_test_subset, a derive_go_subset.py file derived on the
        # learner's own tree, run on go/ alone) or "off" (replay only: a replay pass is labelled "replay-pass, test pending", verdict
        # UNKNOWN, never VALID; the go test runs at the gate). E2E-1 (PI and CF, 30 Nov): go_only=True, local_go_test="off".
        if local_go_test not in ("full", "subset", "off"):
            raise ValueError("local_go_test must be full, subset or off")
        if (local_go_test == "subset") != bool(go_test_subset):
            raise ValueError("local_go_test='subset' needs go_test_subset, and only then")
        if go_only and local_go_test == "full":
            raise ValueError("go_only with local_go_test='full' would read migration/ through the Go tests; use 'off' or 'subset'")
        self.go_only, self.local_go_test = go_only, local_go_test
        self.go_subset = B.load_subset(go_test_subset) if go_test_subset else None
        # go_test_baseline (dev-only, default off; PI + CF 19 Dec): judge the local go test relative to the failing set recorded on
        # THIS removal tree before any rule is checked (build.make_baseline / go_baseline.py). Set only when on, so an off adapter
        # has no attribute, run_meta no key and the go test runs as before.
        if go_test_baseline is not None:
            if local_go_test != "full":
                raise ValueError("go_test_baseline judges the full local go test; it needs local_go_test='full'")
            doc = B.load_baseline(go_test_baseline, go_test_baseline_sha256)
            if doc["tree_id"] != CL.tree_id(clone_dir):
                raise ValueError("go_test_baseline %s was recorded on tree %s, not on this clone (%s): one baseline per removal tree"
                                 % (go_test_baseline, doc["tree_id"][:12], CL.tree_id(clone_dir)[:12]))
            if tuple(doc["packages"]) != tuple(go_packages):
                raise ValueError("go_test_baseline packages %s differ from the adapter's %s" % (doc["packages"], list(go_packages)))
            self.go_baseline = doc
        elif go_test_baseline_sha256 is not None:
            raise ValueError("go_test_baseline_sha256 needs go_test_baseline")
        self.protocols_md = os.path.abspath(protocols_md) if protocols_md else (None if go_only else os.path.join(os.path.abspath(clone_dir), "PROTOCOLS.md"))
        self.clone_dir, self.workdir = os.path.abspath(clone_dir), os.path.abspath(workdir)
        self.traffic = [os.path.abspath(t) for t in traffic]
        self.m1_vocab = m1_vocab  # "exact" (default, m1_exact.py) or "modal" (the frozen M1 as is)
        self.m1_arm, self.m2_max_candidates, self.perf_sample, self.go_packages = m1_arm, m2_max_candidates, perf_sample, tuple(go_packages)
        for d in ("cache", "builds", "cand", "m1", "m2", "obs"):
            os.makedirs(os.path.join(self.workdir, d), exist_ok=True)
        self.stage_dir = os.path.join(self.workdir, "stage")
        self.meta = self._stage()
        self.by_id = dict((m["input_id"], m) for m in self.meta)
        # replay_options (OBS-1 step B, dev-only opt-in): inputs staged from frozen config/hint parity cases replay with their session
        # options (tcp_hint/udp_hint, fingerprints, ...). Without the flag such traffic is refused, so it cannot enter silently.
        opt = dict((m["input_id"], m["replay_options"]) for m in self.meta if m.get("replay_options"))
        if opt and not replay_options:
            raise ValueError("traffic carries replay_options (config/hint cases) but the adapter's replay_options flag is off")
        self.option_inputs = sorted(opt)
        # STRUCT-0 stage 2 (DESIGN_STRUCT0.md section 14; dev-only, default OFF). Off: nothing below runs, acquire is the class
        # method unchanged (its source is part of acquire_rules_sha256), run_meta gains no key. On: acquire is wrapped per instance.
        self.infer_structure, self.structure_transforms = bool(infer_structure), bool(structure_transforms)
        if self.structure_transforms and not self.infer_structure:
            raise ValueError("structure_transforms needs infer_structure")
        if structure_js:   # dev-only opt-in; set only when on, so an off adapter has no attribute and run_meta no key
            self.structure_js = True
        if self.infer_structure:
            self.acquire = self._acquire_with_structure
            self.structure_log = {}
        # structure_source (PI 15 Dec): "devset1" = dev set 1 + the burned target list (unchanged); "staged" = this run's own
        # staged dev rows and their supplied labels (e.g. token-labelled --traffic), no burned-list check. Set only when not default.
        if structure_source not in ("devset1", "staged"):
            raise ValueError("structure_source %r not in ('devset1', 'staged')" % (structure_source,))
        if structure_source != "devset1":
            if not self.infer_structure:
                raise ValueError("structure_source 'staged' needs infer_structure")
            self.structure_source = structure_source
        # FREEZE-ALLOW-1 (red-team RT-2 P2(d), KH 15 Dec): {"path", "sha256"} from the freeze record pins the ONE traffic file any
        # STRUCT-0 load_rows in this process may read (struct0.pin_traffic: immovable, sha checked on the bytes read). check_setup
        # must compare run_meta's pinned_traffic with the freeze record in a counted run (follow-up on #507). Default None: unchanged.
        self.structure_traffic_pin = None
        if structure_traffic_pin is not None:
            self.pin_structure_traffic(structure_traffic_pin)
        FR.REPLAY_OPTIONS.update(opt)
        self.built = {}       # artifact path -> {"diff", "parent_tree", "artifact_sha256"}
        self.report = None    # last m1 report (site paths also given relative to the clone root)
        self.m1_raw = None    # the same report exactly as M1 wrote it (M2 reads this one)
        self.m2_spaces = {}   # gap_id -> [candidate dicts]
        self.knowledge_hashes = {}  # gap_id -> knowledge_sha256 of acquire(gap)'s list (run_meta)
        self.label_drops = {}  # gap_id -> n_samples, where acquire() left out the supplied label record (m1_arm R-none)
        self.m2_knowledge = {}
        self.costs = []       # [{"stage", "cpu_s", "wall_s"}]

    # ---- staging and bookkeeping ----
    def _stage(self):
        key = _sha(json.dumps(self.traffic).encode())
        stamp = os.path.join(self.stage_dir, "traffic.json")
        if os.path.exists(stamp):
            with open(stamp) as f:
                if json.load(f).get("key") == key:
                    return CO.load_meta(self.stage_dir)
            shutil.rmtree(self.stage_dir)

        def items():
            for t in self.traffic:
                for it in CO.items_for(t):
                    yield it
        rows = CO.stage(items(), self.stage_dir)
        with open(stamp, "w") as f:
            json.dump({"key": key, "traffic": self.traffic, "inputs": len(rows)}, f)
        return rows

    def _input_bytes(self, iid):
        with open(os.path.join(self.stage_dir, "inputs", iid + ".bin"), "rb") as f:
            return f.read()

    def _timed(self, stage, fn, *a, **kw):
        import resource
        r0, s0, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), resource.getrusage(resource.RUSAGE_SELF), time.time()
        try:
            return fn(*a, **kw)
        finally:
            r1, s1 = resource.getrusage(resource.RUSAGE_CHILDREN), resource.getrusage(resource.RUSAGE_SELF)
            cpu = (r1.ru_utime + r1.ru_stime - r0.ru_utime - r0.ru_stime) + (s1.ru_utime + s1.ru_stime - s0.ru_utime - s0.ru_stime)
            self.costs.append({"stage": stage, "cpu_s": round(cpu, 3), "wall_s": round(time.time() - t0, 3)})

    def tree_id(self):
        return CL.tree_id(self.clone_dir)

    def current_build(self):
        """The build of the clone as it is now (cached by tree_id)."""
        tid = self.tree_id()
        out = os.path.join(self.workdir, "builds", tid)
        art = os.path.join(out, "artifact")
        if not os.path.isfile(art) or not os.path.isfile(os.path.join(out, "content.json")):
            res = self._timed("build_anchor", B.compile_tree, self.clone_dir, out, os.path.join(self.workdir, "cache"))
            if not res["ok"]:
                raise RuntimeError("the current clone does not build: " + res["error"])
        return art

    replay_timeout_s = 300   # observe.project_bytes' own default, unchanged; a class attribute only so a test can plant a hanging build
    # Dev-only opt-in (--replay-call-cap): the cap, in seconds, on ONE replay call (a chunk of up to 400 inputs). It reaches a replay
    # ONLY through dev_verify(), which passes it to projections(call_cap=...) for its two projections (anchor and candidate). Every other
    # caller of projections() (observations(), per_family(), observe(), the holdout check on the gate's own adapter) and verdicts() and the
    # signal replay keep replay_timeout_s. None = off: nothing changes. SELECTED-ON (idea from the g05 census, one gap), dev, R.
    replay_call_cap = None
    # Dev-only opt-in (--dev-projection engine): dev_verify's two projections (anchor and candidate) read the engine's final observation
    # (observe.project_engine: status + application_protocol, the field the v2 gate reads) instead of the serve record's client_protocol,
    # which drops a label with no catalog entry. Cached under a separate file. Every other caller of projections() keeps "serve".
    dev_projection = "serve"
    # HANG-3 (dev-only opt-ins, step12/HANG3_PLAN.md rev 1 a7142949; SELECTED-ON: K and FLOOR chosen after the DK5 chunk walls and the
    # g05 census; dev, R). parent_relative_cap: dev_verify's CANDIDATE projection gets, per replay call (chunk) c,
    # cap_c = min(PRC_MAX, max(PRC_FLOOR, PRC_K x parent_c)), parent_c = the max over 3 uncached passes of the anchor's wall on that
    # chunk (measured once per anchor, metered, never charged). chunk_walls: record-only, the candidate projection's per-call walls go
    # to trace["chunk_wall_s"] (implied by parent_relative_cap). Both False = nothing changes. Every other replay keeps its timeout.
    parent_relative_cap = False
    chunk_walls = False
    PRC_K, PRC_FLOOR, PRC_MAX = 20, 10, 300

    @classmethod
    def prc_cap(cls, parent_c):
        """The per-call cap for a chunk whose parent wall is parent_c seconds."""
        return min(cls.PRC_MAX, max(cls.PRC_FLOOR, cls.PRC_K * parent_c))

    def parent_chunk_timing(self, anchor):
        """(record, fresh): the anchor's per-call walls over 3 uncached passes (same inputs, same chunks, same order as dev_verify),
        parent_c = their max per chunk and the resulting caps; cached per anchor sha256 (fresh = measured by this call)."""
        key = B.sha_file(anchor)
        cache = self.__dict__.setdefault("_prc_parent", {})
        if key in cache:
            return cache[key], False
        items = [(m["input_id"], self._input_bytes(m["input_id"])) for m in self.meta]
        load0, passes = os.getloadavg()[0], []
        for _ in range(3):
            w = []
            self._timed("replay_parent_timing", OB.project_bytes, anchor, items, timeout=self.replay_timeout_s, chunk_walls=w)
            passes.append(w)
        parent_c = [max(p[i] for p in passes) for i in range(min(len(p) for p in passes))]
        rec = {"anchor_sha256": key, "pass_wall_s": passes, "parent_c_s": parent_c, "chunk_cap_s": [self.prc_cap(x) for x in parent_c],
               "k": self.PRC_K, "floor_s": self.PRC_FLOOR, "max_s": self.PRC_MAX,
               "load_start_end": [round(load0, 2), round(os.getloadavg()[0], 2)]}
        cache[key] = rec
        return rec, True

    def take_parent_timings(self):
        """The parent_chunk_timing records measured since the last call (HANG-3), oldest first; the driver logs each one."""
        out, self._prc_unlogged = self.__dict__.get("_prc_unlogged", []), []
        return out

    def projections(self, artifact, call_cap=None, chunk_caps=None, chunk_walls=None, mode="serve"):
        """{input_id: projection} for every staged input, cached by the artifact's sha256. call_cap (seconds per replay call, default None =
        replay_timeout_s) is passed only by dev_verify, for the --replay-call-cap opt-in."""
        key = B.sha_file(artifact)
        p = os.path.join(self.workdir, "obs", key + (".json" if mode == "serve" else ".%s.json" % mode))
        if os.path.exists(p):
            with open(p) as f:
                return json.load(f)
        items = [(m["input_id"], self._input_bytes(m["input_id"])) for m in self.meta]
        kw = {} if mode == "serve" else {"mode": mode}
        if chunk_caps is not None:     # HANG-3 opt-ins only (dev_verify's candidate projection); off = the call is unchanged
            kw["chunk_caps"] = chunk_caps
        if chunk_walls is not None:
            kw["chunk_walls"] = chunk_walls
        proj = self._timed("replay", OB.project_bytes, artifact, items, timeout=call_cap or self.replay_timeout_s, **kw)
        with open(p, "w") as f:
            json.dump(proj, f, sort_keys=True)
        return proj

    def verdicts(self, artifact, run_id=None):
        """One record per staged input (the PI's contract-reader fields, all optional for M1, which reads only the projection):
        run_id, witness_id (sha256 of input id + artifact sha256), the projection, the class, per-direction answers (client and server:
        raw protocol and family), traffic_success (true when the flow carried application bytes both ways, null when only one direction was captured: unknown), runner_assertion (the lab/culvert
        runner.py expectation when one applies: none of these flows is a runner scenario, so null), runtime_profile, detector (pinned
        base commit, tree_id, artifact sha256) and ruleset (content pack release digest and the sha256 of content.json)."""
        asha = B.sha_file(artifact)
        p = os.path.join(self.workdir, "obs", asha + ".verdicts.jsonl")
        if os.path.exists(p):
            with open(p) as f:
                return [json.loads(x) for x in f if x.strip()]
        items = [(m["input_id"], self._input_bytes(m["input_id"])) for m in self.meta]
        raw = {}
        proj = self._timed("replay", OB.project_bytes, artifact, items, 300, raw)
        with open(OB.content_for(artifact), "rb") as f:
            pack = f.read()
        release = (json.loads(pack.decode("utf-8")).get("release") or {})
        info = self.built.get(artifact) or {}
        detector = {"base_commit": CL.base_of(self.clone_dir), "tree_id": info.get("tree_sha256") or self.tree_id(), "artifact_sha256": asha,
                    "candidate_of": info.get("parent_tree")}
        ruleset = {"content_version": release.get("version"), "content_digest": release.get("digest"), "content_sha256": _sha(pack)}
        profile = "replay of a synthesised IPv4 session through the full analyzer (protodetect replay, kind session); %s; no ports or timing" % CL.pins()["go_version"]
        run_id = run_id or "obs-" + asha[:12]
        out = []
        for m in self.meta:
            iid = m["input_id"]
            dec = FR.decode(self._input_bytes(iid))
            dirs = set(d for d, b in (dec[2] if dec else []) if b)
            res = raw.get(iid)
            out.append({"run_id": run_id, "witness_id": "v_" + _sha((iid + "|" + asha).encode())[:16], "input_id": iid, "transport": m.get("transport"),
                        "projection": proj.get(iid, "!error"), "class": OB.classify(proj.get(iid, "!error"), m.get("expected"), m.get("labelled")),
                        "directions": OB.directions(res), "traffic_success": True if dirs == {"C", "S"} else None, "directions_present": sorted(dirs),
                        "runner_assertion": None, "runtime_profile": profile, "detector": detector, "ruleset": ruleset})
        with open(p, "w") as f:
            for r in out:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        return out

    def observations(self, gap=None, artifact=None):
        """INTERFACE.md rev 3: one contract observation per gap input (every staged input when gap is None), on the current clone's
        build unless an artifact is given. assertion = the supplied reference label ({outcome: "identified", family} or {outcome: status};
        None when the input has no label); actual = the projection in the same shape (an "!unsupported <why>" answer is
        {outcome: "unsupported", detail}). version.contract is the sha256 of the labels file the assertions come from."""
        art = artifact or self.current_build()
        proj = self.projections(art)
        lp = os.path.join(self.stage_dir, "refs", "labels.jsonl")
        with open(lp, "rb") as f:
            contract = _sha(f.read())
        version = {"detector": self.tree_id() if artifact is None else (self.built.get(artifact) or {}).get("tree_sha256") or B.sha_file(artifact),
                   "contract": contract, "source": "supplied labels (dev rows and families.py)"}
        ids = self._gap_ids(gap) if gap is not None else [m["input_id"] for m in self.meta]
        run_id = "obs-" + B.sha_file(art)[:12]
        out = []
        for iid in ids:
            m = self.by_id.get(iid)
            if m is None:
                continue
            p = proj.get(iid, "!error")
            rec = {"run_id": run_id, "witness_id": iid, "direction": "datagram" if m.get("transport") == "udp" else "client",
                   "assertion": _outcome(m.get("label")) if m.get("label") else None, "actual": _outcome(p),
                   "traffic_ok": p not in ("!error", "!input"), "runtime_profile": "real", "version": version}
            why = _stage_failure(iid, proj)
            if why:
                rec["stage_failure"] = why
            out.append(rec)
        return out

    def encryption_layers(self, artifact):
        """{input_id: name of the detector's own encryption layer (the flow record's "encryption" field, e.g. tls, quic,
        openvpn) or None}, for every staged input; one replay with raw records, cached by the artifact's sha256."""
        p = os.path.join(self.workdir, "obs", B.sha_file(artifact) + ".encryption.json")
        if os.path.exists(p):
            with open(p) as f:
                return json.load(f)
        raw = {}
        items = [(m["input_id"], self._input_bytes(m["input_id"])) for m in self.meta]
        self._timed("replay_raw", OB.project_bytes, artifact, items, raw=raw)
        enc = dict((iid, _encryption_name(raw.get(iid))) for iid, _ in items)
        with open(p, "w") as f:
            json.dump(enc, f, sort_keys=True)
        return enc

    def signal_flags(self, artifact):
        """Label-free (D) signals per input, for the loop's opt-in d0_signals record (record-only; FIXED_RULES_ADDENDUM1 5417fbca):
        {input_id: sorted subset of {"a", "c1", "c2"}, or ["u"] (unresolved)} for every staged input that forms a session
        ("!input" is left out).
          a   replay failure: no result, result["error"], a non-zero replay exit or a replay timeout. A failing chunk is
              re-replayed one input at a time (60 s each) so only the failing input carries (a); those isolation replays stop
              after SIGNAL_ISOLATION_CAP_S of wall time, and the rest are "u" (unresolved; (a) is then a lower bound).
          c1  over every flow record: engine_status "identified" with client and server protocol both empty, or status
              missing/""/"none"/"no_match"/"unknown" with either protocol set.
          c2  over every flow record: reasons non-empty while engine_status is "identified".
        Its own raw replay (adapter cost stage "replay_raw_signals"), cached in obs/<sha>.signals.json keyed by the artifact's
        sha256, the rules and the reader version (checked on read; a mismatch recomputes). It never reads or writes the
        projection cache (obs/<sha>.json) that projections() and M1 use.
        Returns (flags, {"replays", "isolation_replays", "n_unresolved", "cached", "rules", "reader"})."""
        sha = B.sha_file(artifact)
        key = {"artifact_sha256": sha, "rules": SIGNAL_RULES, "reader": _signal_reader_version()}
        p = os.path.join(self.workdir, "obs", sha + ".signals.json")
        if os.path.exists(p):
            with open(p) as f:
                d = json.load(f)
            if d.get("key") == key:
                return d["flags"], dict(d["cost"], replays=0, isolation_replays=0, cached=True)
        cases = []
        for m in self.meta:
            c = FR.to_session_case(m["input_id"], self._input_bytes(m["input_id"]))
            if c is not None:
                cases.append(c)
        raw, iso, unres = self._timed("replay_raw_signals", _signal_replay, artifact, cases, self.replay_timeout_s)
        flags = dict((c["id"], sorted(_signal_flags(raw.get(c["id"])))) for c in cases)
        cost = {"replays": len(cases), "isolation_replays": iso, "n_unresolved": len(unres), "cached": False,
                "rules": SIGNAL_RULES, "reader": key["reader"]}
        with open(p, "w") as f:
            json.dump({"key": key, "flags": flags, "cost": cost}, f, sort_keys=True)
        return flags, cost

    def per_family(self, artifact):
        """Verdict class counts per traffic family for one artifact (the observer's summary)."""
        proj = self.projections(artifact)
        out = {}
        for m in self.meta:
            cls = OB.classify(proj[m["input_id"]], m.get("expected"), m.get("labelled"))
            for fam in m["families"]:
                s = out.setdefault(fam, dict((c, 0) for c in OB.CLASSES))
                s[cls] += 1
        return out

    def pin_structure_traffic(self, pin):
        """FREEZE-ALLOW-1 carrier: pin {"path", "sha256"} (the freeze record's F dev file) in struct0 for this process."""
        if not self.infer_structure:
            raise ValueError("structure_traffic_pin needs infer_structure")
        if not isinstance(pin, dict) or set(pin) != {"path", "sha256"}:
            raise ValueError("structure_traffic_pin must be {'path': ..., 'sha256': ...}")
        from structure import struct0 as SX
        SX.pin_traffic(pin["path"], pin["sha256"])
        self.structure_traffic_pin = SX.pinned_traffic()

    def introspect(self):
        return IN.introspect(self.clone_dir, self.current_build(), self.protocols_md or "")

    def run_meta(self):
        """The settings every arm must share, for the run meta (the driver asserts them equal across arms)."""
        m = self._run_meta()
        if getattr(self, "infer_structure", False):
            from structure import struct0 as SX
            m["infer_structure"] = {"rev": "rev 2 (--clusters)", "transforms": self.structure_transforms,
                                    "transform_menu_sha256": SX.TRANSFORM_MENU_SHA256 if self.structure_transforms else None,
                                    "burned_targets_sha256": SX.BURNED_TARGETS_SHA256, "traffic": list(SX.ALLOWED_TRAFFIC),
                                    "struct0_sha256": B.sha_file(SX.__file__), "by_gap": dict(sorted(self.structure_log.items()))}
            if getattr(self, "structure_js", False):   # set only when on: off leaves run_meta unchanged
                m["infer_structure"]["js"] = True
            if getattr(self, "structure_source", "devset1") != "devset1":   # set only when on: off leaves run_meta unchanged
                m["infer_structure"].update(source="staged", traffic="staged dev rows (stage/)", burned_targets_sha256=None)
            if getattr(self, "structure_traffic_pin", None):   # only when pinned, so unpinned run meta is unchanged
                m["infer_structure"]["pinned_traffic"] = dict(self.structure_traffic_pin)
                if getattr(self, "structure_source", "devset1") == "devset1":   # staged keeps its own traffic text (one field)
                    m["infer_structure"]["traffic"] = [self.structure_traffic_pin["path"]]
        if getattr(self, "go_baseline", None):   # set only when on: off leaves run_meta unchanged
            g = self.go_baseline
            m["go_test_baseline"] = {"sha256": g["sha256"], "tree_id": g["tree_id"], "go_version": g["go_version"],
                                     "blind_spots": len(g["failing"]), "nopack_expected": list(B.NOPACK_EXPECTED),
                                     "nopack_why": "expected: catalog step", "note": B.BASELINE_NOTE}
        return m

    def _run_meta(self):
        return {"tree_id": self.tree_id(), "clone_source": CL.clone_source(self.clone_dir), "base_commit": CL.base_of(self.clone_dir),
                "go_version": CL.pins()["go_version"], "go_only": self.go_only,
                "local_verify": {"full": "replay + full go test", "subset": "replay + go/-closed go test subset",
                                 "off": "replay only (replay-pass, test pending; go test at the gate)"}[self.local_go_test],
                "go_test_subset_sha256": (self.go_subset or {}).get("sha256"),
                "protocols_md_sha256": B.sha_file(self.protocols_md) if self.protocols_md and os.path.isfile(self.protocols_md) else None,
                "bench_workloads": "dev flows only" if self.go_only else "migration/benchmarks/workloads.json + dev flows",
                "acquire_rules": ["acquired traffic_field first_payload_length (length_record)",
                                  "acquired byte_values first_payload_byte (byte_values_record, offsets 0..15, cap 8; shared knowledge R)",
                                  "no labels (R-none)" if self.m1_arm == "R-none" else "supplied labels",
                                  "supplied PROTOCOLS.md sentences" if self.protocols_md else "no documentation", "acquired M2 stage 4"],
                "acquire_rules_sha256": _sha((inspect.getsource(length_record) + inspect.getsource(byte_values_record)
                                              + inspect.getsource(ProtocolAdapter.traffic_knowledge) + inspect.getsource(ProtocolAdapter.acquire)
                                              + inspect.getsource(ProtocolAdapter._supplied_records)
                                              + inspect.getsource(ProtocolAdapter.length_knowledge)
                                              + inspect.getsource(ProtocolAdapter.gap_payloads)).encode()),
                "knowledge_sha256_by_gap": dict(sorted(self.knowledge_hashes.items())),
                "label_record": "dropped (m1_arm R-none, labels withheld)" if self.m1_arm == "R-none" else "kept (supplied labels)",
                "evidence_family_hint": "suppressed (R-none)" if self.m1_arm == "R-none" else "from supplied labels",
                "label_record_dropped_for_gaps": sorted(self.label_drops),
                "m1_arm": self.m1_arm, "m1_vocabulary": self.m1_vocab, "m2_max_candidates": self.m2_max_candidates, "source_root": SOURCE_ROOT,
                "no_unshare": os.environ.get("EVO_NO_UNSHARE") == "1", "net_isolation": B.net_isolation()}

    # ---- M1 / M2 wiring ----
    def interface(self, artifact):
        """Write the interface/1 manifest that M1 and M2 read; returns its path."""
        d = os.path.join(self.workdir, "m1")
        iface = {"schema": "interface/1", "target_source": os.path.join(self.clone_dir, SOURCE_ROOT),
                 "executor": [sys.executable, "-B", os.path.join(HERE, "observe.py"), "exec", artifact, "{input}"],
                 "projection": OB.__doc__.split("\n\n")[1].strip(),
                 "inputs": os.path.join(self.stage_dir, "inputs", "index.jsonl"),
                 "references": {"labels": os.path.join(self.stage_dir, "refs", "labels.jsonl")},
                 "rebuild": {"argv": [sys.executable, "-B", os.path.join(HERE, "build.py"), "--tree", "{tree}", "--out", "{out}", "--cache", "{cache}",
                                      "--base", self.clone_dir, "--sub", SOURCE_ROOT],
                             "artifact": "artifact", "received_artifact": artifact, "timeout_seconds": 900},
                 "budget": {"wall_seconds": 3600, "reference_queries": 0, "executor_timeout_seconds": 60}}
        p = os.path.join(d, "interface.json")
        with open(p, "w") as f:
            json.dump(iface, f, indent=1, sort_keys=True)
        return p

    def observe(self):
        """Run M1 on the current clone; returns its m1-report/1 (gaps with input clusters, sites, evidence)."""
        art = self.current_build()
        self.projections(art)
        ip = self.interface(art)
        out = os.path.join(self.workdir, "m1", "run_%s" % self.tree_id()[:16])
        shutil.rmtree(out, ignore_errors=True)
        runner = [M1] if self.m1_vocab == "modal" else [os.path.join(HERE, "m1_exact.py"), M1]
        cmd = [sys.executable, "-B"] + runner + ["--interface", ip, "--out", out, "--run-id", "edv0", "--system-id", "edv0-adapter", "--arm", self.m1_arm]
        r = self._timed("m1", subprocess.run, cmd, cwd=os.path.dirname(M1), capture_output=True, text=True, timeout=7200)
        if r.returncode != 0:
            raise RuntimeError("M1 failed: " + (r.stderr or r.stdout)[-2000:])
        with open(os.path.join(out, "report.json")) as f:
            self.m1_raw = json.load(f)
        self.report = json.loads(json.dumps(self.m1_raw))
        for g in self.report["gaps"]:
            for st in g.get("sites") or []:
                st["path"] = SOURCE_ROOT + "/" + st["file"]  # site file relative to the clone root (M1 reports it relative to SOURCE_ROOT)
        self.report["adapter"] = {"tree_id": self.tree_id(), "artifact_sha256": B.sha_file(art), "m1_dir": out, "m1_vocabulary": self.m1_vocab,
                                  "source_root": SOURCE_ROOT}
        return self.report

    def _raw_gap(self, gap):
        """The M1-format gap M2 receives: this adapter's own M1 gap only when it has the same gap_id AND the same input set; otherwise
        the gap as passed (sites without the adapter's "path" field). Gap ids are per M1 run, so another arm's or another run's "g01"
        is not this run's "g01" (found by e2e_knowledge_equality.py: R-none's own g01 replaced the R-label gap passed in)."""
        ids = set(self._gap_ids(gap))
        for g in (self.m1_raw or {}).get("gaps", []):
            if g["gap_id"] == gap["gap_id"] and set((g.get("input_cluster") or {}).get("input_ids") or []) == ids:
                return g
        g = json.loads(json.dumps(gap))
        for site in g.get("sites", []):
            site.pop("path", None)
        return g

    def _gap_ids(self, gap):
        return list((gap.get("input_cluster") or {}).get("input_ids") or [])

    def evidence(self, gap):
        """Triage features (INTERFACE.md rev 2): conflicting only when two reference sources disagree; spec_supports only from the
        SUPPLIED references (a supplied label names one family and the traffic shows structure), never from the detector's catalogue."""
        ids = [i for i in self._gap_ids(gap) if i in self.by_id]
        payloads = []
        for i in ids:
            dec = FR.decode(self._input_bytes(i))
            first = next((p for d, p in dec[2] if d == "C" and p), b"") if dec else b""
            payloads.append(first)
        hi = [p for p in payloads if _entropy_ratio(p) >= 0.9]
        structured = [p for p in payloads if p and _entropy_ratio(p) < 0.9]
        common = 0
        if len(structured) >= 2:
            m = min(16, min(len(p) for p in structured))
            common = sum(1 for k in range(m) if len(set(p[k] for p in structured)) == 1)
        has_structure = bool(structured) and len(structured) * 2 >= max(len(payloads), 1) and (len(structured) == 1 or common >= 1)
        if self.m1_arm == "R-none":
            # labels withheld (PI ruling, 1 Dec): triage sees no supplied label, so no family hint and nothing derived from one
            fams, hint, conflicting = {}, None, False
        else:
            hint, fams = self._label_hint(ids)
            conflicting = any(len(set(F.expected(f) for f in self.by_id[i]["families"])) > 1 for i in ids)
        excl = IN.exclusions(self.clone_dir, [hint] if hint else [], self.protocols_md or "")
        documented = bool(hint) and any(hint in e["families"] for e in excl)
        return {"n_samples": len(ids), "has_structure": has_structure, "high_entropy_share": round(len(hi) / max(len(payloads), 1), 3),
                "documented_exclusion": documented, "spec_supports": bool(hint) and fams[hint] * 2 > len(ids) and has_structure,
                "conflicting": conflicting, "family_hint": hint,
                "encryption_indicator": _encryption_indicator(ids, self.encryption_layers(self.current_build()))}

    def _label_hint(self, ids):
        """(the most frequent supplied label among the inputs, {family: count}); (None, {}) when none is labelled."""
        fams = {}
        for i in ids:
            m = self.by_id.get(i) or {}
            if m.get("labelled") and m.get("expected"):
                fams[m["expected"]] = fams.get(m["expected"], 0) + 1
        return (max(sorted(fams), key=lambda k: fams[k]) if fams else None), fams

    def _supplied_records(self, gap, ev):
        """The supplied records of acquire(gap): the label record and the PROTOCOLS.md sentences naming that family. None under
        m1_arm R-none (labels withheld; PI ruling, 1 Dec), where a gap that has a supplied label is logged in label_drops."""
        if self.m1_arm == "R-none":
            ids = [i for i in self._gap_ids(gap) if i in self.by_id]
            if self._label_hint(ids)[0]:
                self.label_drops[gap["gap_id"]] = len(ids)
            return []
        if not ev["family_hint"]:
            return []
        recs = [{"kind": "label", "payload": {"family": ev["family_hint"], "n": ev["n_samples"]}, "provenance": "supplied",
                 "source": "traffic labels (families.py)"}]
        for e in IN.exclusions(self.clone_dir, [ev["family_hint"]], self.protocols_md or ""):
            if ev["family_hint"] in e["families"]:
                recs.append({"kind": "documentation", "payload": e, "provenance": "supplied", "source": "PROTOCOLS.md"})
        return recs

    def acquire(self, gap):
        """Knowledge records for one gap. supplied: the labels of its inputs and the PROTOCOLS.md sentences naming that family;
        acquired: M2 stage 4 (code literals, traffic fields, lengths, dispatch keys). Runs M2 (stages 4 to 6) once for the gap and keeps
        its candidate space for candidates()."""
        if self.report is None:
            raise RuntimeError("observe() first")
        gid = gap["gap_id"]
        recs = []
        ev = self.evidence(gap)
        recs.extend(self.traffic_knowledge(gap))
        recs.extend(self._supplied_records(gap, ev))
        rep = dict(self.m1_raw)
        rep["gaps"] = [self._raw_gap(gap)]
        d = os.path.join(self.workdir, "m2", "%s_%s_%s" % (self.tree_id()[:16], gid, _sha("\n".join(sorted(self._gap_ids(gap))).encode())[:8]))
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        rp = os.path.join(d, "m1_report.json")
        with open(rp, "w") as f:
            json.dump(rep, f)
        ip = self.interface(self.current_build())
        cmd = [sys.executable, "-B", M2, "--interface", ip, "--m1-report", rp, "--out", os.path.join(d, "out"), "--run-id", "edv0",
               "--system-id", "edv0-adapter", "--arm", self.m1_arm, "--max-candidates", str(self.m2_max_candidates)]
        env = dict(os.environ)
        env.pop("ARM_BROKER", None)
        r = self._timed("m2:" + gid, subprocess.run, cmd, cwd=os.path.dirname(M2), capture_output=True, text=True, timeout=7200, env=env)
        if r.returncode != 0:
            recs.append({"kind": "m2_error", "payload": {"tail": (r.stderr or r.stdout)[-1500:]}, "provenance": "acquired", "source": "m2"})
            self.m2_spaces[gid] = []
            self.knowledge_hashes[gid] = knowledge_sha256(recs)
            return recs
        gdir = os.path.join(d, "out", "spaces", gid)
        cands = []
        if os.path.isdir(gdir):
            with open(os.path.join(gdir, "knowledge.json")) as f:
                k = json.load(f)
            self.m2_knowledge[gid] = k
            for s in k.get("sites", []):
                recs.append({"kind": "code_site", "payload": s, "provenance": "acquired", "source": "m2:code"})
            for tv in k.get("traffic_values", []):
                recs.append({"kind": "traffic_field", "payload": tv, "provenance": "acquired", "source": "m2:traffic"})
            for v in k.get("values", []):
                recs.append({"kind": "candidate_value", "payload": {"value": v[0], "source": v[1]}, "provenance": "acquired", "source": "m2:" + str(v[1])})
            diffs = {}
            with open(os.path.join(gdir, "candidates.jsonl")) as f:
                for line in f:
                    c = json.loads(line)
                    diffs[c["candidate_id"]] = c["diff"]
            with open(os.path.join(gdir, "search_log.jsonl")) as f:
                for line in f:
                    s = json.loads(line)
                    diff = _reroot(diffs[s["candidate_id"]])
                    cands.append({"candidate_id": s["candidate_id"], "diff": diff, "template": s.get("template"),
                                  "meta": {"site": "%s:%s" % (s.get("rel"), s.get("line")), "constants": [s.get("value")], "atoms": [s.get("template")],
                                           "edit": diff, "value_source": s.get("value_source"), "m2_gain": s.get("gain"), "m2_harm": s.get("harm"),
                                           "m2_built": s.get("built")}})
        else:
            with open(os.path.join(d, "out", "gaps_without_space.json")) as f:
                recs.append({"kind": "no_space", "payload": json.load(f), "provenance": "acquired", "source": "m2"})
        self.m2_spaces[gid] = cands
        self.knowledge_hashes[gid] = knowledge_sha256(recs)
        return recs

    def _acquire_with_structure(self, gap):
        """acquire(gap) plus the STRUCT-0 records of the gap's supplied reference label (stage 2). The structure is inferred from the
        allowlisted dev set 1 traffic only (struct0's loader refuses any other file), for a label on the pinned burned list only.
        Every record is ACQUIRED (from SUPPLIED labels); the payload carries no flat 'values' key."""
        recs = ProtocolAdapter.acquire(self, gap)
        recs = recs + self.structure_knowledge(gap)
        self.knowledge_hashes[gap["gap_id"]] = knowledge_sha256(recs)
        return recs

    def structure_knowledge(self, gap):
        from structure import struct0 as SX
        gid = gap["gap_id"]
        ev = self.evidence(gap)
        target = ev.get("family_hint") if self.m1_arm != "R-none" else None
        tpath = os.environ.get("EVO_BURNED_TARGETS", "/mnt/project-files/edv0/structure/burned_targets.json")

        def abstain(reason):
            self.structure_log[gid] = {"status": "abstain", "reason": reason}
            return [{"kind": "structure_abstain", "payload": {"reason": reason}, "provenance": "acquired", "source": SX.SOURCE}]
        if not target:
            return abstain("no supplied label (R-none or no family hint)")
        staged = getattr(self, "structure_source", "devset1") == "staged"
        audit = None
        try:
            if staged:   # KH Q-a (3): only the staged rows, the supplied hint as the only target, no burned list, no dev set 1 fallback
                with ReadAudit() as audit:
                    rows = self.staged_structure_rows()
                in_stage, code, outside = classify_reads(audit.paths, self.stage_dir)
                if outside:
                    out = abstain("refused: the staged structure step opened %d path(s) outside stage/" % len(outside))
                    self.structure_log[gid].update(source="staged", reads_outside_stage=len(outside), reads_code=len(code))
                    return out
            else:
                with open(tpath, "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest() != SX.BURNED_TARGETS_SHA256:
                        return abstain("burned target list digest mismatch")
                if target not in SX.load_targets(tpath):
                    return abstain("target not on the burned list")
                pin = getattr(self, "structure_traffic_pin", None)
                rows = SX.load_rows(pin["path"] if pin else SX.ALLOWED_TRAFFIC[0])
        except (SX.Refused, OSError, ValueError) as e:
            out = abstain(("refused (staged rows unreadable, no fallback): " if staged else "") + "%s: %s" % (type(e).__name__, str(e)[:120]))
            if staged:
                self.structure_log[gid]["source"] = "staged"
            return out
        read = {}
        if staged:   # what STRUCT-0 read (C4): every staged row (messages, and messages with labels) and how many inputs were left out
            read = {"source": "staged", "n_rows_read": len(rows), "rows_read_messages_sha256": SX.messages_sha(rows),
                    "rows_read_labelled_sha256": labelled_rows_sha(rows), "n_rows_left_out": len(self.meta) - len(rows),
                    "reads_in_stage": len(in_stage), "reads_in_stage_sha256": hashlib.sha256("\n".join(in_stage).encode()).hexdigest(),
                    "reads_code": len(code), "reads_outside_stage": 0}
        if staged and not any(r["label"] == target for r in rows):
            out = abstain("target has no staged dev row")
            self.structure_log[gid].update(read)
            return out
        old, old_js = SX.OPTIONS["transforms"], SX.OPTIONS["js"]
        SX.OPTIONS["transforms"] = self.structure_transforms
        SX.OPTIONS["js"] = getattr(self, "structure_js", False)
        if SX.OPTIONS["js"]:   # import the profile/1 compiler before the audit: the import's directory scan is not a data read
            SX._compiler()
        try:
            with ReadAudit() as audit2:   # the inference itself: rows in memory, so any data path it opens is a refusal in staged mode
                out = SX.structure_clusters(rows, target, cv=False)
        finally:
            SX.OPTIONS["transforms"], SX.OPTIONS["js"] = old, old_js
        if staged:
            _, code2, outside2 = classify_reads(audit2.paths, self.stage_dir)
            read.update(reads_code=read["reads_code"] + len(code2))
            if outside2:
                res = abstain("refused: the staged structure inference opened %d path(s) outside stage/" % len(outside2))
                self.structure_log[gid].update(read, reads_outside_stage=len(outside2))
                return res
        self.structure_log[gid] = {"status": "ok", "records": len(out), "messages_sha256": out[0].get("messages_sha256")}
        self.structure_log[gid].update(read)
        return [SX.knowledge_record(x) for x in out]

    def staged_structure_rows(self):
        """STRUCT-0 rows from this run's own staged dev inputs (structure_source "staged"): transport, records and the supplied label in
        traffic form ("identified F" -> F; an abstention status as is). Inputs without a label are left out. Reads only stage/."""
        rows = []
        for m in self.meta:
            lab = m.get("label")
            if not lab:
                continue
            d = FR.decode(self._input_bytes(m["input_id"]))
            if d is None:
                continue
            transport, _, recs = d
            rows.append({"transport": transport, "records": [[x, b.hex()] for x, b in recs],
                         "label": lab.split(" ", 1)[1] if lab.startswith("identified ") else lab})
        return rows

    def gap_payloads(self, gap):
        """The first non-empty payload of each of the gap's own inputs (any direction), in input order."""
        out = []
        for i in self._gap_ids(gap):
            if i not in self.by_id:
                continue
            dec = FR.decode(self._input_bytes(i))
            out.append(next((p for d, p in dec[2] if p), b"") if dec else b"")
        return out

    def traffic_knowledge(self, gap):
        """The shared, code-independent acquired records from the gap's own first payloads, in order: length_record, then
        byte_values_record (absent ones left out). A failure to read the inputs gives one "knowledge_error" record instead."""
        try:
            payloads = self.gap_payloads(gap)
        except (OSError, KeyError, ValueError) as e:
            return [_knowledge_error(e)]
        return [r for r in (length_record(payloads), byte_values_record(payloads)) if r]

    def length_knowledge(self, gap):
        """Shared acquired traffic knowledge (PI 21:50Z, moved here from the EDv0 driver so every arm's acquire(gap) holds it):
        length_record() of the gap's own first payloads. None when the gap has no non-empty payload. A failure to read the gap's
        inputs is not swallowed (CF, 30 Nov): it returns a "knowledge_error" record, which acquire() keeps in the list, so it shows
        in the knowledge hash and the log."""
        try:
            return length_record(self.gap_payloads(gap))
        except (OSError, KeyError, ValueError) as e:
            return _knowledge_error(e)

    def candidates(self, gap, knowledge=None):
        """M2's candidates for the gap, in M2's search order (harm ascending, gain descending, size)."""
        gid = gap["gap_id"]
        if gid not in self.m2_spaces:
            self.acquire(gap)
        return list(self.m2_spaces.get(gid, []))

    def layout_ok(self, gap, cand):
        """Not available: no supplied field-layout records exist at the pinned base. Always None (callers record 'not available')."""
        return None

    # ---- operators' text access ----
    def file_text(self, path):
        p = os.path.normpath(os.path.join(self.clone_dir, path))
        if not p.startswith(self.clone_dir + os.sep):
            raise ValueError("path leaves the clone")
        with open(p, encoding="utf-8") as f:
            return f.read()

    def apply_text_edit(self, path, old, new):
        text = self.file_text(path)
        if text.count(old) != 1:
            raise ValueError("old text must occur exactly once in %s (found %d)" % (path, text.count(old)))
        after = text.replace(old, new, 1)
        diff = "".join(difflib.unified_diff(text.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path))
        B.check_diff(diff)
        return diff

    # ---- build, verify, perf, admit ----
    def build(self, diff):
        n = len(os.listdir(os.path.join(self.workdir, "cand"))) + 1
        out = os.path.join(self.workdir, "cand", "%05d" % n)
        res = self._timed("build", B.build, self.clone_dir, diff, out, os.path.join(self.workdir, "cache"))
        if res["ok"]:
            self.built[res["artifact"]] = {"diff": diff, "parent_tree": self.tree_id(), "artifact_sha256": res["artifact_sha256"],
                                           "tree_sha256": res.get("tree_sha256")}
            return {"ok": True, "artifact": res["artifact"], "artifact_sha256": res["artifact_sha256"], "seconds": res["seconds"]}
        return {"ok": False, "error": res["error"]}

    def _witness(self, iid, expected, observed, gap_id, cand_id, in_gap=None):
        m = self.by_id[iid]
        return {"id": "w_" + _sha(("%s|%s|%s" % (iid, expected, observed)).encode())[:16], "kind": "failure_witness", "format": "evo-input/1",
                "input_hex": self._input_bytes(iid).hex(), "transport": m.get("transport"), "expected": expected, "observed": observed,
                "gap_id": gap_id, "candidate_id": cand_id, "input_id": iid, "in_gap": in_gap}

    def dev_verify(self, artifact, gap, run_go_test=True):
        """Development-traffic verdict for a candidate build against the current clone's build. VALID needs gain > 0, no harm, no new
        collision, no regression and the Go tests passing; a test or replay that cannot run gives UNKNOWN, never VALID. Without a
        local go test (local_go_test="off" or run_go_test=False) a replay pass is UNKNOWN with label "replay-pass, test pending": it
        never authorizes anything; the go test runs at the gate."""
        run_go_test = run_go_test and self.local_go_test != "off"
        info = self.built.get(artifact)
        anchor = self.current_build()
        dp = getattr(self, "dev_projection", "serve")   # stand-ins that borrow dev_verify (e2e1 arms tests) lack the attribute
        pm = {} if dp == "serve" else {"mode": dp}
        before = self.projections(anchor, call_cap=self.replay_call_cap, **pm)
        prc, kw = bool(self.parent_relative_cap), dict(pm)
        walls = [] if (prc or self.chunk_walls) else None
        if prc:
            pt, fresh = self.parent_chunk_timing(anchor)
            kw["chunk_caps"] = pt["chunk_cap_s"]
            if fresh:   # queued, not put in the trace: the driver drains it after ANY dev_verify call (take_parent_timings)
                self.__dict__.setdefault("_prc_unlogged", []).append(pt)
        if walls is not None:
            kw["chunk_walls"] = walls
        try:
            after = self.projections(artifact, call_cap=self.replay_call_cap, **kw)
        except subprocess.TimeoutExpired as e:
            # a candidate build whose dev replay hangs past the replay timeout: a failed check for THIS candidate (it cannot be
            # shown to pass, so UNKNOWN without replay_pass: never submitted, never VALID), not a crash of the run. The caller
            # charges it like any dev check; its own record key is trace["replay_timeout"].
            return {"verdict": "UNKNOWN", "label": "replay timeout", "replay_pass": False, "authorizes": False, "witnesses": [],
                    "trace": {"replay_timeout": dict({"seconds": e.timeout, "artifact_sha256": B.sha_file(artifact)},
                                                     **({"chunk_wall_s": walls} if walls is not None else {})), "inputs": len(self.meta),
                              "anchor_sha256": B.sha_file(anchor), "artifact_sha256": B.sha_file(artifact), "replay_pass": False,
                              "go_test": {"result": "skipped"}}}
        gap_ids = set(i for i in self._gap_ids(gap) if i in self.by_id)
        gain, extra_gain, harm, coll, regr, errors, witnesses = [], [], [], [], [], [], []
        for m in self.meta:
            i, lab = m["input_id"], m.get("label")
            b, a = before.get(i, "!error"), after.get(i, "!error")
            if a == "!error":
                errors.append(i)
            if a == b:
                continue
            ok_now = lab is not None and a == lab
            was_ok = lab is not None and b == lab
            if i in gap_ids and ok_now:
                gain.append(i)
                continue
            if ok_now:
                extra_gain.append(i)
                continue
            cls_a = OB.classify(a, m.get("expected"), m.get("labelled"))
            if cls_a in ("collision", "conflicting") and OB.classify(b, m.get("expected"), m.get("labelled")) not in ("collision", "conflicting"):
                coll.append(i)
            if was_ok:
                regr.append(i)
            if i not in gap_ids:
                harm.append(i)
            if len(witnesses) < MAX_WITNESSES:
                witnesses.append(self._witness(i, lab if lab is not None else b, a, gap.get("gap_id"), (info or {}).get("artifact_sha256"),
                                              i in gap_ids))
        go = {"result": "skipped"}
        if run_go_test:
            if info is None:
                go = {"result": "error", "error": "artifact not built by this adapter (no diff on record)"}
            else:
                bkw = {"baseline": self.go_baseline} if getattr(self, "go_baseline", None) else {}   # off: the call is unchanged
                go = self._timed("go_test", B.go_test, self.clone_dir, info["diff"], os.path.join(self.workdir, "cache"), self.go_packages,
                                  subset=self.go_subset, **bkw)
        trace = {"gain": len(gain), "extra_gain": len(extra_gain), "harm": len(harm), "collisions": len(coll), "regressions": len(regr),
                 "errors": len(errors), "gap_inputs": len(gap_ids), "inputs": len(self.meta),
                 "go_test": {"result": go.get("result"), "packages": list(self.go_packages), "failed": go.get("failed", []),
                             "subset_sha256": (self.go_subset or {}).get("sha256")},
                 "anchor_sha256": B.sha_file(anchor), "artifact_sha256": B.sha_file(artifact),
                 "sample_ids": {"gain": sorted(gain)[:10], "harm": sorted(harm)[:10], "collisions": sorted(coll)[:10], "regressions": sorted(regr)[:10]}}
        if getattr(self, "go_baseline", None):   # set only when on: the baseline facts go next to every result
            trace["go_test"]["t1_baseline"] = {k: go.get(k) for k in ("mode", "baseline_sha256", "new_failures", "blind_spots",
                                                                      "baseline_not_failing", "nopack_expected", "note")} \
                if go.get("mode") == "t1-baseline" else {"baseline_sha256": self.go_baseline["sha256"], "judged": False,
                                                         "blind_spots": {"count": len(self.go_baseline["failing"]),
                                                                         "names": list(self.go_baseline["failing"])},
                                                         "nopack_expected": list(B.NOPACK_EXPECTED), "note": B.BASELINE_NOTE}
        replay_ok = not (errors or harm or coll or regr or not gain)
        if errors:
            verdict, label = "UNKNOWN", "replay error"
        elif not replay_ok:
            verdict, label = "INVALID", "replay-fail"
        elif not run_go_test:
            verdict, label = "UNKNOWN", "replay-pass, test pending"
        elif go.get("result") == "fail":
            verdict, label = "INVALID", "replay-pass, test-fail"
        elif go.get("result") != "pass":
            verdict, label = "UNKNOWN", "replay-pass, test error"
        else:
            verdict, label = "VALID", "replay-pass, test-pass"
        if go.get("mode") == "t1-baseline" and label.startswith("replay-pass, test-"):
            label += " vs T1 baseline"   # name-only, relative to the removal tree's failing set (blind spots in the trace)
        trace["local_verify"] = self.local_go_test if run_go_test else "off"
        if walls is not None:
            trace["chunk_wall_s"] = walls
        trace["replay_pass"] = replay_ok
        # replay_pass is the explicit field a driver keys "submit to the gate" on when local verify is off (CF, 30 Nov); only the
        # gate's verdict admits.
        return {"verdict": verdict, "label": label, "replay_pass": replay_ok, "authorizes": False, "trace": trace, "witnesses": witnesses}

    def rerun(self, witness, artifact):
        """VALID when the candidate now gives the witness's expected projection, INVALID when it still differs (including an abstention
        such as "!malformed"), UNKNOWN only when the replay cannot run."""
        try:
            data = bytes.fromhex(witness["input_hex"])
            got = OB.project_bytes(artifact, [("w", data)], timeout=60)["w"]
        except Exception:  # noqa: BLE001 - any failure to run is UNKNOWN, never VALID
            return "UNKNOWN"
        if got in ("!error", "!input"):
            return "UNKNOWN"  # the replay itself failed; an abstention status ("!malformed") is an ordinary answer
        return "VALID" if got == witness["expected"] else "INVALID"

    def perf(self, artifact):
        """Bench (standard workloads + identified dev TCP flows) and replay cost on a fixed sample, with ratios to the current clone's build."""
        try:
            sample = sorted(self.meta, key=lambda m: m["input_id"])[: self.perf_sample]
            items = [(m["input_id"], self._input_bytes(m["input_id"])) for m in sample]
            wl = os.path.join(self.clone_dir, "migration", "benchmarks", "workloads.json")
            wl = wl if not self.go_only and os.path.isfile(wl) else None
            raw = self._raw_names(artifact, items)
            extra = PF.extra_workloads(items, raw)
            out = {}
            for name, art in (("anchor", self.current_build()), ("candidate", artifact)):
                bench = self._timed("perf", PF.bench, art, wl, extra)
                if "error" in bench:
                    return {"error": "%s: %s" % (name, bench["error"])}
                out[name] = {"bench": bench, "replay": self._timed("perf", PF.replay_cost, art, items)}
            res = {k: out["candidate"]["bench"][k] for k in ("ns_op", "allocs_op", "bytes_op", "p99_ns")}
            res.update({"replay": out["candidate"]["replay"], "anchor": {k: out["anchor"]["bench"][k] for k in ("ns_op", "allocs_op", "bytes_op", "p99_ns")},
                        "anchor_replay": out["anchor"]["replay"], "ratios": PF.compare(out["anchor"], out["candidate"]),
                        "workloads": sorted(out["candidate"]["bench"]["workloads"]),
                        "workloads_source": "migration/benchmarks/workloads.json + dev flows" if wl else "dev flows only"})
            return res
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)[:500]}

    def _raw_names(self, artifact, items):
        """Raw client protocol names (for bench workloads), from one replay of items."""
        cases = [c for c in (FR.to_session_case(i, b) for i, b in items) if c is not None]
        out = {}
        for i, res in OB.run_cases(artifact, cases).items():
            recs = (res or {}).get("records") or []
            if len(recs) == 1 and recs[0].get("engine_status") == "identified" and recs[0].get("client_protocol"):
                out[i] = recs[0]["client_protocol"]
        return out

    def admit(self, diff, meta=None):
        """Apply an admitted diff to the clone (only after the gate's accept bit). Returns the new tree_id."""
        return CL.admit(self.clone_dir, diff, meta)
