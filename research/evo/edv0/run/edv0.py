"""EDv0 run driver: the generic core (core/) wired to a protocol adapter (INTERFACE.md section 2) and the admission gate
(section 3). Learner side only: it never reads the gate's files, only the learner view.

One round = observe the current isolated detector -> take the first gap not tried yet (M1 rank order) -> core.Loop.step:
  triage -> acquire (adapter.acquire, M2 candidates + operators, ordered by conditional frequency, never eliminated;
  for each candidate in order: build -> recheck stored failure witnesses FIRST -> dev_verify on development traffic, with a
  boundary-aware share of the observations) -> core recheck of the chosen candidate -> verify = the gate's accept bit ->
  knowledge only on VALID -> adapter.admit(diff) -> re-observe.
Every gap gets an `attempt` record naming the stage where it stopped and an `econ` record with the four fields apart.
Stop rule: two gaps in a row (among gaps triaged missing_capability) admitted by the REAL gate, then replay(log) must give
back the same admitted set. A stub gate run is labelled and never satisfies the stop rule.
The economics module only logs; its decision is OFF (DECIDE = False)."""
import difflib
import hashlib
import inspect
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from core import checker as C, loop as L, observe as O, store as S, triage as T   # noqa: E402
from run import contract as K, localize as LZ, operators as OP, route as RT, threshold as TS, timeout_site as TSITE, triage_group as TG


def knowledge_sha256(records):
    """The ONE asserted knowledge-equality hash: the protocol adapter's function when the adapter package is importable
    (it is in every real run); the identical definition (sha256 of core.store.canonical) for test adapters without it."""
    try:
        from adapter.protocol.adapter import knowledge_sha256 as f
    except ImportError:
        return hashlib.sha256(S.canonical(records).encode()).hexdigest()
    return f(records)   # noqa: E402

DECIDE = False          # the economics gate never decides in v0 (brief section 3; Lee 18:37Z point 4)
# The per-gap budget is a RUN PARAMETER in checks (prereg §5, CF 21:08Z): one candidate built and verified = 1 check, one
# witness recheck = 1 check, one M1 observation or probe = 1 check. It is a budget, not an eliminator: the whole order is logged.
# There is no module default; the driver passes the registered cap (and expect_cand_cap to assert it).


def cpu_s():
    a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime


def sha(obj):
    return hashlib.sha256((obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True)).encode("utf-8")).hexdigest()


RECORD_ONLY_TRACE_KEYS = ("chunk_wall_s",)   # HANG-3 timing: written to the ledger, never part of an evidence id


def trace_id(tr):
    """sha of a dev trace without its record-only timing keys (identical to sha(tr) when neither flag is on)."""
    return sha({k: v for k, v in tr.items() if k not in RECORD_ONLY_TRACE_KEYS})


def gap_key(g):
    """Stable identity of an M1 gap across re-observations: its input cluster and its current behaviour."""
    ids = sorted(g.get("input_cluster", {}).get("input_ids", []))
    return "G" + sha([ids, g.get("claimed_missing_capability", {}).get("behaviour_now", "")])[:16]


def ev_kind(g):
    ev = g.get("evidence") or [{}]
    return ev[0].get("kind", "")


def library_files(ad):
    """{clone-relative path: text} of the tree's non-test, non-vendor Go files: from the adapter if it offers them, else
    read from its clone_dir (go/internal only, the editable tree)."""
    if hasattr(ad, "library_files"):
        return ad.library_files()
    root = getattr(ad, "clone_dir", None)
    if not root:
        return {}
    out = {}
    for d, _, fs in os.walk(os.path.join(root, "go", "internal")):
        for f in fs:
            if f.endswith(".go") and not f.endswith("_test.go") and "/vendor/" not in d and "/testdata" not in d:
                p = os.path.join(d, f)
                with open(p, encoding="utf-8") as fh:
                    out[os.path.relpath(p, root)] = fh.read()
    return out


def needs_probe(sites, margin=0.1):
    """Localization: buy one intermediate observation only when the two most plausible sites are within `margin` of each
    other AND choosing between them changes the next action (they sit in different files, so the candidate sets differ).
    Returns the two sites to tell apart, or None."""
    ss = sorted(sites, key=lambda s: -float(s.get("confidence") or 0))
    if len(ss) < 2 or float(ss[0].get("confidence") or 0) - float(ss[1].get("confidence") or 0) > margin:
        return None
    if ss[0]["file"] == ss[1]["file"]:
        return None
    return [ss[0], ss[1]]


CONTRACT_RANK = {"contract_disagreement": 0, "stage_failure": 1, "no_contract": 1, "expected_abstention": 2, "agreement": 3}


def contract_summary(obs):
    """One label per gap: contract_disagreement if more than half of its observations disagree with an applicable
    assertion; no_contract if most have no applicable assertion (insufficient evidence); else the majority class."""
    classes = [K.classify(o)[0] for o in obs]
    if not classes:
        return "no_contract"
    if classes.count("contract_disagreement") * 2 > len(classes):
        return "contract_disagreement"
    top = max(K.CLASSES, key=classes.count)
    return "no_contract" if top == "insufficient_evidence" else top   # stage_failure stays its own label


def rank_by_contract(gaps, observations=None):
    """ORDER gaps by their contract label (disagreement, then no contract, then expected abstention, then agreement);
    never drops one: filters order, they never eliminate (PI, 21:01Z). Ties keep M1's rank order."""
    labelled = [(g, contract_summary(observations(g)) if observations else "no_contract") for g in gaps]
    return sorted(labelled, key=lambda gc: CONTRACT_RANK[gc[1]])


def is_plain_reject(reason_class):
    """True for a gate REJECT that lets the gap go on down its list; False for "gate-halted" and any "error:*" class."""
    rc = str(reason_class or "")
    return rc != "gate-halted" and not rc.startswith("error:")



def go_runs(go):
    """1 when a dev check ran the Go tests (any result but skipped), 0 when it did not, None when the trace cannot say."""
    if isinstance(go, dict):
        go = go.get("result")
    if go is None:
        return None
    return int(go not in ("skipped", "off"))

GAP_KINDS = ("none", "whole_family")


class GateTimeoutVoid(Exception):
    """A gate view did not arrive in time. The gate may still decide later and move D_k without the run knowing, so the run is
    VOID: it stops at once and run_end says "inconclusive: gate timeout" (CF option 2, PI 02:33Z). Same rule for every arm."""

    def __init__(self, request_id, gap):
        Exception.__init__(self, request_id)
        self.request_id, self.gap = request_id, gap


class Run(object):
    def __init__(self, adapter, gate, log_path, cand_cap, seed=0, labels="supplied", expect_cand_cap=None, localize="add",
                 length_knowledge=True, expect_m1_arm=None, gate_worst_case_s=None, after_reject="continue",
                 witness_order="dev_first", witness_store="live", threshold_search=False,
                 threshold_scope="localized", threshold_status=False, threshold_timeout=60, probe_triage=False, route_search=False, typed_admission=False, meters=False,
                 typed_exact_builds=0, config_hint=None, triage_group=False, floor_acquire=None, replay_timeout_budget=None, loc_widen="none",
                 d0_signal_record=False, replay_call_cap=None, timeout_site=False,
                 parent_relative_cap=False, chunk_walls=False, gap_kind="none", candidate_hook=None, learner_strip=None, synth="off",
                 dev_projection="serve"):
        """labels: "supplied" (reference labels may feed construction) or "withheld" (every supplied reference_label is
        dropped before construction; family names can then come only from the loop's own acquisition)."""
        assert labels in ("supplied", "withheld")
        assert localize in ("add", "reorder", "off")   # "reorder": the PI's dev-only ablation (M1 sites reordered, none added)
        self.localize_mode = localize
        if loc_widen not in LZ.WIDEN_RULES:
            raise ValueError("loc_widen %r not in %r" % (loc_widen, LZ.WIDEN_RULES))
        self.loc_widen = loc_widen   # dev-only opt-in (build sprint 1, PR C); "none" = today's localization, byte-identical
        if gap_kind not in GAP_KINDS:
            raise ValueError("gap_kind %r not in %r" % (gap_kind, GAP_KINDS))
        self.learner_strip = dict(learner_strip) if learner_strip else None   # VS-1, dev-only, record-only: counts of the learner-side strip
        self.gap_kind = gap_kind   # VS-1, dev-only, record-only: "whole_family" = the D0 lacks one family's rules entirely
        # VS-1, dev-only: externally supplied candidate diffs (a synthesis stub or manual hook until SYNTH-1), tried first on every
        # gap through the same build, dev check, recheck and gate as any candidate; None = off, byte-identical
        self.candidate_hook = [dict(h) for h in candidate_hook] if candidate_hook else None
        # SYNTH-1 (dev-only opt-in, SYNTH0_DESIGN rev 0.6): candidates compiled from the gap's acquired STRUCT-0 records by the
        # shared profile/1 compiler; "after" = after the existing list, "first" = before it (record-only order). "off" = byte-identical
        if synth not in ("off", "after", "first", "auto"):
            raise ValueError("synth %r not in ('off', 'after', 'first', 'auto')" % (synth,))
        if synth in ("after", "first") and getattr(gate, "timeout_s", None) is not None:
            raise ValueError("synth %r is dev-only: only 'auto' is allowed with the isolated gate (a counted run)" % synth)
        self.synth = synth
        # dev-only opt-in: what dev_verify reads (adapter.dev_projection); "engine" = the engine's final observation, which keeps a
        # label with no catalog entry. Refused with the isolated gate (a counted run). "serve" = nothing changes.
        if dev_projection not in ("serve", "engine"):
            raise ValueError("dev_projection %r not in ('serve', 'engine')" % (dev_projection,))
        if dev_projection != "serve" and getattr(gate, "timeout_s", None) is not None and synth != "auto":
            raise ValueError("dev_projection 'engine' with the isolated gate (a counted run) only together with synth 'auto'")
        if synth == "auto" and getattr(gate, "timeout_s", None) is not None and dev_projection != "engine":
            raise ValueError("synth 'auto' with the isolated gate (a counted run) needs dev_projection 'engine' (CF Q1 ruling)")
        self.dev_projection = dev_projection
        assert after_reject in ("continue", "stop")   # "stop": the 84cab5c behaviour (one gate submission per gap), for comparison
        self.after_reject = after_reject
        assert witness_order in ("dev_first", "recheck_first")   # Option B (Lee 2 Dec 19:44Z); "recheck_first" = the f0de126 order
        assert witness_store in ("live", "frozen")   # "frozen": dev-only comparison hook (spec v5 B4a); no witness is stored
        self.witness_order, self.witness_store = witness_order, witness_store
        if getattr(gate, "timeout_s", None) is not None and (witness_order, witness_store) != ("dev_first", "live"):
            # CF on #396: a counted (isolated-gate) run uses Option B with a live store; a frozen store would silently drop witnesses
            raise ValueError("an isolated-gate run needs witness_order dev_first and witness_store live, not %r/%r" % (witness_order, witness_store))
        # threshold search (run/threshold.py): one probe build + replay of the gap's positives (1 check) proposes bound and
        # accepted-value edits at rejecting guards the positives contradict; they go first in the order (after routing).
        # Off by default: the frozen behaviour (freeze head 3cf192d) is unchanged unless a run asks for it.
        self.threshold_search = bool(threshold_search)
        # PR A (opt-in, default off = byte-identical): record the per-input probe status (hit / no-hit / TIMEOUT) and set the
        # per-input probe replay timeout (seconds; 60 is the earlier fixed value)
        self.threshold_status = bool(threshold_status) and self.threshold_search
        self.threshold_timeout = int(threshold_timeout)
        # scope "tree": the probe instruments every eligible guard of the editable tree (one build either way), so a site the
        # localiser missed is found by the positives themselves; only SUSPECT terms (run/threshold.py) give proposals
        assert threshold_scope in ("localized", "tree")
        self.threshold_scope = threshold_scope
        self.probe_triage = bool(probe_triage) and self.threshold_search   # needs the search; dev-only opt-in, see evidence()
        # route search (run/route.py, dev-only opt-in, needs the threshold probe): `return "F"` route lines swapped to the gap's
        # family when a suspect guard sits in a function naming F; ordered with the threshold candidates
        self.route_search = bool(route_search) and self.threshold_search
        # typed admission (record-only, dev): for an admitted threshold edit, the negatives ride on the probe's own replay and
        # a `typed_admission` record says EXACT-on-dev (R) / CLASS / abstain. It never touches admission, order or stopping.
        self.typed_admission = bool(typed_admission) and self.threshold_search
        self._typing = {}   # gap -> {"terms", "by_diff", ...}; kept off self.cur (cur is logged with the attempt)
        # typed_exact_builds (dev-only, record-only, needs typed_admission): after an admission, up to N extra builds of the
        # admitted guard at the constant that lets one negative through, each with a dev replay against the admitted tree.
        # A negative binds only if letting it through changes a correct answer; the claim with those builds is recorded
        # beside the one-replay claim. Uncharged (the cap and the loop are unchanged), every build and replay metered.
        self.typed_exact_builds = int(typed_exact_builds or 0) if self.typed_admission else 0
        # config_hint (OBS-1 step B, dev-only opt-in): the record of the frozen config/hint traffic the adapter replays with its
        # session options (rows, sha256, holdout overlap 0); logged in run_start only when set. Charges and the cap are unchanged.
        self.config_hint = dict(config_hint) if config_hint else None
        # triage_group (TRIAGE-1 step 1, dev-only opt-in, record-only): for a gap under the triage floor, one uncharged,
        # metered probe build of the tree tells which other gaps of the same M1 report the same guard terms reject
        # (run/triage_group.py, group key fixed there). A `triage_group` record says whether it would pass the floor if
        # the unit were a merged group. Triage, admission, ordering and the cap are unchanged; off: nothing is written.
        self.triage_group = bool(triage_group)
        self._tg_cache = {}
        # floor_acquire (FLOOR-1, PLAN_FLOOR1.md rev 2, dev-only opt-in, record-only): {"variant": "A"|"B", "base_artifact",
        # "traffic", "outdir"}. Once per tree, gaps under the triage floor seed run/floor_acquire.py's generator (oracle-labelled
        # acquisition, R); a second M1 + triage on corpus + kept rows is written as a `floor_acquire` record. Triage, admission,
        # ordering, stopping and the cap never see the kept rows; its replays and builds are on the record, never charged.
        self.floor_acquire = dict(floor_acquire) if floor_acquire else None
        self._fa_done = set()
        # meters (dev-only opt-in, plan rev 2 step 2): what each charged check costs (builds, replays, observed values, gate
        # bits, go test runs) in a separate `meters` key of the charge record, plus a per-gap `meters` record. Charge totals,
        # the cap arithmetic and every existing key are unchanged; off: nothing new is written.
        # Labels: observed_values is a PROXY (= replays) except for the threshold probe (values the probe printed);
        # m1_observation replays are ASSUMED (= dev traffic size); the gate's own builds/replays and the adapter's
        # between-sites probe are None (UNMETERED, counted in unmetered_events), so any total is a LOWER BOUND while
        # unmetered_events > 0. Do not quote a cost per admission from these without that.
        self.meters = bool(meters)
        self._meters = {}
        # replay_timeout_budget (BUILD SPRINT 1 PR B, dev-only opt-in): after N candidate dev replays of one gap hit the replay
        # timeout, that gap stops (stage "timeout_budget", status TIMEOUT_BUDGET) and the run goes on to the next gap; the
        # continuation after a gate REJECT stops too. Every check already charged stays charged; the cap is unchanged.
        # None (default): the frozen behaviour, nothing new is written.
        if replay_timeout_budget is not None and (not isinstance(replay_timeout_budget, int) or replay_timeout_budget < 1):
            raise ValueError("replay_timeout_budget must be a positive int or None")
        self.replay_timeout_budget = replay_timeout_budget
        # replay_call_cap (dev-only opt-in, SELECTED-ON from the g05 census): seconds per replay CALL (a chunk of up to 400 inputs) of the
        # dev check; a call over the cap raises TimeoutExpired as the 300 s default does (a failed, charged check). None = off.
        if replay_call_cap is not None and (not isinstance(replay_call_cap, int) or isinstance(replay_call_cap, bool) or replay_call_cap < 1):
            raise ValueError("replay_call_cap must be a positive int or None")
        self.replay_call_cap = replay_call_cap
        # timeout_site (HANG-2, dev-only opt-in, record-only): the "replay_timeout" row gains an "edit_site" key with static AST
        # facts about where the edit sits (run/timeout_site.py); run_start gets "edit_site": true. Nothing reads either. The key
        # was not named timeout_* because dev_gaps/ledger_norm.py then dropped every key matching ^time (narrowed 14 Dec to an
        # explicit list). False (default): nothing new is written.
        self.timeout_site = TSITE.Recorder(adapter.file_text) if timeout_site else None
        # HANG-3 (dev-only opt-ins, step12/HANG3_PLAN.md rev 1; SELECTED-ON): parent_relative_cap caps each replay call of the dev
        # check's candidate projection at min(300, max(10, 20 x the parent's wall on that call)); chunk_walls only records the
        # candidate projection's per-call walls (implied by parent_relative_cap). Both off (default): nothing changes.
        if parent_relative_cap and replay_call_cap is not None:
            raise ValueError("parent_relative_cap and replay_call_cap are mutually exclusive")
        self.parent_relative_cap, self.chunk_walls = bool(parent_relative_cap), bool(chunk_walls)
        # d0_signal_record (dev-only opt-in, record-only; WITHHELD SIGNAL census follow-up): once per tree, right after M1's
        # observation, one `d0_signals` record with the label-free signals (a) crash/timeout, (c1), (c2) of FIXED_RULES_ADDENDUM1
        # per M1 gap and for the whole set, from the adapter's own raw replay (adapter.signal_flags). Uncharged and metered; triage,
        # order, admission, stopping, charges and the cap never read it. Off: nothing is called and nothing is written.
        self.d0_signal_record = bool(d0_signal_record)
        self._signal_trees = set()
        self.use_length_knowledge = bool(length_knowledge)   # False: the CF's dev-only ablation (with localize="off")
        if not isinstance(cand_cap, int) or cand_cap < 1:
            raise ValueError("cand_cap must be a positive int (checks per gap)")
        if expect_cand_cap is not None and expect_cand_cap != cand_cap:
            raise ValueError("cand_cap %r differs from the registered cap %r" % (cand_cap, expect_cand_cap))
        meta = adapter.run_meta() if hasattr(adapter, "run_meta") else None
        vocab = (meta or {}).get("m1_vocabulary", getattr(adapter, "m1_vocab", None))
        m1_arm = (meta or {}).get("m1_arm", getattr(adapter, "m1_arm", None))
        if vocab is not None and vocab != "exact":   # PI 01:44Z: every counted arm reads M1 with the exact vocabulary
            raise ValueError("m1_vocabulary %r is not 'exact'" % (vocab,))
        if expect_m1_arm is not None and m1_arm != expect_m1_arm:
            raise ValueError("m1_arm %r differs from the registered %r" % (m1_arm, expect_m1_arm))
        gate_timeout_s = getattr(gate, "timeout_s", None)
        if gate_timeout_s is not None:   # PI 02:33Z: the wait is at least 2x the gate lane's measured worst case, or no run
            if gate_worst_case_s is None or gate_worst_case_s <= 0:
                raise ValueError("a gate wait needs the gate lane's measured worst case (gate_worst_case_s)")
            if gate_timeout_s < 2 * gate_worst_case_s:
                raise ValueError("gate timeout %r s is below 2 x the measured worst case %r s" % (gate_timeout_s, gate_worst_case_s))
        self.checks = {}
        self.ad, self.gate, self.cap, self.seed, self.labels = adapter, gate, cand_cap, seed, labels
        if self.replay_call_cap is not None:
            self.ad.replay_call_cap = self.replay_call_cap   # dev_verify's two projections only (adapter.dev_verify passes it); off = untouched
        if self.dev_projection != "serve":
            self.ad.dev_projection = self.dev_projection     # dev_verify's two projections only; off = untouched
        if self.parent_relative_cap:
            if not all(hasattr(self.ad, k) for k in ("PRC_K", "PRC_FLOOR", "PRC_MAX")):
                raise ValueError("parent_relative_cap needs an adapter with PRC_K, PRC_FLOOR and PRC_MAX")
            self.ad.parent_relative_cap = True    # dev_verify's candidate projection only; off = untouched
        if self.chunk_walls:
            self.ad.chunk_walls = True
        self.store = S.Store(log_path)
        self.log_path = log_path
        self.history = []        # [{gap, ev_kind, template, admitted, mech_class, cpu_s, closed}]
        self.cur = None
        self.loop = L.Loop(self.store, self.evidence, self.acquire, self.verify, rerun=self.rerun,
                           make_artifact=self.make_artifact)
        self.store.append("verification", "supplied", {"stage": "run_start", "gate": gate.kind, "adapter": type(adapter).__name__,
                                                       "tree": adapter.tree_id(), "cand_cap": cand_cap, "expect_cand_cap": expect_cand_cap, "budget_unit": "checks", "labels": labels, "localize": localize, "length_knowledge": bool(length_knowledge), "economics_decides": DECIDE,
                                                       "m1_vocabulary": vocab, "m1_arm": m1_arm, "expect_m1_arm": expect_m1_arm,
                                                       "adapter_meta": meta, "gate_timeout_s": gate_timeout_s, "gate_worst_case_s": gate_worst_case_s, "after_reject": after_reject,
                                                       "witness_order": witness_order, "witness_store": witness_store,
                                                       "threshold_search": bool(threshold_search), "threshold_scope": threshold_scope, "probe_triage": bool(probe_triage) and bool(threshold_search), "boundary_share": O.BOUNDARY_SHARE,
                                                       **({"threshold_status": True, "threshold_timeout_s": self.threshold_timeout} if self.threshold_status else {}),
                                                       **({"route_search": True} if self.route_search else {}),
                                                       **({"loc_widen": loc_widen} if loc_widen != "none" else {}),
                                                       **({"typed_admission": True} if self.typed_admission else {}),
                                                       **({"typed_exact_builds": self.typed_exact_builds} if self.typed_exact_builds else {}),
                                                       **({"config_hint": self.config_hint} if getattr(self, "config_hint", None) else {}),
                                                       **({"meters": True} if self.meters else {}),
                                                       **({"triage_group": True} if self.triage_group else {}),
                                                       **({"floor_acquire": self.floor_acquire["variant"]} if self.floor_acquire else {}),
                                                       **({"floor_independent_seeds": True} if self.floor_acquire and self.floor_acquire.get("independent") else {}),
                                                       **({"replay_timeout_budget": self.replay_timeout_budget} if self.replay_timeout_budget else {}),
                                                       **({"replay_call_cap_s": self.replay_call_cap} if self.replay_call_cap else {}),
                                                       **({"d0_signal_record": True} if self.d0_signal_record else {}),
                                                       **({"edit_site": True} if self.timeout_site else {}),
                                                       **({"parent_relative_cap": {"k": self.ad.PRC_K, "floor_s": self.ad.PRC_FLOOR, "max_s": self.ad.PRC_MAX}} if self.parent_relative_cap else {}),
                                                       **({"chunk_walls": True} if self.chunk_walls else {}),
                                                       **({"gap_kind": gap_kind} if gap_kind != "none" else {}),
                                                       **({"learner_strip": self.learner_strip} if self.learner_strip else {}),
                                                       **({"candidate_hook": [{"source": h.get("source"), "diff_sha256": sha(h["diff"])}
                                                                              for h in self.candidate_hook]} if self.candidate_hook else {}),
                                                       **({"synth": self.synth} if self.synth != "off" else {}),
                                                       **({"dev_projection": self.dev_projection} if self.dev_projection != "serve" else {})})

    # ---- core stages -------------------------------------------------------------------------------------------
    def evidence(self, gap):
        """Adapter features for triage, unchanged except family_hint. The rule that high entropy alone never labels a gap
        encrypted lives in core/triage.py (needs encryption_indicator), so every arm triages alike (CF F6)."""
        e = self.ad.evidence(gap["m1"])
        self.cur["family_hint"] = e.get("family_hint")
        out = {k: v for k, v in e.items() if k != "family_hint"}
        floor = out.get("min_samples", T.DEFAULT_MIN_SAMPLES)
        if getattr(self, "probe_triage", False) and out.get("n_samples") is not None and out["n_samples"] < floor:
            # opt-in (dev): a thin gap whose probe certifies a suspect guard (it rejects a gap input while every correctly
            # handled same-label input passes it) has evidence beyond its sample count; the floor is waived and logged.
            # Every other triage rule still applies, and admission (dev check, gate) is unchanged.
            found, _ = self._threshold_search(gap, gap["m1"], OP.library(library_files(self.ad)))
            if found:
                out["min_samples"] = out["n_samples"]
                self.store.append("verification", "acquired", {"stage": "triage_probe_waiver", "gap": gap["id"], "n_samples": out["n_samples"],
                                                               "floor": floor, "suspect_terms": len({(e["path"], e["line"], e["probe"]["term"]) for e in found})})
        if getattr(self, "triage_group", False) and out.get("n_samples") is not None and out["n_samples"] < floor:
            self._record_group(gap, out, floor)
        if out.get("high_entropy_share", 0.0) >= T.ENTROPY_CUT and not out.get("has_structure") and not out.get("encryption_indicator"):
            self.store.append("verification", "acquired", {"stage": "triage_guard", "gap": gap["id"], "high_entropy_share": out["high_entropy_share"],
                                                           "reason": "entropy alone is not an encryption label: no encryption_indicator"})
        return out

    def _record_group(self, gap, ev, floor):
        """TRIAGE-1 step 1, record-only: the merged group of a gap under the floor (run/triage_group.py). Reads the M1 report's
        input ids and the probe only; never a label. Uncharged; the probe build and replays are metered."""
        gaps = [(gap_key(g), list((g.get("input_cluster") or {}).get("input_ids") or [])) for g in (getattr(self.ad, "report", None) or {}).get("gaps") or []]
        if gap["id"] not in dict(gaps):
            gaps.append((gap["id"], list((gap["m1"].get("input_cluster") or {}).get("input_ids") or [])))
        by_id = getattr(self.ad, "by_id", {})
        ids = sorted({i for _, x in gaps for i in x if i in by_id})
        ck = (self.ad.tree_id(), tuple(ids))
        cached = ck in self._tg_cache
        if not cached:
            files = library_files(self.ad)
            slots = self._cand_slots()
            rej, m = TG.probe_rejections(self.ad, TG.tree_terms(files), ids, files, self._unified, self.ad.build, TS.replay_stderr)
            self._park_extra(gap["id"], slots)
            if getattr(self, "meters", False):
                self.meter(gap["id"], m, charged=False)
            self._tg_cache[ck] = (rej, m)
        rej, m = self._tg_cache[ck]
        rec = {"stage": "triage_group", "gap": gap["id"], "n_samples": ev["n_samples"], "floor": floor, "probe_cached": cached,
               "meters": dict(m, charged=False) if not cached else {"builds": 0, "replays": 0, "observed_values": 0, "charged": False}}
        if rej is None:
            rec["probe_error"] = "probe build failed"
        else:
            grp = TG.groups(gaps, rej)[gap["id"]]
            # each member's own evidence (the adapter's triage features, as the loop computes them) with the group's sample
            # count; the group passes only if every member does (CF on #418: no favourable member is picked)
            raw = {gap_key(g): g for g in (getattr(self.ad, "report", None) or {}).get("gaps") or []}
            verdicts = {}
            for mk in grp["members"]:
                mev = ev if mk == gap["id"] else {k: v for k, v in self.ad.evidence(raw[mk]).items() if k != "family_hint"}
                verdicts[mk] = T.triage(dict(mev, n_samples=grp["n"]))[0]
            rec.update(group_members=grp["members"], group_key_terms=grp["key"], group_n=grp["n"],
                       would_pass_merged=grp["n"] >= floor and len(grp["members"]) > 1, member_verdicts=verdicts,
                       triage_if_merged=TG.conjunction([verdicts[m] for m in grp["members"]]), note=TG.WORDING)
        self.store.append("verification", "acquired", rec)

    def operator_candidates(self, m1, knowledge):
        values = OP.knowledge_values(knowledge)
        fields = [k["payload"] for k in knowledge if k.get("kind") == "field_values" and isinstance(k.get("payload"), dict)]
        files, out = {}, []
        for s in m1.get("sites") or []:
            rel = s.get("path") or s["file"]
            if rel not in files:
                try:
                    files[rel] = self.ad.file_text(rel)
                except (OSError, ValueError):
                    files[rel] = ""
        tree = library_files(self.ad) or files
        lib = OP.library(tree)
        labels = [] if self.labels == "supplied" else None
        for k in knowledge if labels is not None else []:
            p = k.get("payload") or {}
            lab = (p.get("label") or p.get("family")) if k.get("kind") in ("reference_label", "label") and k.get("provenance") == "supplied" else None
            if isinstance(lab, str) and lab and lab not in labels:
                labels.append(lab)
        for e in OP.library_register(tree, labels):
            diff = self.edit(e["path"], e["old"], e["new"])
            if diff is not None:
                out.append({"candidate_id": "o" + sha(diff)[:16], "diff": diff, "template": e["template"],
                            "meta": dict({k: e[k] for k in ("value", "value_source", "line", "lib_freq")}, inputs=e["inputs"])})
        prov = {}
        for k in knowledge:
            p = k.get("payload") or {}
            for v in p.get("values", []) if isinstance(p, dict) else []:
                prov.setdefault(json.dumps(v), k.get("provenance", "acquired"))
        for s in m1.get("sites") or []:
            rel = s.get("path") or s["file"]
            lines = files[rel].splitlines()
            span = range(s["start_line"], s["end_line"] + 1)
            # fixed position, per site: one_atom_replace, host_mask_refit, then the shared value-set extension (a) last
            for e in (OP.one_atom_replace(rel, lines, span, values, lib) + OP.host_mask_refit(rel, lines, span, fields)
                      + OP.value_set_extend(rel, lines, span, values, OP.byte_values(knowledge))):
                diff = self.edit(rel, e["old"], e["new"])
                if diff is None:
                    continue
                cid = "o" + sha(diff)[:16]
                vin = "acquired" if e["value_source"] == "library" else prov.get(json.dumps(e["value"]), "acquired")
                out.append({"candidate_id": cid, "diff": diff, "template": e["template"],
                            "meta": dict({k: e[k] for k in ("value", "value_source", "line", "lib_freq")}, inputs={"value": vin})})
        return out, lib

    def hook_candidates(self, gap, cands):
        """VS-1 opt-in: prepend the supplied hook diffs (not generated by the loop; inputs "supplied", template "hook"). A diff the
        loop already has keeps the loop's entry. Recorded per gap as stage hook_in."""
        seen = {c["diff"] for c in cands}
        out = []
        for h in self.candidate_hook:
            if h["diff"] in seen:
                continue
            seen.add(h["diff"])
            out.append({"candidate_id": "h" + sha(h["diff"])[:16], "diff": h["diff"], "template": "hook",
                        "meta": {"value": None, "value_source": "hook", "hook_source": h.get("source"), "lib_freq": 0,
                                 "inputs": {"value": "supplied"}}})
        self.store.append("verification", "supplied", {"stage": "hook_in", "gap": gap["id"], "n": len(out),
                                                       "candidate_ids": [c["candidate_id"] for c in out]})
        return out + list(cands)

    # --synth auto, fixed text (SELECTED-ON wf-a; PI/CF conditions 15 Dec): synthesis candidates go FIRST on a gap when both hold,
    # else AFTER every other candidate. (i) The gap's STRUCT-0 records name exactly one target label and give at least one
    # synthesis candidate. (ii) The anchor build answers NONE of the staged dev rows with that label (the dev check's own
    # projection of the current build; a versioned label counts by its prefix): the tree has no rule that produces it.
    # Both are engine-observable; gap_kind is never read. Same cap as every other candidate.
    AUTO_RULE = "first iff one STRUCT-0 target with >=1 synthesis candidate and 0 staged dev rows answered with it by the anchor build"

    def _target_answered(self, target):
        """Staged dev rows the anchor build answers with target (None when the adapter has no projections)."""
        if not hasattr(self.ad, "projections") or not hasattr(self.ad, "current_build"):
            return None
        dp = getattr(self.ad, "dev_projection", "serve")
        proj = self.ad.projections(self.ad.current_build(), **({} if dp == "serve" else {"mode": dp}))
        fam = str(target).split("/")[0]
        return sum(1 for p in proj.values() if p.startswith("identified ") and p.split(" ", 1)[1].split("/")[0] == fam)

    def synth_facts(self, knowledge, n_candidates):
        """The AUTO_RULE inputs, as counts (CF C3): n_targets, n_candidates, n_answered (None when not computed: one target is
        needed, and the adapter must have projections)."""
        from run import synth_loop as SL
        targets = sorted({r.get("target") for r in SL.structure_records(knowledge) if r.get("target")})
        n = self._target_answered(targets[0]) if len(targets) == 1 and n_candidates > 0 else None
        return {"n_targets": len(targets), "n_candidates": n_candidates, "n_answered": n}

    @staticmethod
    def auto_order(facts):
        """AUTO_RULE on the recorded counts; check_setup recomputes exactly this."""
        return "first" if (facts["n_targets"] == 1 and facts["n_candidates"] >= 1 and facts["n_answered"] == 0) else "after"

    def synth_order(self, knowledge, n_candidates):
        """(resolved order, reason) for this gap: the flag itself, or the AUTO_RULE for 'auto'. The reason holds counts only."""
        if self.synth != "auto":
            return self.synth, "flag"
        f = self.synth_facts(knowledge, n_candidates)
        if f["n_targets"] != 1 or n_candidates == 0:
            return "after", "auto: %d targets, %d candidates" % (f["n_targets"], n_candidates)
        if f["n_answered"] is None:
            return "after", "auto: adapter has no projections"
        return self.auto_order(f), "auto: anchor answers %d staged dev rows with the target" % f["n_answered"]

    def synth_candidates(self, gap, knowledge, cands):
        """SYNTH-1 opt-in: the gap's synthesis candidates (run/synth_loop.py), first or after the list ('auto': by AUTO_RULE). A diff
        the loop already has keeps the loop's entry. Recorded per gap as stage synth_in (counts, the resolved order and its reason)."""
        from run import synth_loop as SL
        sc, log = SL.candidates(self.ad.file_text, knowledge)
        seen = {c["diff"] for c in cands}
        sc = [c for c in sc if c["diff"] not in seen]
        order, why = self.synth_order(knowledge, len(sc))
        for c in sc:
            c.setdefault("meta", {})["synth_first"] = order == "first"
        rec = dict(log, stage="synth_in", gap=gap["id"], order=order, candidate_ids=[c["candidate_id"] for c in sc])
        if self.synth == "auto":
            rec.update(self.synth_facts(knowledge, len(sc)), synth_flag="auto", order_reason=why)
        self.store.append("verification", "acquired", rec)
        return sc + list(cands) if order == "first" else list(cands) + sc

    def threshold_candidates(self, gap, m1, lib, cands):
        """Threshold search on the localised sites (run/threshold.py). The probe costs one check when it is built; its edits
        join the list marked `threshold` (an edit equal to an existing candidate marks that one instead). Logged per gap."""
        found, info = self._threshold_search(gap, m1, lib)
        unified = self._unified
        by_diff = {c["diff"]: c for c in cands}
        n_new = n_marked = 0
        for e in found:
            diff = self.line_edit(e["path"], e["line"], e["old"], e["new"], unified)
            if diff is None:
                continue
            if gap["id"] in self._typing:
                self._typing[gap["id"]]["by_diff"][diff] = {"path": e["path"], "line": e["line"], "term": e["probe"]["term"], "value": e["value"]}
            if diff in by_diff:
                by_diff[diff].setdefault("meta", {})["threshold"] = True
                n_marked += 1
                continue
            c = {"candidate_id": "o" + sha(diff)[:16], "diff": diff, "template": "threshold_search",
                 "meta": {"value": e["value"], "value_source": "probe", "line": e["line"], "lib_freq": 0, "kind": e["kind"],
                          "probe": e["probe"], "threshold": True, "inputs": {"value": "acquired"}}}
            by_diff[diff] = c
            cands.append(c)
            n_new += 1
        self.store.append("verification", "acquired", dict({"stage": "threshold_search", "gap": gap["id"], "n_new": n_new,
                                                            "n_marked": n_marked}, **info))
        return cands

    def route_candidates(self, gap, m1, lib, cands):
        """Route search (run/route.py) on the threshold probe's suspect guard sites; no extra check (the probe is shared).
        Each edit joins the list marked `route`; an edit equal to an existing candidate marks that one. Logged per gap."""
        _, info = self._threshold_search(gap, m1, lib)
        fam, prov = (self.cur or {}).get("gap_family") or (None, None)
        suspects = [tuple(s) for s in info.get("suspects") or []]
        files = {p: self.ad.file_text(p) for p in sorted({p for p, _ in suspects})}
        files.update(library_files(self.ad))
        found, rinfo = RT.edits(files, suspects, fam)
        by_diff = {c["diff"]: c for c in cands}
        n_new = n_marked = 0
        for e in found:
            diff = self.line_edit(e["path"], e["line"], e["old"], e["new"], self._unified)
            if diff is None:
                continue
            if diff in by_diff:
                by_diff[diff].setdefault("meta", {})["route"] = True
                n_marked += 1
                continue
            c = {"candidate_id": "o" + sha(diff)[:16], "diff": diff, "template": "route_search",
                 "meta": {"value": e["value"], "value_source": "probe", "line": e["line"], "lib_freq": 0, "route": True,
                          "inputs": {"value": "acquired", "family": prov or "acquired"}}}
            by_diff[diff] = c
            cands.append(c)
            n_new += 1
        self.store.append("verification", "acquired", dict({"stage": "route_search", "gap": gap["id"], "family_source": prov,
                                                            "n_suspects": len(suspects), "n_new": n_new, "n_marked": n_marked}, **rinfo))
        return cands

    def type_admission(self, gid, diff):
        """Record-only (dev): the sound type of an admitted threshold edit (run/threshold.py type_term). Nothing reads it.
        One replay shows which constants the positives allow (the claim); the negatives' envelope is recorded, not used."""
        ty = self._typing.get(gid) or {}
        e = (ty.get("by_diff") or {}).get(diff)
        fam, prov = ty.get("family") or (None, None)
        rec = {"stage": "typed_admission", "gap": gid, "family": fam, "family_source": prov, "record_only": True}
        if e is None or "terms" not in ty:
            rec.update(claim="untyped", reason="not a threshold-search edit" if "terms" in ty else "no probe typing for this gap")
        else:
            term = next((v for v in ty["terms"].values() if (v["path"], v["line"], v["term"]) == (e["path"], e["line"], e["term"])), None)
            if term is None:
                rec.update(claim="untyped", reason="term not typed")
            else:
                # G from one replay is an envelope, not a bound: a negative the term rejects on the probe build may be
                # rejected by a LATER guard once the term is relaxed (dev set 2's opaque bound: the true constant falls
                # outside G). So the claim comes from the positives alone; what G would say is recorded beside it.
                g = TS.type_term(term["op"], term["pos"], term["neg"])
                tt = TS.type_term(term["op"], term["pos"], [])
                # sound rule (one program, not one constant): any OTHER proposed term with a consistent repair is another
                # program the dev data allows, so the claim is CLASS. Route swaps and two-edit repairs are not enumerated.
                others = sorted("%s:%d#%d" % (v["path"], v["line"], v["term"]) for v in ty["terms"].values()
                                if v is not term and TS.type_term(v["op"], v["pos"], [])["claim"] != "abstain")
                if tt["claim"] == TS.EXACT_ON_DEV and others:
                    tt = dict(tt, claim="CLASS", reason="other consistent terms")
                tt["if_negatives_bind"] = g
                if getattr(self, "typed_exact_builds", 0) and term["op"] in TS.BOUND_OPS and term["neg"]:
                    tt["with_extra_builds"] = self.exact_by_builds(gid, term, ty, others, admitted=e["value"])
                v = e["value"]
                inside = None if not isinstance(v, int) or "lo" not in tt else ((tt["lo"] is None or tt["lo"] <= v) and (tt["hi"] is None or v <= tt["hi"]))
                rec.update(tt, admitted_in_class=inside, other_consistent_terms=others, not_enumerated=["route swaps", "two-edit repairs"], op=term["op"], k_before=term["k"], admitted_value=e["value"], path=e["path"], line=e["line"], term=e["term"],
                           n_pos_values=len(term["pos"]), n_neg_values=len(term["neg"]),
                           experiments={"positives": ty.get("positives"), "negatives": ty.get("n_negatives"),
                                        "negatives_by": ty.get("negatives_by"), "probe_diff_sha256": ty.get("probe_diff_sha256"),
                                        "probe_artifact_sha256": ty.get("probe_artifact_sha256")})
        self.store.append("verification", "acquired", rec)

    def exact_by_builds(self, gid, term, ty, others, admitted=None):
        """Record-only: test the negatives nearest the positives first. Build the admitted tree with the term's constant
        relaxed just past one negative value and replay dev traffic against the admitted build. The negative binds when that
        changes a correct answer (harm, regression or new collision). The first binding value sets the bound. Returns the
        claim from the positives plus the binding values, and every build with its cost.
        Only a negative the ADMITTED constant still rejects is tested: one it already lets through was let through by the
        admission without harm, so setting the constant to it would tighten the term, not relax it, and any regression would
        come from positives (CF, dk2: constant 108 under an admitted 160 turned CLASS into a wrong abstain). Those are
        recorded as not binding, with no build."""
        tests, binding = [], []
        rejected = TS.still_rejected(term["op"], term["neg"], admitted)
        for v in sorted(set(term["neg"]) - set(rejected)):
            tests.append({"neg_value": v, "built": False, "binds": False, "reason": "already allowed by the admitted constant"})
        for v in TS.nearest_first(term["op"], rejected)[:self.typed_exact_builds]:
            c = TS.relax_to(term["op"], v)
            row = {"neg_value": v, "constant": c}
            tests.append(row)
            path = term["path"]
            cur = self.ad.file_text(path).split("\n")[term["line"] - 1]
            new = TS.term_line(cur, term, c)
            if new is None or new == cur:
                row["built"] = False
                continue
            diff = self.line_edit(path, term["line"], cur, new, self._unified)
            if not diff:
                row["built"] = False
                continue
            slots = self._cand_slots()
            b = self.ad.build(diff)
            if not b.get("ok"):
                self._park_extra(gid, slots)
                row.update(built=False, build_failed=True)
                self.meter(gid, {"builds": 1, "replays": 0}, charged=False)
                continue
            dv = self._dev_verify(gid, b["artifact"], ty["m1"], run_go_test=False) if "run_go_test" in inspect.signature(self.ad.dev_verify).parameters \
                else self._dev_verify(gid, b["artifact"], ty["m1"])
            self._park_extra(gid, slots)
            tr = dv.get("trace") or {}
            row.update(built=True, harm=tr.get("harm"), regressions=tr.get("regressions"), collisions=tr.get("collisions"),
                       replays=tr.get("inputs"))
            row["binds"] = bool(tr.get("harm") or tr.get("regressions") or tr.get("collisions"))
            self.meter(gid, {"builds": 1, "replays": tr.get("inputs"), "observed_values": tr.get("inputs")}, charged=False)
            if row["binds"]:
                binding.append(v)
                break
        tt = TS.type_term(term["op"], term["pos"], binding)
        if tt["claim"] == TS.EXACT_ON_DEV and others:
            tt = dict(tt, claim="CLASS", reason="other consistent terms")
        return dict(tt, tests=tests, extra_builds=sum(1 for t in tests if t.get("built") or t.get("build_failed")),
                    extra_replays=sum(t.get("replays") or 0 for t in tests), charged=False)

    def _cand_slots(self):
        """The adapter numbers candidate builds by the count of cand/ entries: the slots present before an extra build."""
        d = os.path.join(getattr(self.ad, "workdir", None) or "", "cand")
        return set(os.listdir(d)) if getattr(self.ad, "workdir", None) and os.path.isdir(d) else None

    def _park_extra(self, gid, before):
        """Move an extra (record-only) build out of cand/ into cand_extra/, so the next real candidate gets the slot it gets
        without the flag and the ledger's artifact paths match the run without --typed-exact-builds. Projections are cached
        by artifact sha256, so the move changes no reading."""
        if before is None:
            return
        wd = self.ad.workdir
        for d in sorted(set(os.listdir(os.path.join(wd, "cand"))) - before):
            os.makedirs(os.path.join(wd, "cand_extra"), exist_ok=True)
            os.rename(os.path.join(wd, "cand", d), os.path.join(wd, "cand_extra", "%s_%s_%d" % (gid, d, len(os.listdir(os.path.join(wd, "cand_extra"))))))

    @staticmethod
    def _unified(path, a, b):
        return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + path, "b/" + path))

    def _threshold_search(self, gap, m1, lib):
        """One probe per gap (cached on the gap's round, so triage and acquire share it and it is charged once)."""
        cache = self.cur.setdefault("ts_cache", {}) if self.cur is not None else {}
        if gap["id"] in cache:
            return cache[gap["id"]]
        sites, cap = list(m1.get("sites") or []), 64
        if getattr(self, "threshold_scope", "localized") == "tree":   # localised sites first, then every file of the tree
            sites += [{"path": p, "start_line": 1, "end_line": t.count("\n") + 1} for p, t in sorted(library_files(self.ad).items())]
            cap = 4000
        found, info = TS.search(self.ad, sites, m1, lib, self.ad.file_text, self._unified,
                                runner=getattr(self, "probe_runner", None), max_guards=cap, labels=self.labels,
                                typing=getattr(self, "typed_admission", False),
                                probe_status=getattr(self, "threshold_status", False), timeout=getattr(self, "threshold_timeout", 60))
        info.pop("_probe_status", None)
        ty = info.pop("_typing", None)
        if ty is not None:
            self._typing.setdefault(gap["id"], {}).update(ty, by_diff={}, m1=m1, probe_diff_sha256=info.get("probe_diff_sha256"),
                                           probe_artifact_sha256=info.get("probe_artifact_sha256"), positives=info.get("positives"))
        pm = info.pop("_meters", None)
        info["scope"] = getattr(self, "threshold_scope", "localized")
        if info.get("probe_built"):
            self.charge("probe", gap=gap["id"], template="threshold_search", meters=pm)
        elif pm and getattr(self, "meters", False):   # a probe build that failed is not charged; its cost is still metered
            self.meter(gap["id"], pm, charged=False)
        cache[gap["id"]] = (found, info)
        return found, info

    def line_edit(self, path, n, old, new, unified):
        """A diff replacing line n (1-based) of path, which must read `old`: unlike edit(), the line need not be unique in the
        file (a guard such as `if len(data) < 4 {` often repeats). Refused paths (the adapter's check_diff) give None."""
        try:
            text = self.ad.file_text(path)
        except (OSError, ValueError):
            return None
        lines = text.split("\n")
        if not (1 <= n <= len(lines)) or lines[n - 1] != old:
            return None
        lines[n - 1] = new
        diff = unified(path, text, "\n".join(lines))
        try:
            from adapter.protocol import build as B
        except ImportError:
            return diff or None
        try:
            B.check_diff(diff)
        except Exception:  # noqa: BLE001 - DiffRefused or anything else: not a candidate
            return None
        return diff or None

    def charge(self, kind, gap=None, meters=None, **detail):
        """One charged check for the current gap, as a ledger event (the prefix replay counts these). Returns the gap's total.
        meters: what the check cost (logged only with --meters, in its own key; never counted toward the cap)."""
        gid = gap or (self.cur or {}).get("gap")
        self.checks[gid] = self.checks.get(gid, 0) + 1
        if getattr(self, "meters", False):
            m = self.meter(gid, meters or {}, charged=True)
            m.update((k, v) for k, v in (meters or {}).items() if k not in self.METERS)   # a breakdown key (e.g. config_hint_replays)
            detail = dict(detail, meters=m)
        self.store.append("verification", "acquired", dict({"stage": "charge", "gap": gid, "kind": kind, "check_n": self.checks[gid],
                                                             "cap": self.cap}, **detail))
        return self.checks[gid]

    METERS = ("builds", "replays", "observed_values", "go_tests", "gate_bits")

    def meter(self, gid, m, charged):
        """Add one event's meters to the gap's totals (charged and uncharged kept apart). Returns the event's meters, with
        None for a quantity this event cannot see (not 0)."""
        out = {k: m.get(k) for k in self.METERS}
        tot = self._meters.setdefault(gid, {"charged": {k: 0 for k in self.METERS}, "uncharged": {k: 0 for k in self.METERS},
                                            "unmetered_events": 0})
        side = tot["charged" if charged else "uncharged"]
        for k, v in out.items():
            side[k] += v or 0
        if any(out[k] is None for k in ("builds", "replays")):
            tot["unmetered_events"] += 1
        return out

    def check_counts(self):
        """Per gap: the binding count (one replayed witness input = 1 check, CF ruling 21:20Z) and a sensitivity count where
        each candidate's witness batch counts 1 ("sensitivity, not the cap")."""
        out = {}
        for r in self.store.read():
            p = r["payload"]
            if p.get("stage") != "charge":
                continue
            g = out.setdefault(p["gap"], {"binding": 0, "sensitivity_batch_as_1": 0, "_batches": set()})
            g["binding"] += 1
            if p["kind"] == "witness_recheck":
                b = (p.get("by"), p.get("candidate_id"))
                if b not in g["_batches"]:
                    g["_batches"].add(b)
                    g["sensitivity_batch_as_1"] += 1
            else:
                g["sensitivity_batch_as_1"] += 1
        for g in out.values():
            del g["_batches"]
        return out

    def budget_left(self, gid=None):
        return self.cap - self.checks.get(gid or (self.cur or {}).get("gap"), 0)

    def localize(self, m1, gid):
        """Family-aware site order (run/localize.py): the disagreeing family's registration/validator functions first, then
        every M1 site. Orders only. Logged with the family's provenance (supplied label, or acquired from the detector's own
        answers when labels are withheld)."""
        obs = self.ad.observations(m1) if hasattr(self.ad, "observations") else []
        cat = ()
        if self.labels == "withheld" and hasattr(self.ad, "introspect"):
            cat = self.ad.introspect().get("families") or ()
        self.cur["m1_orig"] = m1
        fam, prov, basis = LZ.gap_family(obs, self.labels, cat)
        self.cur["unsupported_family"] = LZ.unsupported_candidate(obs)   # the detector's own answer (acquired), for routing
        mode = getattr(self, "localize_mode", "add")
        fs = LZ.family_sites(library_files(self.ad), fam) if fam and mode != "off" else []
        if mode == "reorder":   # keep only M1's own sites, in family-first order: nothing is added
            m1s = {(st.get("path") or st.get("file"), st.get("start_line"), st.get("end_line")) for st in (m1.get("sites") or [])}
            fpaths = {st["path"] for st in fs}
            fs = [dict(st, origin="m1:reordered") for st in (m1.get("sites") or [])
                  if (st.get("path") or "go/internal/" + st.get("file", "")) in fpaths
                  and (st.get("path") or st.get("file"), st.get("start_line"), st.get("end_line")) in m1s]
        for st in fs:
            st.setdefault("file", st["path"][len("go/internal/"):] if st["path"].startswith("go/internal/") else st["path"])
        sites = LZ.order_sites(m1.get("sites") or [], fs)
        lw = getattr(self, "loc_widen", "none")
        if lw != "none":   # dev-only opt-in: widen every localised site by the fixed rule. The family sites that rank candidates
            # are widened too, so a candidate in a widened span takes the rank of the family site it comes from (PI ruling (a),
            # 11 Dec, as in the LOC census 8f6d9750). Family sites come first in `sites`, so this equals the census's family subset.
            sites = LZ.widen_sites(sites if fs else list(m1.get("sites") or []), lw, library_files(self.ad))
            fs, n_fs0 = LZ.widen_sites(fs, lw, library_files(self.ad)), len(fs)
        self.cur["family_sites"] = fs
        if getattr(self, "route_search", False):   # cur is logged with the attempt: only set when the flag is on (flag-off ledger unchanged)
            self.cur["gap_family"] = (fam, prov)
        if gid in getattr(self, "_typing", {}) or getattr(self, "typed_admission", False):
            self._typing.setdefault(gid, {})["family"] = (fam, prov)
        self.store.append("verification", prov, {"stage": "localize", "gap": gid, "family": fam, "family_source": prov, "basis": basis,
                                                 "sites_source": "acquired: introspection of the clone's source", "mode": mode, "n_family_sites": len(fs) if lw == "none" else n_fs0, "unsupported_family": self.cur["unsupported_family"],
                                                 "sites": ["%s:%s-%s %s" % (st.get("path") or st.get("file"), st.get("start_line"), st.get("end_line"),
                                                                            st.get("origin", "m1")) for st in sites[:10]],
                                                 "m1_sites": ["%s:%s-%s" % (st.get("path") or st.get("file"), st.get("start_line"), st.get("end_line"))
                                                              for st in (m1.get("sites") or [])[:10]],
                                                 **({"loc_widen": lw, "n_widened_family_sites": len(fs), "widened_sites": ["%s:%s-%s %s" % (LZ.site_path(st), st["start_line"], st["end_line"], st.get("origin", "m1"))
                                                                                        for st in sites]} if lw != "none" else {})})
        return dict(m1, sites=sites) if (fs or lw != "none") else m1

    def edit(self, path, old, new):
        try:
            return self.ad.apply_text_edit(path, old, new)
        except ValueError:
            return None

    _dev_gap = None

    def _dev_verify(self, gap_id, artifact, m1, **kw):
        """The one place the driver calls the adapter's dev_verify. HANG-3: afterwards, log every parent measurement the adapter
        made in it (event parent_chunk_timing, metered, never charged), so a fresh measurement is never lost whichever path or
        which of dev_check's two calls made it. With --parent-relative-cap off the adapter queues nothing and nothing is written."""
        dv = self.ad.dev_verify(artifact, m1, **kw)
        take = getattr(self.ad, "take_parent_timings", None)
        for pt in (take() if take else []):
            self.store.append("verification", "acquired", {"stage": "parent_chunk_timing", "gap": gap_id,
                                                           "anchor_sha256": pt["anchor_sha256"], "parent_timing": pt})
        return dv

    def dev_check(self, artifact, m1):
        """dev_verify, cheap part first: when the adapter can skip its Go tests, run them only for a candidate that already
        passes on dev traffic (the verdict is the same; only the order of the two checks changes)."""
        obs = self.plan(m1)
        kw = {"observations": obs} if obs is not None else {}
        params = inspect.signature(self.ad.dev_verify).parameters
        if "observations" not in params:
            kw = {}
        if "run_go_test" not in params:
            return self._dev_verify(self._dev_gap, artifact, m1, **kw)
        dv = self._dev_verify(self._dev_gap, artifact, m1, run_go_test=False, **kw)
        if dv["verdict"] != C.VALID:
            return dv
        return self._dev_verify(self._dev_gap, artifact, m1, run_go_test=True, **kw)

    @staticmethod
    def submittable(dv):
        """Submit to the gate on a clean dev replay (adapter #379/#380: with local go test "off", a clean replay is UNKNOWN with
        replay_pass True; the gate runs the tests). VALID also submits. INVALID, or UNKNOWN without replay_pass, never does."""
        if dv.get("verdict") == C.INVALID:
            return False
        if "replay_pass" in dv:
            return bool(dv["replay_pass"])
        return dv.get("verdict") == C.VALID

    def acquire(self, gap):
        m1, cur = gap["m1"], self.cur
        t0 = cpu_s()
        knowledge = list(self.ad.acquire(m1))
        if not getattr(self, "use_length_knowledge", True):   # dev-only ablation: drop the shared length record
            knowledge = [k for k in knowledge if (k.get("payload") or {}).get("field") != "first_payload_length"]
        shared_knowledge = list(knowledge)   # since PI 21:50Z length knowledge lives in the shared adapter acquire(gap)
        for k in knowledge:
            prov = k.get("provenance") if k.get("provenance") in S.PROVENANCE else "acquired"
            self.store.append("verification", prov, {"stage": "knowledge_in", "gap": gap["id"], "record": k})
        # the per-gap knowledge-list hash every arm must reproduce, by the adapter's own function (CF/adapter 22:18Z) from the same adapter.acquire(gap) (CF, labels ruling)
        self.store.append("verification", "acquired", {"stage": "knowledge_hash", "gap": gap["id"], "n": len(knowledge),
                                                       "knowledge_sha256": knowledge_sha256(knowledge)})
        slog = (getattr(self.ad, "structure_log", None) or {}).get(m1.get("gap_id"))
        if slog and slog.get("source") == "staged":   # C4: what STRUCT-0 read from the staged dev rows; only in staged mode (off: nothing new)
            self.store.append("verification", "acquired", dict(slog, stage="structure_read", gap=gap["id"]))
        cur["acquisition_cpu_s"] = cpu_s() - t0
        t1 = cpu_s()
        cands = list(self.ad.candidates(m1, knowledge))
        ops, lib = self.operator_candidates(m1, knowledge)
        # the arms' shared universe (CF 21:41Z): the first 200 of M2 plus the operator list on M1's own sites with the
        # shared adapter knowledge; a SYSTEM-only candidate comes from the added family sites
        m1_orig = cur.get("m1_orig") or m1
        shared_ops = ops if m1_orig is m1 and len(shared_knowledge) == len(knowledge) else self.operator_candidates(m1_orig, shared_knowledge)[0]
        shared = {c["diff"] for c in list(cands)[:200]} | {c["diff"] for c in shared_ops}
        seen = {c["diff"] for c in cands}
        cands += [c for c in ops if c["diff"] not in seen]
        if getattr(self, "threshold_search", False):
            cands = self.threshold_candidates(gap, m1, lib, cands)
        if getattr(self, "route_search", False):
            cands = self.route_candidates(gap, m1, lib, cands)
        if self.candidate_hook:
            cands = self.hook_candidates(gap, cands)
        if self.synth != "off":
            cands = self.synth_candidates(gap, knowledge, cands)
        if self.labels == "withheld":     # M2 candidates built from supplied labels are not available in this mode
            cands = [c for c in cands if (c.get("meta") or {}).get("value_source") != "labels"]
        for c in cands:
            c.setdefault("meta", {})
            c["meta"].setdefault("inputs", {"value": "supplied" if c["meta"].get("value_source") in ("labels", "spec") else "acquired"})
            if "lib_freq" not in c["meta"]:
                v = c["meta"].get("value")
                c["meta"]["lib_freq"] = lib.get(str(v), 0) if v is not None else 0
        score = OP.order_score(self.history, ev_kind(m1))
        fsites = cur.get("family_sites") or []
        for c in cands:
            c["meta"]["family_site_rank"] = LZ.site_rank(c["diff"], fsites) if fsites else None
            c["meta"]["vacuous"] = OP.vacuous_diff(c["diff"])
        nfs = len(fsites) + 1
        # SYSTEM-side minimal routing (PI 22:27Z; re-introduced after a dev ranking failure, post-hoc, n=1): the gap is a
        # missing capability (acquire runs only then) and the detector itself names an unsupported candidate family, so the
        # registration-restore candidates for that family go first. Order only; nothing is dropped.
        ufam = cur.get("unsupported_family")
        for c in cands:
            c["meta"]["routed"] = bool(ufam) and c["template"] == "library_register" and ('[%s]' % ufam) in str(c["meta"].get("value"))
        # a vacuous comparison (a length compared with 0 so the guard is constant) goes after every other candidate; never dropped
        def key(c):
            if c["template"] == "hook":   # VS-1 opt-in: supplied hook candidates first, in the order given
                return 1e19
            if c["template"] == "synth":  # SYNTH-1 opt-in: 'first' = right after any hook candidates, 'after' = after every other
                return 9e18 if c["meta"].get("synth_first") else -9e18   # candidate (vacuous ones included); synthesis order kept
            if (c["meta"].get("threshold") or c["meta"].get("route")) and not c["meta"]["vacuous"]:   # probe-certified: first after routing, generator order kept
                return (1e17 if c["meta"]["routed"] else 0) + 1e16
            return ((1e17 if c["meta"]["routed"] else 0) + (-1e18 if c["meta"]["vacuous"] else 0)
                    + (0 if c["meta"]["family_site_rank"] is None else (nfs - c["meta"]["family_site_rank"]) * 1e12)
                    + score({"template": c["template"], "lib_freq": c["meta"]["lib_freq"]}))
        ordered = O.order_candidates(cands, key)
        self.store.append("verification", "acquired", {"stage": "order", "gap": gap["id"], "n_candidates": len(ordered),
                                                       "labels": self.labels, "n_vacuous_last": sum(1 for c in ordered if c["meta"]["vacuous"]),
                                                       "n_routed_first": sum(1 for c in ordered if c["meta"]["routed"]), "unsupported_family": ufam,
                                                       "order": [[c["candidate_id"], c["template"], c["meta"]["inputs"]] for c in ordered]})
        tally = {"built": 0, "build_failed": 0, "witness_invalid": 0, "dev_invalid": 0, "dev_unknown": 0}
        tally["budget_exhausted"] = False
        it = iter(ordered)
        built = set()
        chosen = self._scan(gap, m1, it, tally, built, dedupe=True)
        # kept for this gap's round only: after a gate REJECT, verify() continues down the same list (never across gaps)
        self._cont = {"gap": gap["id"], "m1": m1, "it": it, "tally": tally, "built": built, "shared": shared}
        cur["tally"], cur["n_candidates"] = tally, len(ordered)
        cur["discovery_cpu_s"] = cpu_s() - t1
        if not ordered:
            cur["stage"] = "acquire:none"
            return None
        if chosen is None:
            cur["stage"] = ("timeout_budget" if tally.get("timeout_budget") else
                            "budget:exhausted" if tally["budget_exhausted"] and (tally.get("valid_unaffordable") or not (
                tally["dev_invalid"] or tally["dev_unknown"] or tally["witness_invalid"])) else
                            "build:all_failed" if tally["built"] == 0 else
                            "recheck:witness" if tally["witness_invalid"] == tally["built"] else
                            "dev:unknown" if tally["dev_unknown"] and not tally["dev_invalid"] else "dev:invalid")
            return None
        cur["candidate"] = {k: chosen[k] for k in ("candidate_id", "template", "meta")}
        cur["candidate_universe"] = "shared" if chosen["diff"] in shared else "system_only"
        return {"candidate_id": chosen["candidate_id"], "diff": chosen["diff"], "template": chosen["template"],
                "artifact": chosen["artifact"], "artifact_sha256": chosen["artifact_sha256"], "dev_trace": chosen["dev_trace"]}

    def _scan(self, gap, m1, it, tally, built, dedupe=True):
        """Walk the gap's ordered candidates from the iterator `it` (shared by the first pick and, after a gate REJECT, the
        next ones). Returns the first candidate that passes, or None when the list or the cap runs out. The iterator is never
        rewound. `built` collects every diff built in this gap; a diff already built is skipped uncharged (Change 2, Lee
        Option B 2 Dec 19:44Z: the first pick too, as the continuation and the arms' canonical-edit dedup do).

        witness_order "dev_first" (Option B, the default): build, dev check (1 check), and only for a dev-submittable
        candidate the driver recheck of the witness SNAPSHOT taken at the top of the candidate (the same set as under
        "recheck_first", even if this candidate's own dev run stored a witness). Reserve 2 before the build (dev check + submission, the arms' rule); after a
        submittable dev result the guard is len(snapshot) + len(current store) + 1 (driver recheck + core recheck +
        submission; the dev check is paid). "recheck_first" is the f0de126 order (driver recheck, then dev), kept for the
        fixed-store comparison (spec v5 B4a). Same admission predicate either way: all witnesses VALID/UNKNOWN and dev
        submittable."""
        dev_first = self.witness_order == "dev_first"
        if tally.get("timeout_budget"):   # the gap already stopped on its replay-timeout budget (opt-in): no continuation
            return None
        for c in it:
            if dedupe and c["diff"] in built:
                tally["duplicate_skipped"] = tally.get("duplicate_skipped", 0) + 1
                self.store.append("verification", "acquired", {"stage": "duplicate_skipped", "gap": gap["id"], "candidate_id": c["candidate_id"]})
                continue
            witnesses = self.loop.witnesses()   # the snapshot: includes witnesses stored by earlier candidates of this gap
            # reserve before the build. Unit table (CF 21:16Z): build+dev = 1, build failure = 0, recheck = 1, submission = 1.
            # dev_first: dev check + submission (the arms' reserve, arm_runner.py 177-227, w = 0; CF on #396: with 1 left a
            # candidate cannot close, so it is not started); recheck_first: driver w + dev 1 + core w + submission 1
            if self.budget_left() < (2 if dev_first else 2 * len(witnesses) + 2):
                tally["budget_exhausted"] = True
                break
            b = self.ad.build(c["diff"])
            if not b.get("ok"):     # not built, so not verified: logged, not charged
                tally["build_failed"] += 1
                self.store.append("verification", "acquired", dict({"stage": "build_failed", "gap": gap["id"], "candidate_id": c["candidate_id"]},
                                                                   **({"meters": self.meter(gap["id"], {"builds": 1, "replays": 0}, charged=False)}
                                                                      if getattr(self, "meters", False) else {})))
                continue
            tally["built"] += 1
            built.add(c["diff"])
            c["artifact"], c["artifact_sha256"] = b["artifact"], b["artifact_sha256"]
            if not dev_first:
                r = self._driver_recheck(c, witnesses, tally)
                if r == "invalid":
                    continue
                if r == "cut":
                    break
            self._dev_gap = gap["id"]   # the gap a parent_chunk_timing event made inside dev_check is logged under
            dv = self.dev_check(c["artifact"], m1)
            tr = dv.get("trace") or {}
            self.charge("candidate_verified", candidate_id=c["candidate_id"], verdict=dv["verdict"],
                        **({"chunk_wall_s": tr["chunk_wall_s"]} if "chunk_wall_s" in tr else {}),
                        meters={"builds": 1, "replays": tr.get("inputs"), "observed_values": tr.get("inputs"),
                                "go_tests": go_runs(tr.get("go_test")), "gate_bits": 0})
            if tr.get("replay_timeout"):   # the candidate's dev replay hung: a failed (charged) check, recorded under its own key
                tally["replay_timeout"] = tally.get("replay_timeout", 0) + 1
                self.store.append("verification", "acquired", dict({"stage": "replay_timeout", "gap": gap["id"], "candidate_id": c["candidate_id"],
                                                                    "replay_timeout": tr["replay_timeout"]},
                                                                   **({"edit_site": self.timeout_site.site(c["diff"])} if self.timeout_site else {})))
                if self.replay_timeout_budget and tally["replay_timeout"] >= self.replay_timeout_budget:
                    tally["timeout_budget"] = True
                    self.store.append("verification", "acquired", {"stage": "timeout_budget", "status": "TIMEOUT_BUDGET", "gap": gap["id"],
                                                                   "replay_timeouts": tally["replay_timeout"], "budget": self.replay_timeout_budget,
                                                                   "checks": self.checks.get(gap["id"], 0), "cap": self.cap})
                    break
            gin = self.gap_inputs(m1)
            for w in dv.get("witnesses", []):
                if w.get("in_gap") or (w.get("input_hex") in gin) or (w.get("input_id") in gin):
                    # the gap's own still-unfixed inputs: the dev check already covers them; not a regression witness
                    tally["witness_in_gap"] = tally.get("witness_in_gap", 0) + 1
                    self.store.append("verification", "acquired", {"stage": "witness_in_gap", "gap": gap["id"], "candidate_id": c["candidate_id"],
                                                                   "witness": w.get("id")})
                    continue
                self.store_witness(gap, c, w)
            if self.submittable(dv):
                # the whole remaining cost of a dev-passer: (dev_first: driver recheck on the snapshot +) core recheck on the
                # current store + submission. Its own dev run may have stored witnesses: if the rest no longer fits, stop.
                if self.budget_left() < (len(witnesses) if dev_first else 0) + len(self.loop.witnesses()) + 1:
                    tally["budget_exhausted"] = tally["valid_unaffordable"] = True
                    break
                if dev_first:
                    r = self._driver_recheck(c, witnesses, tally)
                    if r == "invalid":
                        continue
                    if r == "cut":
                        break
                c["dev_trace"] = dv["trace"]
                return c
            tally["dev_invalid" if dv["verdict"] == C.INVALID else "dev_unknown"] += 1
            self.cur.setdefault("last_dev_trace", dv.get("trace"))
        return None

    def _driver_recheck(self, c, witnesses, tally):
        """The driver's recheck of `witnesses` on candidate c, one charged check per replayed witness, stopping at the first
        INVALID. Returns "ok", "invalid" (counted witness_invalid) or "cut" (the cap ran out partway: the candidate is not
        verified and gets no credit; counted budget_exhausted)."""
        wv = []
        for w in witnesses:
            if self.budget_left() <= 0:
                break
            v = self.ad.rerun(w["payload"], c["artifact"])
            self.charge("witness_recheck", by="driver", candidate_id=c["candidate_id"], witness=w.get("id") or (w.get("payload") or {}).get("input_id"), verdict=v,
                        meters={"builds": 0, "replays": 1, "observed_values": 1, "go_tests": 0, "gate_bits": 0})
            wv.append(v)
            if v == C.INVALID:
                break
        if C.INVALID in wv:
            tally["witness_invalid"] += 1
            return "invalid"
        if len(wv) < len(witnesses):
            tally["budget_exhausted"] = True
            return "cut"
        return "ok"

    def plan(self, m1):
        """Boundary-aware observation: a fixed share of the extra dev observations comes from the adapter's boundary pool
        (length extremes, other framings, other lineages) beside the uncertainty-ordered ones. None if the adapter has none."""
        if not hasattr(self.ad, "boundary_pool"):
            return None
        uncertain = self.ad.uncertain_pool(m1) if hasattr(self.ad, "uncertain_pool") else []
        pool = self.ad.boundary_pool(m1)
        n = int(round(len(uncertain) / (1.0 - O.BOUNDARY_SHARE))) if uncertain else len(pool)
        n = min(n, len(uncertain) + len(pool))
        return O.plan_observations(n, uncertain, pool, seed="%s:%s" % (self.seed, gap_key(m1)))

    def gap_inputs(self, m1):
        """The gap's own input ids and, when the adapter can give them, their bytes (hex): witnesses on these are not
        regressions."""
        ids = list((m1.get("input_cluster") or {}).get("input_ids") or [])
        out = set(ids)
        get = getattr(self.ad, "input_hex", None) or getattr(self.ad, "_input_bytes", None)
        for i in ids if get else []:
            try:
                v = get(i)
                out.add(v.hex() if isinstance(v, (bytes, bytearray)) else v)
            except (KeyError, OSError, ValueError):
                pass
        return out

    def store_witness(self, gap, cand, w):
        """Retain one failure witness per (input, expected answer): a repeat adds no knowledge, and every stored witness
        costs one charged check on every later candidate."""
        if self.witness_store == "frozen":   # dev-only comparison hook: the store keeps its seeded content
            self.store.append("verification", "acquired", {"stage": "witness_not_stored", "gap": gap["id"], "candidate_id": cand["candidate_id"],
                                                           "witness": w.get("id"), "reason": "witness_store frozen"})
            return
        key = (w.get("input_id") or w.get("input_hex") or w.get("id"), json.dumps(w.get("expected"), sort_keys=True))
        if not hasattr(self, "_wkeys"):
            self._wkeys = {(x["payload"].get("input_id") or x["payload"].get("input_hex") or x["payload"].get("id"),
                            json.dumps(x["payload"].get("expected"), sort_keys=True)) for x in self.loop.witnesses()}
        if key in self._wkeys:
            self.store.append("verification", "acquired", {"stage": "witness_duplicate", "gap": gap["id"], "candidate_id": cand["candidate_id"],
                                                           "input": key[0]})
            return
        self._wkeys.add(key)
        w = dict(w, gap_id=gap["id"], candidate_id=cand["candidate_id"], kind="failure_witness")
        self.store.append_artifact({
            "id": "w" + sha(w)[:16], "kind": "failure_witness", "payload": w, "origin": "acquired",
            "provenance": "dev_verify of candidate %s on gap %s" % (cand["candidate_id"], gap["id"]),
            "applicability": {"predicate": "any later candidate of this detector", "checker_id": "adapter.rerun"},
            "evidence": {"dev": [w.get("id", "")], "counterexamples": []},
            "interface_version": {"detector_commit": self.ad.tree_id(), "ruleset_hash": ""},
            "acquisition_cost": 0, "application_cost": 0, "benefit": {"baseline": "no-witness", "value": 0}, "fallback": "skip"})

    def rerun(self, w, cand):
        """The core's recheck of accumulated witnesses on the chosen candidate: each one is a charged check too."""
        v = self.ad.rerun(w["payload"], cand["artifact"])
        self.charge("witness_recheck", by="core", candidate_id=cand.get("candidate_id"), witness=w.get("id") or (w.get("payload") or {}).get("input_id"), verdict=v,
                    meters={"builds": 0, "replays": 1, "observed_values": 1, "go_tests": 0, "gate_bits": 0})
        return v

    def _submit(self, gap, cand):
        """One gate submission (one charged check). A timeout VOIDS the run (PI 02:33Z, CF option 2): its check stays charged."""
        cur = self.cur
        perf = self.ad.perf(cand["artifact"])
        tr = cand["dev_trace"]
        econ = {"acquisition_cpu_s": round(cur.get("acquisition_cpu_s", 0.0), 6), "discovery_cpu_s": round(cur.get("discovery_cpu_s", 0.0), 6),
                "dataplane_perf": perf, "capability_value": {k: tr.get(k) for k in ("gain", "harm", "collisions", "regressions", "fn_heldout")}}
        cur["econ"] = econ
        rid = "r%04d-%s" % (len(self.history), cand["candidate_id"][:20])
        req = {"request_id": rid, "gap_id": gap["id"], "parent_tree": self.ad.tree_id(), "diff": cand["diff"],
               "artifact_sha256": cand["artifact_sha256"], "dev_trace_sha256": trace_id(tr), "economics": econ}
        # one accept/reject bit back; the gate's own builds and replays run in its namespace and are not visible here
        self.charge("submission", request_id=req.get("request_id"), meters={"builds": None, "replays": None, "gate_bits": 1})
        self.gate.submit(req)
        res = self.gate.result(rid)
        cur["gate"] = {"kind": self.gate.kind, "request_id": rid, "result": res}
        if res is None:
            cur["stage"] = "gate:timeout:void"
            raise GateTimeoutVoid(rid, gap["id"])
        return res

    def _next_after_reject(self, gap):
        """After a gate REJECT: the next submittable candidate of this gap's ordered list, with the same reservation, charges
        and cap as the first pick (the arms' rule, arm_runner.py: stop on accept or at the cap), then the core's witness
        recheck that the core runs before every verification. None when the list or the cap runs out, or the recheck fails."""
        cont = getattr(self, "_cont", None)
        if not cont or cont["gap"] != gap["id"]:
            return None
        t = cpu_s()
        nxt = self._scan(gap, cont["m1"], cont["it"], cont["tally"], cont["built"], dedupe=True)
        self.cur["discovery_cpu_s"] = self.cur.get("discovery_cpu_s", 0.0) + cpu_s() - t
        if nxt is None:
            self.store.append("verification", "acquired", {"stage": "continue_end", "gap": gap["id"], "tally": dict(cont["tally"]),
                                                           "checks": self.checks.get(gap["id"], 0), "cap": self.cap})
            return None
        wv = [self.rerun(w, nxt) for w in self.loop.witnesses()]
        self.store.append("verification", "acquired", {"stage": "continue", "gap": gap["id"], "candidate_id": nxt["candidate_id"],
                                                       "template": nxt["template"], "recheck": wv, "checks": self.checks.get(gap["id"], 0)})
        if C.INVALID in wv:   # as for the first candidate: a failed core recheck ends the gap
            self.cur["stage"] = "recheck:witness"
            return None
        return nxt

    def verify(self, gap, cand):
        """Submit to the gate. On a REJECT (after_reject="continue", PI/CF 1 Dec, post-hoc, dev-motivated by f4r lifx) the gap
        goes on down its ordered list within its own round, until an accept or the per-gap cap; the gap is never revisited.
        The core then admits `cand`, which holds the accepted candidate."""
        cur = self.cur
        rejects = []
        while True:
            res = self._submit(gap, cand)
            if res["accept"]:
                cur["stage"] = "admitted"
                if rejects:
                    cur["rejected_before_accept"] = rejects
                return {"verdict": C.VALID, "trace": {"gate": cur["gate"]}}
            cur["stage"] = "gate:reject:%s" % res["reason_class"]
            rejects.append({"candidate_id": cand["candidate_id"], "request_id": cur["gate"]["request_id"], "reason_class": res["reason_class"]})
            if self.after_reject != "continue":
                break
            if not is_plain_reject(res["reason_class"]):   # a halted or erroring gate: no budget is spent on it (CF nit, #391)
                cur["continuation_stopped"] = res["reason_class"]
                self.store.append("verification", "acquired", {"stage": "continue_end", "gap": gap["id"], "reason": "gate:" + str(res["reason_class"]),
                                                               "checks": self.checks.get(gap["id"], 0), "cap": self.cap})
                break
            nxt = self._next_after_reject(gap)
            if nxt is None:
                break
            cand.clear()
            cand.update({k: nxt[k] for k in ("candidate_id", "diff", "template", "artifact", "artifact_sha256", "dev_trace")})
            cur["candidate"] = {k: nxt[k] for k in ("candidate_id", "template", "meta")}
            cur["candidate_universe"] = "shared" if nxt["diff"] in self._cont["shared"] else "system_only"
        if len(rejects) > 1:
            cur["rejects"] = rejects
        return {"verdict": C.INVALID, "trace": {"gate": cur["gate"], "rejects": rejects}}

    def make_artifact(self, gap, cand, res):
        tr = cand["dev_trace"]
        return {"id": "k-" + gap["id"], "kind": "rule",
                "payload": {"gap": gap["id"], "candidate_id": cand["candidate_id"], "template": cand["template"], "diff": cand["diff"]},
                "origin": "acquired", "provenance": "EDv0 loop, %s" % self.gate.kind,
                "applicability": {"predicate": "detector tree %s plus this diff" % self.ad.tree_id(), "checker_id": "gate"},
                "evidence": {"dev": [trace_id(tr)], "counterexamples": []},
                "interface_version": {"detector_commit": self.ad.tree_id(), "ruleset_hash": cand["artifact_sha256"]},
                "acquisition_cost": round(self.cur.get("acquisition_cpu_s", 0.0), 6),
                "application_cost": 0, "benefit": {"baseline": "frozen detector D0", "value": tr.get("gain", 0)}, "fallback": "revert diff"}

    # ---- outer loop --------------------------------------------------------------------------------------------
    def _record_floor(self, rep):
        """FLOOR-1 record (see __init__): pass 1 = this round's M1 report; pass 2 = M1 + triage on corpus + kept rows."""
        from run import floor_acquire as FA
        tid = self.ad.tree_id()
        if tid in self._fa_done:
            return
        self._fa_done.add(tid)
        fa = self.floor_acquire
        t0 = cpu_s()
        out = os.path.join(fa["outdir"], tid[:16])
        path, rec = FA.acquire(self.ad, fa["base_artifact"], rep.get("gaps", []), fa["traffic"], out, fa["variant"],
                               independent=bool(fa.get("independent")))
        rec.update(stage="floor_acquire", tree=tid, pass1=[{"gap_id": g.get("gap_id"), "n": len((g.get("input_cluster") or {}).get("input_ids") or []),
                                                          "triage": T.triage(self.ad.evidence(g))[0]} for g in rep.get("gaps", [])])
        if path:
            A2 = type(self.ad)
            ad2 = A2(self.ad.clone_dir, os.path.join(out, "ad2"), list(self.ad.traffic) + [path], m1_arm=self.ad.m1_arm,
                     **({"replay_options": True} if getattr(self.ad, "option_inputs", None) else {}))
            gen = set(m["input_id"] for m in ad2.meta if any(":fl1-" in x for x in m.get("sources") or []))
            rec["pass2"] = []
            for g in ad2.observe().get("gaps", []):
                ids = set((g.get("input_cluster") or {}).get("input_ids") or [])
                rec["pass2"].append({"gap_id": g.get("gap_id"), "n": len(ids), "n_generated": len(ids & gen), "triage": T.triage(ad2.evidence(g))[0],
                                     **({"n_own": len(ids - gen), "passes_floor": len(ids) >= FA.FLOOR} if fa.get("independent") else {})})
            rec["meters"] = {"builds": 1, "replays": rec["replays"] + len(ad2.meta), "charged": False}
        rec["discovery_cpu_s"] = round(cpu_s() - t0, 6)
        self.store.append("verification", "acquired", rec)

    def _record_signals(self, rep):
        """d0_signal_record (record-only): one `d0_signals` record per tree. Never charged; nothing else reads it."""
        tree = self.ad.tree_id()
        if tree in self._signal_trees or not hasattr(self.ad, "signal_flags"):
            return
        self._signal_trees.add(tree)
        t0 = cpu_s()
        flags, cost = self.ad.signal_flags(self.ad.current_build())

        def counts(ids):
            got = [flags[i] for i in ids if i in flags]
            c = {k: sum(1 for f in got if k in f) for k in ("a", "c1", "c2")}
            c.update(n=len(got), none=sum(1 for f in got if not f), n_unresolved=sum(1 for f in got if "u" in f),
                     not_replayed=len([i for i in ids if i not in flags]))
            if c["n_unresolved"]:
                c["a_is_lower_bound"] = True
            return c
        gaps = []
        for g in rep.get("gaps", []):
            ids = (g.get("input_cluster") or {}).get("input_ids") or []
            gaps.append(dict({"gap": gap_key(g), "m1_gap_id": g.get("gap_id")}, **counts(ids)))
        self.store.append("verification", "acquired", {"stage": "d0_signals", "tree": tree, "label": "D (label-free)",
                                                       "rules": cost.get("rules"), "reader": cost.get("reader"), "set": counts(list(flags)),
                                                       "gaps": gaps, "meters": dict(cost, charged=False),
                                                       "discovery_cpu_s": round(cpu_s() - t0, 6)})

    def round(self, tried):
        rep = self.ad.observe()
        if getattr(self, "d0_signal_record", False):
            self._record_signals(rep)
        if getattr(self, "floor_acquire", None):
            self._record_floor(rep)
        gaps = [g for g in rep.get("gaps", []) if gap_key(g) not in tried]
        if not gaps:
            return None
        ranked = rank_by_contract(gaps, self.ad.observations if hasattr(self.ad, "observations") else None)
        self.store.append("verification", "acquired", {"stage": "contract", "ranking": [[gap_key(g), c] for g, c in ranked]})
        m1, contract = ranked[0]
        gid = gap_key(m1)
        tried.add(gid)
        self.cur = {"gap": gid, "m1_gap_id": m1.get("gap_id"), "stage": None, "contract": contract}
        n_in = len(getattr(self.ad, "meta", None) or []) or None   # M1 replays the whole dev traffic on the current build
        n_opt = len(getattr(self.ad, "option_inputs", None) or [])   # of which config/hint inputs (OBS-1 step B; 0 with the flag off)
        self.charge("m1_observation", meters={"builds": 0, "replays": n_in, "observed_values": n_in, "go_tests": 0, "gate_bits": 0,
                                              **({"config_hint_replays": n_opt} if n_opt else {})})
        t0 = cpu_s()
        m1 = self.localize(m1, gid)
        probe = needs_probe(m1.get("sites") or [])
        if probe and hasattr(self.ad, "probe"):
            p0 = cpu_s()
            self.charge("probe", meters={"builds": None, "replays": None})   # the adapter's between-sites probe: not visible here
            m1 = self.ad.probe(m1, probe) or m1
            self.store.append("verification", "acquired", {"stage": "probe", "gap": gid, "between": probe, "discovery_cpu_s": round(cpu_s() - p0, 6)})
        self.loop.submit({"id": gid, "m1": m1})
        r = self.loop.step()
        if r["label"] != "missing_capability":
            self.cur["stage"] = "triage:%s" % r["label"]
        admitted = bool(r.get("accepted"))
        if admitted:
            adiff = self.loop.store.read()[-1]["payload"]["artifact"]["payload"]["diff"]
            self.ad.admit(adiff)
            if getattr(self, "typed_admission", False):
                self.type_admission(gid, adiff)
        self.cur.update(label=r["label"], admitted=admitted, cpu_s=round(cpu_s() - t0, 6), tree_after=self.ad.tree_id(), wall_t=time.time())
        rec = {k: v for k, v in self.cur.items() if k != "m1_orig"}
        rec.update(outcome=self.cur["stage"], stage="attempt")
        self.store.append("verification", "acquired", rec)
        if getattr(self, "meters", False):
            self.store.append("verification", "acquired", dict({"stage": "meters", "gap": gid, "checks": self.checks.get(gid, 0),
                                                                "candidates_constructed": self.cur.get("n_candidates")},
                                                               **self._meters.get(gid, {})))
        if "econ" in self.cur:
            self.store.append("verification", "acquired", {"stage": "econ", "gap": gid, "economics_decides": DECIDE, **self.cur["econ"]})
        if r["label"] == "missing_capability":
            tmpl = (self.cur.get("candidate") or {}).get("template")
            self.history.append({"gap": gid, "ev_kind": ev_kind(m1), "template": tmpl, "admitted": admitted,
                                 "mech_class": tmpl or "none", "cpu_s": self.cur["cpu_s"], "closed": admitted})
        return self.cur

    def run(self, max_rounds=20, need=2):
        tried, streak, out = set(), 0, []
        for _ in range(max_rounds):
            try:
                a = self.round(tried)
            except GateTimeoutVoid as v:   # stop at once: no further round, no replay claim, never counted
                summary = {"stage": "run_end", "status": "inconclusive: gate timeout", "request_id": v.request_id, "gap": v.gap,
                           "attempts": len(out) + 1, "admitted": [a["gap"] for a in out if a["admitted"]], "streak": streak,
                           "goal_met": False, "counted": False, "gate": self.gate.kind, "by_stage": dict({a["gap"]: a["stage"] for a in out}, **{v.gap: "gate:timeout:void"}),
                           "checks": self.check_counts()}
                self.store.append("verification", "acquired", summary)
                return summary
            if a is None:
                break
            out.append(a)
            if a["label"] == "missing_capability":
                streak = streak + 1 if a["admitted"] else 0
            if streak >= need:
                break
        admitted = [a["gap"] for a in out if a["admitted"]]
        st = L.replay(self.log_path)
        rules = sorted(k for k, a in st["knowledge"].items() if isinstance(a, dict) and a.get("kind") == "rule")
        replay_ok = rules == sorted("k-" + g for g in admitted)
        counts = self.gate.kind == "gate: isolated"
        summary = {"stage": "run_end", "attempts": len(out), "admitted": admitted, "streak": streak, "goal_met": streak >= need and replay_ok and counts,
                   "replay_ok": replay_ok, "gate": self.gate.kind, "by_stage": {a["gap"]: a["stage"] for a in out},
                   "checks": self.check_counts(), "status": "complete"}
        self.store.append("verification", "acquired", summary)
        return summary
