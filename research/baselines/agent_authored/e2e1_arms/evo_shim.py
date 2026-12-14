"""Shim from the EDv0 ProtocolAdapter and GateClient (research/evo/INTERFACE.md rev 1, sections 2-3) to the arms'
adapter interface (adapter_iface.py). The arms then use exactly SYSTEM's path: the same M2 candidate generator, the
same hermetic build, the same development verification, the same gate and learner view.

Aligned with SYSTEM's run driver (PR #372, research/evo/edv0/run/edv0.py and run/gate_client.py). Same as SYSTEM:
  - item id = SYSTEM's gap_key (stable over re-observation); o_0 = SYSTEM's ev_kind (the M1 gap's first evidence kind);
  - the gap is re-observed on the as-admitted tree before candidates are generated (SYSTEM re-observes every round);
  - candidates = adapter.candidates(m1, knowledge) plus SYSTEM's own Run.operator_candidates (loaded unmodified by
    `load_system`), on the same inputs: the arms see the SAME candidate list as SYSTEM (SYSTEM then truncates its
    ordered list to its cand_cap; each arm orders the whole list by its own policy and stops at the check cap);
  - dev verification = adapter.dev_verify(artifact, m1, observations=plan) with SYSTEM's own Run.plan (boundary-aware
    observation share, same seed rule "seed:gap_key"), loaded by `load_system`; plain dev_verify only when the
    adapter has no boundary pool, exactly as SYSTEM (CF ruling 20:45Z);
  - the gate request carries the four economics keys, filled as SYSTEM's verify() fills them;
  - witness reruns pass the artifact PATH, as PR #376's rerun(witness, artifact) requires (SYSTEM's #372 passes its
    candidate dict there; reported to the loop owner as a likely SYSTEM bug).
  - with arm_localize (PI 05:23Z, labels-supplied runs): SYSTEM's own Run.localize family sites, before acquire,
    candidates, plan and dev check, as SYSTEM's round; SYSTEM's probe step is not given to the arms;
Remaining differences, by design of the arms (spec v2.2), to be listed in the report:
  - SYSTEM orders by its conditional admit rate and library frequency (on its own growing history); each arm by its own
    policy; STATIC-SYSTEM-ORDER uses SYSTEM's order on a frozen development history;
  - the shim drops later byte-identical repeats of a diff in SYSTEM's list (SYSTEM keeps them; CF 03:31Z declaration);
  - SYSTEM re-runs its own accumulated failure witnesses on every candidate (core recheck); only RECHECK-WITNESS
    re-runs witnesses, and those are the frozen DEVELOPMENT witnesses, on D0 at each item;
  - SYSTEM submits at most one dev-valid candidate per gap per round; an arm may submit again until its check cap;
  - SPEC arms call layout_ok only if the adapter provides it (then it is a charged check).
Run against the real ProtocolAdapter on the dev D0 (freeze head 84cab5c); unit-tested on fakes.
"""
import hashlib
import json
import os
import re
import resource
import sys
import time


SPEC_NUM_PATTERN = r"\b0[xX][0-9a-fA-F]+\b|\b\d+\b"
SPEC_NUM_RE = re.compile(SPEC_NUM_PATTERN)   # integer literals of supplied PROTOCOLS.md sentences


def _cpu():
    a = resource.getrusage(resource.RUSAGE_SELF)
    b = resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime


def gap_key(g):
    """SYSTEM's gap identity (run/edv0.py gap_key): stable across re-observation of the same gap."""
    ids = sorted(g.get("input_cluster", {}).get("input_ids", []))
    body = json.dumps([ids, g.get("claimed_missing_capability", {}).get("behaviour_now", "")], sort_keys=True,
                      separators=(",", ":"), ensure_ascii=True)
    return "G" + hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def ev_kind(g):
    """SYSTEM's conditioning key (run/edv0.py ev_kind): the kind of the gap's first evidence record."""
    ev = g.get("evidence") or [{}]
    return str((ev[0] if isinstance(ev, list) and ev else {}).get("kind", "") or "")


def tree_closure(edv0_dir):
    """sha256 of every module file of the edv0 tree loaded in this process now. dev_run.py calls it again at the END of
    a run, so the modules imported after load_system (adapter.*, dev_gaps, run.dev_run, gate_client) are in the
    manifest too (CF 21:16Z)."""
    import hashlib as _h
    out, root = {}, os.path.realpath(edv0_dir) + os.sep
    for name in sorted(sys.modules):
        f = getattr(sys.modules[name], "__file__", None)
        if f and os.path.isfile(f) and os.path.realpath(f).startswith(root):
            with open(f, "rb") as fh:
                out[name] = {"path": os.path.relpath(os.path.realpath(f), root), "sha256": _h.sha256(fh.read()).hexdigest()}
    return out


LOC_WIDEN = ("none", "W1", "W2-10", "W2-30", "W2-60", "W3")   # SYSTEM's --loc-widen rules (BUILD SPRINT 1, PR C)


def load_system(edv0_dir, seed, expect_cand_cap=None, labels="supplied", loc_widen="none"):
    """SYSTEM's own operator-candidate generator, observation plan, dev check and withheld-labels filter (run/edv0.py
    Run.operator_candidates, Run.plan, Run.dev_check, the filter in Run.acquire), unmodified, bound to the shim's
    adapter, in SYSTEM's labels mode ("supplied" or "withheld"). `seed` is REQUIRED and must equal SYSTEM's run seed (the run
    manifest asserts it). Returns {"extra", "plan", "seed", "cand_cap", "closure"}: `closure` is the sha256 of every
    module file of the edv0 tree loaded in this process (whether imported now or earlier) and, for modules outside the
    tree that the import pulled in (the standard library), the interpreter version instead of a content hash.
    CAND_CAP must be an int (and equal `expect_cand_cap` if given), or this raises.
    `loc_widen` is SYSTEM's --loc-widen rule (PR C): anything but "none" is set on the bound Run, so SYSTEM's own Run.localize
    widens the arms' sites exactly as its own; "none" leaves the bound Run as before. A tree without localize.widen_sites, or a
    rule it does not list, raises."""
    if seed is None:
        raise ValueError("seed is required: SYSTEM's run seed")
    if labels not in ("supplied", "withheld"):
        raise ValueError("labels must be supplied or withheld, as SYSTEM's Run")
    before = set(sys.modules)
    if edv0_dir not in sys.path:
        sys.path.insert(0, edv0_dir)
    from run import edv0 as RUN   # noqa: E402
    if not os.path.realpath(getattr(RUN, "__file__", "") or "").startswith(os.path.realpath(edv0_dir) + os.sep):
        raise ImportError("run.edv0 was loaded from %r, not from %s (a module named run/core shadows it)"
                          % (getattr(RUN, "__file__", None), edv0_dir))
    closure = tree_closure(edv0_dir)                   # every loaded module of the edv0 tree, imported now or earlier
    for name in sorted(set(sys.modules) - before):     # modules outside the tree that this import pulled in (stdlib):
        if name not in closure:                        # identified by the interpreter version, not by content
            closure[name] = {"stdlib_or_external": True, "python": sys.version.split()[0]}
    if loc_widen not in LOC_WIDEN:
        raise ValueError("loc_widen %r is not one of %s" % (loc_widen, ", ".join(LOC_WIDEN)))
    if loc_widen != "none":
        lz = getattr(RUN, "LZ", None)
        if not callable(getattr(lz, "widen_sites", None)) or loc_widen not in getattr(lz, "WIDEN_RULES", ()):
            raise ValueError("loc_widen %r: this edv0 tree's run/localize.py has no widen_sites for it" % loc_widen)
    if hasattr(RUN, "CAND_CAP"):                      # before #372 12e397a: a module constant, in built candidates
        cand_cap, cap_unit = RUN.CAND_CAP, "built_candidates"
        if not isinstance(cand_cap, int) or isinstance(cand_cap, bool):
            raise ValueError("SYSTEM's run/edv0.py has no integer CAND_CAP (got %r)" % (cand_cap,))
        if expect_cand_cap is not None and cand_cap != expect_cand_cap:
            raise ValueError("SYSTEM's CAND_CAP is %d, expected %d" % (cand_cap, expect_cand_cap))
    else:                                             # from 12e397a: a required run parameter, in charged checks
        import inspect
        prm = inspect.signature(RUN.Run.__init__).parameters.get("cand_cap")
        if prm is None or prm.default is not inspect.Parameter.empty:
            raise ValueError("SYSTEM's Run takes no required cand_cap and has no CAND_CAP")
        if not isinstance(expect_cand_cap, int) or isinstance(expect_cand_cap, bool) or expect_cand_cap < 1:
            raise ValueError("SYSTEM's cap is a run parameter: give expect_cand_cap, the registered cap (got %r)"
                             % (expect_cand_cap,))
        cand_cap, cap_unit = expect_cand_cap, "checks"

    def bound(proto):
        """A Run instance made WITHOUT Run.__init__ (no store, no log, no gate), carrying only ad, seed and labels:
        SYSTEM's own methods (operator_candidates, edit, plan, dev_check) run unmodified on it, and any attribute
        __init__ would have set and these methods start to read raises AttributeError instead of taking a default."""
        r = object.__new__(RUN.Run)
        r.ad, r.seed, r.labels, r.cap = proto, seed, labels, cand_cap
        r.checks, r._wkeys, r.cur = {}, set(), None    # 12e397a attributes; none of the bound methods charges
        r.localize_mode = "add"                          # fd8ca60; the bound methods do not localize
        r.use_length_knowledge = True                    # e011436: length knowledge is in the shared adapter.acquire
        if loc_widen != "none":                          # PR C: Run.localize widens every localised site by this rule
            r.loc_widen = loc_widen
        return r

    def extra(gap, knowledge, proto):
        out = RUN.Run.operator_candidates(bound(proto), gap, knowledge)[0]
        return out

    def plan(gap, proto):
        return RUN.Run.plan(bound(proto), gap)

    dev_check = None
    if hasattr(RUN.Run, "dev_check"):
        def dev_check(artifact, gap, proto):
            return RUN.Run.dev_check(bound(proto), artifact, gap)

    class _GuardLog(object):
        """Stands in for Run.store in the bound evidence call: records what SYSTEM would log (e.g. triage_guard)."""
        def __init__(self):
            self.records = []

        def append(self, *a):
            self.records.append(list(a))

    guard_log = _GuardLog()
    evidence = None
    if hasattr(RUN.Run, "evidence"):
        def evidence(gap, proto):
            """SYSTEM's own triage features (Run.evidence, with its entropy guard from #372 aef7542), unmodified."""
            r = bound(proto)
            r.cur, r.store = {}, guard_log
            return RUN.Run.evidence(r, {"id": getattr(RUN, "gap_key", gap_key)(gap), "m1": gap})

    submittable = getattr(RUN.Run, "submittable", None)   # #372 2177331, a staticmethod: f(dv) -> bool
    vacuous = getattr(getattr(RUN, "OP", None), "vacuous_diff", None)   # #372 48fe6d0: vacuous guards go last
    canonical = getattr(getattr(RUN, "S", None), "canonical", None)     # the store's canonical JSON (knowledge_hash)

    gap_inputs = None
    if hasattr(RUN.Run, "gap_inputs"):
        def gap_inputs(gap, proto):
            """SYSTEM's Run.gap_inputs (#372 fa50173): the gap's own input ids and bytes."""
            return RUN.Run.gap_inputs(bound(proto), gap)

    def extra_lib(gap, knowledge, proto):
        """SYSTEM's Run.operator_candidates in full: (operator candidates, library value frequencies `lib`)."""
        return RUN.Run.operator_candidates(bound(proto), gap, knowledge)

    localize = None
    if hasattr(RUN.Run, "localize"):
        def localize(gap, proto):
            """SYSTEM's Run.localize (family sites first; mode "add"), unmodified: returns the localized M1 gap and what
            SYSTEM's round keeps in self.cur (family_sites, unsupported_family) plus the record it would log."""
            r = bound(proto)
            gid = getattr(RUN, "gap_key", gap_key)(gap)
            log = _GuardLog()
            r.cur, r.store = {"gap": gid}, log
            m1 = RUN.Run.localize(r, gap, gid)
            return m1, {"family_sites": r.cur.get("family_sites") or [], "unsupported_family": r.cur.get("unsupported_family"),
                        "log": log.records}

    OP_, LZ_ = getattr(RUN, "OP", None), getattr(RUN, "LZ", None)
    sys_order = None
    if OP_ is not None and hasattr(OP_, "order_score"):
        def sys_order(cands, lib, family_sites, unsupported_family, history, m1):
            """SYSTEM's Run.acquire order score per candidate (run/edv0.py, the order_candidates lambda): routed first,
            vacuous last, family-site rank, then OP.order_score(history, ev_kind) = conditional admit rate x 1e6 + lib_freq.
            `history` is FROZEN for the arms (no carry). Returns [(score, lib_freq, routed, family_site_rank, vacuous)]."""
            sc = OP_.order_score(list(history or []), RUN.ev_kind(m1))
            nfs = len(family_sites) + 1
            out = []
            for c in cands:
                meta = c.get("meta") or {}
                lf = meta["lib_freq"] if "lib_freq" in meta else (lib.get(str(meta.get("value")), 0) if meta.get("value") is not None else 0)
                routed = bool(unsupported_family) and c.get("template") == "library_register" and (
                    "[%s]" % unsupported_family) in str(meta.get("value"))
                rank = LZ_.site_rank(c["diff"], family_sites) if family_sites and LZ_ is not None else None
                vac = bool(OP_.vacuous_diff(c["diff"]))
                out.append(((1e17 if routed else 0) + (-1e18 if vac else 0) + (0 if rank is None else (nfs - rank) * 1e12)
                            + sc({"template": c.get("template"), "lib_freq": lf}), lf, routed, rank, vac))
            return out

    def keep(cand):
        """SYSTEM's withheld-labels filter (Run.acquire): label-sourced M2 candidates are dropped in that mode."""
        return not (labels == "withheld" and (cand.get("meta") or {}).get("value_source") == "labels")
    return {"extra": extra, "extra_lib": extra_lib, "localize": localize, "sys_order": sys_order,
            "plan": plan, "dev_check": dev_check, "keep": keep, "evidence": evidence, "guard_log": guard_log, "gap_inputs": gap_inputs,
            "submittable": submittable, "vacuous": vacuous, "canonical": canonical,
            "gap_key": getattr(RUN, "gap_key", None), "ev_kind": getattr(RUN, "ev_kind", None), "seed": seed, "labels": labels,
            "cand_cap": cand_cap, "cap_unit": cap_unit, "closure": closure, "loc_widen": loc_widen}


def system_operator_candidates(edv0_dir, seed):
    sysd = load_system(edv0_dir, seed)
    return sysd["extra"], sysd["closure"]


class GateTimeout(Exception):
    """The learner view did not arrive in time. The run is INCONCLUSIVE; it is never a rejection (CF item 3)."""


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class EvoShim(object):
    def __init__(self, proto, gate, order=None, extra_candidates=None, gate_timeout_s=600.0, poll_s=0.5,
                 cluster_of=None, clock=time.sleep, plan=None, system=None, expect_m1_vocabulary=None,
                 arm_localize=False, sys_history=None, now=time.monotonic):
        self.p, self.g = proto, gate
        # PI ruling 05:23Z: the arms get SYSTEM's own localize family sites (Run.localize), so arms and SYSTEM search the
        # same move space; `arm_localize` is decided by the caller per labels mode. sys_history: the FROZEN development
        # history SYSTEM's order_score conditions on (STATIC-SYSTEM-ORDER); never updated during a run.
        self.arm_localize = bool(arm_localize)
        self.sys_history = list(sys_history or [])
        self.localize = self.extra_lib = self.sys_order = None
        self.loc_info = {}                      # per item: n_family_sites, unsupported_family, localize log (SYSTEM's record)
        self.order = order                      # the key holder's fixed presentation order (list of gap ids), or None
        self.extra = extra_candidates
        self.timeout, self.poll, self._sleep = gate_timeout_s, poll_s, clock
        self.now = now                          # the void wait is wall-clock (PI F1, 2 Dec), never a count of polls
        self.gap_key = gap_key                  # replaced by SYSTEM's own run.edv0.gap_key / ev_kind when system= is given
        self.cluster_of = cluster_of or ev_kind
        self.plan = plan                        # SYSTEM's Run.plan via load_system (CF ruling: same plan for all arms)
        self.system_seed = self.system_cand_cap = None
        self.dev_check = self.keep = self.evidence = self.gap_inputs = self.submittable = None
        self.vacuous = self.canonical = None
        self.item_info = {}                     # per item: knowledge_sha256, list sizes, n_vacuous_last (logged)
        self.system_list = {}                   # per item: SYSTEM's pre-truncation list [(candidate_id, diff)], in order
        self.expect_m1_vocabulary, self.m1_vocabulary = expect_m1_vocabulary, None   # SYSTEM's M1 mode ("exact")
        if system is not None:                  # the dict load_system returns: binds operators, plan, seed and cand_cap
            if extra_candidates is not None or plan is not None:
                raise ValueError("give either system= or extra_candidates/plan, not both")
            self.extra, self.plan = system["extra"], system["plan"]
            self.extra_lib, self.sys_order = system.get("extra_lib"), system.get("sys_order")
            self.localize = system.get("localize") if self.arm_localize else None
            if system.get("loc_widen", "none") != "none" and not self.arm_localize:
                raise ValueError("loc_widen %r acts in SYSTEM's Run.localize: the arms need arm_localize" % system["loc_widen"])
            if self.arm_localize and self.localize is None:
                raise ValueError("arm_localize needs SYSTEM's Run.localize, which this edv0 tree does not have")
            self.dev_check, self.keep = system.get("dev_check"), system.get("keep")
            self.evidence = system.get("evidence")      # SYSTEM's Run.evidence: the arms triage on SYSTEM's features
            self.gap_inputs = system.get("gap_inputs")
            self.submittable = system.get("submittable")
            self.vacuous, self.canonical = system.get("vacuous"), system.get("canonical")
            if system.get("gap_key") is not None:  # item ids must be SYSTEM's gap ids (log joins, plan seeds)
                self.gap_key = system["gap_key"]
            if system.get("ev_kind") is not None and cluster_of is None:
                self.cluster_of = system["ev_kind"]
            self.system_seed, self.system_cand_cap = system["seed"], system["cand_cap"]
        self._know, self._art, self._dev = {}, {}, {}
        self.dev_timeout_log = []               # (item id, edit, timed out) per dev check, taken AT the check (census only)
        self._cpu_acq, self._cpu_t0 = {}, {}
        self._base = {}
        self._nreq = 0
        self.rerun_log = []                     # raw rerun verdicts (RECHECK-WITNESS)
        self.witnesses_seen = []                # dev_verify witnesses with the candidate site (development witness store)

    # items, in the one fixed presentation order
    def items(self):
        rep = self.p.observe()
        self.m1_vocabulary = (rep.get("adapter") or {}).get("m1_vocabulary")
        if self.expect_m1_vocabulary is not None and self.m1_vocabulary != self.expect_m1_vocabulary:
            raise ValueError("adapter m1_vocabulary %r, SYSTEM's is %r" % (self.m1_vocabulary, self.expect_m1_vocabulary))
        gaps = list(rep["gaps"])
        by = {self.gap_key(g): g for g in gaps}
        if getattr(self, "m1_gap_ids", None) is None:
            self.m1_gap_ids = sorted(by)        # the dev set: every M1 gap of the traffic, before any --only-gaps
        ids = list(self.order) if self.order is not None else [self.gap_key(g) for g in gaps]   # M1 report order, as SYSTEM
        def feats(g):
            if self.evidence is not None:
                return self.evidence(g, self.p)
            return {k: v for k, v in self.p.evidence(g).items() if k != "family_hint"}   # as SYSTEM's Run.evidence
        return [{"id": i, "evidence": feats(by[i]),
                 "cluster": self.cluster_of(by[i]), "_gap": by[i]} for i in ids if i in by]

    def _refresh(self, item):
        """Re-observe on the current (as-admitted) tree; keep the first-seen gap if it no longer shows."""
        cur = {self.gap_key(g): g for g in self.p.observe()["gaps"]}
        if item["id"] in cur:
            item["_gap"] = cur[item["id"]]
        return item["_gap"]

    def _m1(self, item):
        """The M1 gap SYSTEM's later stages see: localized (SYSTEM's Run.localize) when arm_localize, else as observed."""
        return item.get("_m1") or item["_gap"]

    def _knowledge(self, item):
        if item["id"] not in self._know:
            t0 = _cpu()
            self._know[item["id"]] = list(self.p.acquire(self._m1(item)) or [])
            self._cpu_acq[item["id"]] = _cpu() - t0
        return self._know[item["id"]]

    def candidates(self, item):
        self._cpu_t0[item["id"]] = _cpu()
        gap = self._refresh(item)
        loc = {"family_sites": [], "unsupported_family": None}
        if self.localize is not None:               # as SYSTEM's round: localize before acquire/candidates/plan/dev check
            gap, loc = self.localize(gap, self.p)
            item["_m1"] = gap
            self.loc_info[item["id"]] = {"n_family_sites": len(loc["family_sites"]), "unsupported_family": loc["unsupported_family"],
                                         "n_sites": len(gap.get("sites") or []), "log": loc.get("log")}
        know = self._knowledge(item)
        raw = list(self.p.candidates(gap, know) or [])
        lib = {}
        if self.extra_lib is not None:              # SYSTEM's Run.acquire: operators after M2, deduped against M2 by diff
            ops, lib = self.extra_lib(gap, know, self.p)
            m2 = {c["diff"] for c in raw}
            raw += [c for c in (ops or []) if c["diff"] not in m2]
        elif self.extra is not None:
            m2 = {c["diff"] for c in raw}
            raw += [c for c in (self.extra(gap, know, self.p) or []) if c["diff"] not in m2]
        if self.keep is not None:                   # then SYSTEM's withheld-labels filter
            raw = [c for c in raw if self.keep(c)]
        self.system_list[item["id"]] = [(c.get("candidate_id"), c["diff"]) for c in raw]
        info = {"n_knowledge": len(know), "n_list": len(raw)}
        if callable(getattr(self.p, "tree_id", None)):
            info["tree_id"] = self.p.tree_id()      # the detector this list was built on (moves after an admission)
        ksha = getattr(sys.modules.get(type(self.p).__module__), "knowledge_sha256", None)   # the adapter's asserted hash
        sup = [k for k in know if k.get("provenance") == "supplied"]
        if callable(ksha):
            info["knowledge_sha256"], info["knowledge_sha256_fn"] = ksha(know), "adapter.knowledge_sha256"
            info["supplied_knowledge_sha256"] = ksha(sup)
        elif self.canonical is not None:
            info["knowledge_sha256"] = hashlib.sha256(self.canonical(know).encode()).hexdigest()
            info["knowledge_sha256_fn"] = "core.store.canonical"
            info["supplied_knowledge_sha256"] = hashlib.sha256(self.canonical(sup).encode()).hexdigest()
        scores = (self.sys_order(raw, lib or {}, loc["family_sites"], loc["unsupported_family"], self.sys_history, gap)
                  if self.sys_order is not None else [None] * len(raw))
        info["localized"] = self.localize is not None
        info.update({k: v for k, v in self.loc_info.get(item["id"], {}).items() if k != "log"})
        out, seen = [], set()
        for pos, (c, so) in enumerate(zip(raw, scores)):
            meta = c.get("meta") or {}
            edit = meta.get("edit") or c["diff"]
            if edit in seen:
                continue
            seen.add(edit)
            consts = meta.get("constants")
            if consts is None:
                consts = [meta["value"]] if meta.get("value") is not None else []
            atoms = meta.get("atoms", 1)          # the adapter gives the list of atom templates; the arms use the count
            out.append({"edit": edit, "kind": str(c.get("template") or meta.get("kind") or "unknown"),
                        "atoms": len(atoms) if isinstance(atoms, (list, tuple)) else int(atoms), "site": str(meta.get("site", meta.get("line", ""))),
                        "constants": [str(v) for v in consts],
                        "vacuous": bool(self.vacuous(c["diff"])) if self.vacuous is not None else False,
                        "_diff": c["diff"], "_id": c.get("candidate_id"), "_pos": pos,
                        "sys_score": None if so is None else so[0], "lib_freq": None if so is None else so[1],
                        "routed": None if so is None else so[2], "family_site_rank": None if so is None else so[3]})
        info["n_vacuous_last"] = sum(1 for c in out if c["vacuous"])
        info["n_arm_candidates"] = len(out)
        self.item_info[item["id"]] = info
        return out

    def spec_constants(self, item):
        """Supplied spec constants of the gap's family. The freeze-head adapter emits no "spec_constant" records; its
        supplied knowledge carries the PROTOCOLS.md sentences naming the family ("documentation", from the supplied file
        whose sha the counted setting asserts). The declared, pre-fixed extraction (SPEC_NUM_RE) takes every hex or
        decimal integer literal of those sentences, as decimal and as 0x-hex, so either spelling in a candidate matches."""
        vals, recs = set(), []
        for k in self._knowledge(item):
            if k.get("kind") == "documentation" and k.get("provenance") == "supplied":
                recs.append(k)
                txt = (k.get("payload") or {}).get("text") if isinstance(k.get("payload"), dict) else None
                for tok in SPEC_NUM_RE.findall(txt or ""):
                    n = int(tok, 16) if tok.lower().startswith("0x") else int(tok)
                    vals.update((str(n), hex(n)))
            if k.get("kind") == "spec_constant" and k.get("provenance") == "supplied":
                p = k.get("payload")
                for v in (p if isinstance(p, list) else [p.get("value") if isinstance(p, dict) else p]):
                    if v is not None:
                        vals.add(str(v))
        self.item_info.setdefault(item["id"], {}).update(
            spec_records_sha256=_sha(json.dumps(recs, sort_keys=True)), n_spec_records=len(recs),
            spec_constants=sorted(vals))
        return vals

    def layout_ok(self, item, cand):
        """None = "not available" (the adapter has no supplied field layouts): the runner then makes no layout check."""
        f = getattr(self.p, "layout_ok", None)
        if f is None:
            return None
        r = f(item["_gap"], cand)
        return None if r is None else bool(r)

    def build(self, cand):
        r = self.p.build(cand["_diff"])
        if r.get("ok"):
            self._art[cand["edit"]] = r
        return bool(r.get("ok"))

    def dev_verify(self, item, cand):
        art = self._art[cand["edit"]]["artifact"]
        if self.dev_check is not None:               # SYSTEM's own sequence (plan, cheap dev check first, then Go tests)
            r = self.dev_check(art, self._m1(item), self.p)
        else:
            m1 = self._m1(item)
            obs = self.plan(m1, self.p) if self.plan is not None else None
            r = self.p.dev_verify(art, m1, observations=obs) if obs is not None else self.p.dev_verify(art, m1)
        self._dev[cand["edit"]] = r
        self.dev_timeout_log.append((item["id"], cand["edit"], self.dev_timed_out(item, cand)))
        gin = self.gap_inputs(item["_gap"], self.p) if self.gap_inputs is not None else set()
        for w in r.get("witnesses") or []:
            in_gap = bool(w.get("in_gap") or w.get("input_hex") in gin or w.get("input_id") in gin)
            self.witnesses_seen.append(dict(w, site=cand["site"], gap=item["id"], in_gap=in_gap,
                                            candidate_edit_sha256=_sha(cand["edit"])))
        return r.get("verdict", "UNKNOWN")

    def item_meta(self, item):
        """Logged on the item's generate event: knowledge_sha256 (SYSTEM's knowledge_hash), n_vacuous_last, sizes."""
        return dict(self.item_info.get(item["id"], {}))

    def acquisition_cpu(self, item):
        """CPU of this gap's knowledge acquisition (the adapter's M2 run), measured around acquire()."""
        return round(self._cpu_acq.get(item["id"], 0.0), 6)

    def dev_timed_out(self, item, cand):
        """True iff this candidate's dev check hit the shared adapter's replay timeout (its trace key "replay_timeout", the
        key SYSTEM's _scan counts for --replay-timeout-budget). Read only by the runner when that budget is on."""
        return bool(((self._dev.get(cand["edit"]) or {}).get("trace") or {}).get("replay_timeout"))

    def dev_submittable(self, cand):
        """SYSTEM's Run.submittable on this candidate's dev result when bound; else verdict == VALID."""
        r = self._dev[cand["edit"]]
        if self.submittable is not None:
            return bool(self.submittable(r))
        return r.get("verdict") == "VALID"

    def adapter_meta(self):
        f = getattr(self.p, "run_meta", None)
        return f() if callable(f) else None

    def submit(self, item, cand):
        art = self._art[cand["edit"]]
        self._nreq += 1
        # at most 40 characters (SYSTEM's are "r%04d-" + 20): the gate backend derives job ids such as <rid>-parent-test-2
        # and the broker refuses ids over 64 ("broker ValueError: bad rid"; isolated-gate dry run, 1 Dec)
        req = {"request_id": "a%04d-%s" % (self._nreq, _sha("arm:%d:%s:%s" % (self._nreq, item["id"], cand["edit"]))[:34]),
               "gap_id": item["id"], "parent_tree": self.p.tree_id(), "diff": cand["_diff"],
               "artifact_sha256": art.get("artifact_sha256"),
               "dev_trace_sha256": _sha(json.dumps(self._dev.get(cand["edit"], {}).get("trace"), sort_keys=True)),
               "economics": self._economics(item, cand, art)}
        rid = self.g.submit(req)
        t0 = self.now()
        while True:
            r = self.g.result(rid, self.poll)
            if r is not None:
                econ = r.get("economics") if isinstance(r.get("economics"), dict) else {}
                return {"accept": bool(r.get("accept")), "reason_class": r.get("reason_class"),
                        "gate_cpu_s": r.get("gate_cpu_s", econ.get("gate_cpu_s"))}
            waited = self.now() - t0
            if waited >= self.timeout:
                raise GateTimeout("no learner view for %s after %.0f s: run is INCONCLUSIVE" % (rid, waited))
            self._sleep(self.poll)

    def _economics(self, item, cand, art):
        tr = (self._dev.get(cand["edit"]) or {}).get("trace") or {}
        perf = self.p.perf(art["artifact"]) if callable(getattr(self.p, "perf", None)) else {"error": "no perf"}
        return {"acquisition_cpu_s": round(self._cpu_acq.get(item["id"], 0.0), 6),
                "discovery_cpu_s": round(_cpu() - self._cpu_t0.get(item["id"], _cpu()), 6),
                "dataplane_perf": perf,
                "capability_value": {k: tr.get(k) for k in ("gain", "harm", "collisions", "regressions", "fn_heldout")}}

    def admit(self, item, cand):
        self.p.admit(cand["_diff"])

    def witness_base(self):
        """Build the current detector once per tree (the runner counts this as a build check)."""
        tid = self.p.tree_id()
        if tid not in self._base:
            self._base[tid] = self.p.build("")
        return bool(self._base[tid].get("ok"))

    def rerun_witness(self, w):
        """True if witness w still fails on the current detector. PR #376 (738d5cb or later) rerun(witness, artifact)
        takes the artifact PATH: VALID = expected projection, INVALID = still differs (abstentions included), UNKNOWN =
        the replay failed. Only INVALID counts as still failing; the raw verdict is kept in rerun_log."""
        tid = self.p.tree_id()
        if tid not in self._base:
            self.witness_base()
        base = self._base[tid]
        if not base.get("ok"):
            self.rerun_log.append({"witness": w.get("id"), "verdict": "NO_BASE_BUILD"})
            return False
        v = self.p.rerun(w, base["artifact"])
        self.rerun_log.append({"witness": w.get("id"), "tree": tid, "verdict": v})
        return v == "INVALID"
