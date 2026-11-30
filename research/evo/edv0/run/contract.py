"""Directional contract reader: a thin extension in front of triage (Codex Phase IV direction, PI 30 Nov 20:57Z).

An observation binds: run and witness id, direction, the applicable assertion (what a supplied contract says this
direction should produce), the actual detector projection, whether the traffic itself succeeded, the runtime profile,
and version plus source provenance. Each observation gets one class:
  agreement                the projection satisfies the assertion (no gap)
  contract_disagreement    a versioned, applicable assertion of an identification is not met while the traffic worked
  expected_abstention      the assertion itself is an abstention (unknown, incomplete, outside_profile, budget ...) and the
                           detector abstained too, possibly with another abstention reason
  insufficient_evidence    no applicable assertion, traffic failed, no real detector in the runtime profile, or the
                           observation/contract is unversioned
  stage_failure            the detector itself crashed or produced no replay for traffic that exists: a failure of the
                           observe stage, reported as such, never read as "traffic failed, no gap" (PI, 21:06Z)
Only contract_disagreement opens a gap. Gaps are the disagreements grouped by (asserted family, direction, actual outcome),
and a group opens only with at least MIN_N distinct witnesses (pre-stated: 2), so one wrong label cannot open a gap. A
smaller group is kept and reported as held, never discarded.

Contract cache: entries are keyed by the contract version; an unversioned entry is refused. A cache hit returns parsed
assertions only; every new observation is still compared (no verdict is ever cached).

Sources read here (read-only, protocol-detector at 352b00c): lab/culvert/tools/runner.py (SCENARIOS, parsed with ast,
never executed) and lab/culvert/results*/results.json; for the dev knockouts, the parity reference (cases.json) and a
replay of the build under test. Historical paths and line numbers never authorize an edit; this module never edits.
Python 3.9, standard library only."""
import ast
import collections
import hashlib
import json

ABSTAIN = ("unknown", "incomplete", "outside_profile", "budget_exhausted", "insufficient-data", "not-applicable",
           "detecting", "malformed", "unsupported", "failed")
CLASSES = ("agreement", "contract_disagreement", "expected_abstention", "insufficient_evidence", "stage_failure")
MIN_N = 2   # pre-stated before any dev result with it (PI 21:06Z): distinct witnesses needed to open a gap


class ContractError(Exception):
    pass


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


class ContractCache(object):
    """version -> parsed assertions. put() refuses an unversioned entry; get() never returns a verdict."""

    def __init__(self):
        self._d, self.hits, self.misses = {}, 0, 0

    def get(self, version, load):
        if not version:
            raise ContractError("unversioned contract entry is invalid")
        if version in self._d:
            self.hits += 1
        else:
            self.misses += 1
            self._d[version] = load()
        return self._d[version]


def _matches(assertion, actual):
    if "outcome_in" in assertion:
        return actual.get("outcome") in assertion["outcome_in"]
    return all(actual.get(k, "") == v for k, v in assertion.items())


def classify(o):
    """o: {run_id, witness_id, direction, assertion (dict or None), actual (dict), traffic_ok, runtime_profile, version}."""
    v = o.get("version") or {}
    if not v.get("detector") or not v.get("contract"):
        return "insufficient_evidence", "unversioned observation or contract"
    if o.get("stage_failure"):
        return "stage_failure", "stage failure: %s" % o["stage_failure"]
    if o.get("runtime_profile") != "real":
        return "insufficient_evidence", "runtime profile %r has no real detector" % (o.get("runtime_profile"),)
    a = o.get("assertion")
    if a is None:
        return "insufficient_evidence", "no applicable assertion for this direction"
    if not o.get("traffic_ok", False):
        return "insufficient_evidence", "the traffic itself failed"
    act = o.get("actual") or {}
    if _matches(a, act):
        return "agreement", "assertion met"
    want = a.get("outcome") or ""
    if (want in ABSTAIN or set(a.get("outcome_in", [])) <= set(ABSTAIN) and "outcome_in" in a) and act.get("outcome") in ABSTAIN:
        return "expected_abstention", "asserted %s, detector abstained as %s" % (want or a.get("outcome_in"), act.get("outcome"))
    return "contract_disagreement", "asserted %s, got %s" % (json.dumps(a, sort_keys=True), json.dumps({k: act.get(k) for k in ("outcome", "family")}, sort_keys=True))


def disagreement_groups(observations, min_n=MIN_N):
    """Classify every observation; group the disagreements. Returns (classified, groups); each group carries
    opened = (distinct witnesses >= min_n)."""
    out, groups = [], collections.OrderedDict()
    for o in observations:
        c, why = classify(o)
        out.append(dict(o, contract_class=c, contract_reason=why))
        if c == "contract_disagreement":
            k = ((o["assertion"] or {}).get("family", ""), o["direction"], (o["actual"] or {}).get("outcome", ""))
            groups.setdefault(k, []).append(o["witness_id"])
    gs = [{"family": k[0], "direction": k[1], "actual_outcome": k[2], "witnesses": w, "n": len(set(w)),
           "opened": len(set(w)) >= min_n} for k, w in groups.items()]
    return out, gs


def open_gaps(observations, min_n=MIN_N):
    """The opened gaps only. Held groups (below min_n) stay visible through disagreement_groups()."""
    out, gs = disagreement_groups(observations, min_n)
    return out, [g for g in gs if g["opened"]]


def unknown_clusters(observations, min_size=2):
    """Comparison baseline (unknown-clustering): every group of >= min_size abstaining observations with the same
    (direction, outcome, input prefix) raises an alert, with no contract consulted."""
    g = collections.defaultdict(list)
    for o in observations:
        act = o.get("actual") or {}
        if act.get("outcome") in ABSTAIN and o.get("runtime_profile") == "real":
            g[(o["direction"], act.get("outcome"), o.get("prefix", ""))].append(o["witness_id"])
    return [{"key": list(k), "witnesses": w} for k, w in g.items() if len(w) >= min_size]


# ---- sources: the Culvert lab runner and its archived results ------------------------------------------------------

def runner_assertions(src):
    """Parse SCENARIOS of lab/culvert/tools/runner.py without executing it: name -> (client, server) assertions for build D
    (None = no tunnel expected, 'ANY' = no assertion for that direction, 'churn' = resource scenario, not a detection one)."""
    tree = ast.parse(src)
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                consts[node.targets[0].id] = ast.literal_eval(node.value)
            except Exception:
                pass

    def ev(n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            if n.id == "ANY":
                return "ANY"
            if n.id in consts:
                return consts[n.id]
            raise ContractError("unknown name %s" % n.id)
        if isinstance(n, ast.Tuple):
            return tuple(ev(e) for e in n.elts)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "X":
            args = [ev(a) for a in n.args]
            kw = {k.arg: ev(k.value) for k in n.keywords}
            d = {"outcome": args[0], "reason": args[1] if len(args) > 1 else kw.get("reason", "engine")}
            fam = args[2] if len(args) > 2 else kw.get("family", "")
            if fam:
                d["family"] = fam
            if kw.get("hostname") is not None:
                d["hostname"] = kw["hostname"]
            return d
        raise ContractError("unsupported expression in SCENARIOS")
    for node in tree.body:   # anchored on the exact name: POLICY_SCENARIOS or any other table never matches
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") == "SCENARIOS":
            out = {}
            for el in getattr(node.value, "elts", []):
                if not isinstance(el, ast.Tuple) or len(el.elts) != 4:
                    raise ContractError("SCENARIOS entry is not a 4-tuple (mis-anchored table?)")
                name, _, _, exp = el.elts
                out[ev(name)] = ev(exp)
            if not out:      # fail closed: an empty table must stop the run, never read as "0 gaps"
                raise ContractError("empty SCENARIOS table")
            if not any(isinstance(v, tuple) for v in out.values()):
                raise ContractError("SCENARIOS has no directional assertion (mis-anchored table?)")
            return out
    raise ContractError("no SCENARIOS in runner")


def lab_observations(results, assertions, run_id, contract_version):
    """Observations from one archived results.json: every build, both directions. Assertions apply to build D only
    (the runner states them for D); other builds carry none."""
    obs = []
    builds = results.get("builds", {})
    for s in results.get("scenarios", []):
        exp = assertions.get(s["name"])
        for b, x in sorted((s.get("results") or {}).items()):
            recs = x.get("records") or []
            profile = builds.get(b, {}).get("engine", "")
            for di, direction in enumerate(("client", "server")):
                rec = (recs[0].get(direction) if len(recs) == 1 else None) or {}
                a = None
                if b == "D" and isinstance(exp, tuple):
                    a = exp[di]
                    if a == "ANY":
                        a = None
                    elif a == "frag":
                        a = {"outcome_in": ["identified", "budget_exhausted"]}
                obs.append({"run_id": run_id, "witness_id": "%s/%s/%s/%s" % (run_id, s["name"], b, direction), "direction": direction,
                            "assertion": a, "actual": {k: rec.get(k) for k in ("outcome", "reason", "family", "hostname") if k in rec},
                            "traffic_ok": bool(x.get("traffic_ok")), "runtime_profile": profile,
                            "version": {"detector": builds.get(b, {}).get("label", ""), "contract": contract_version, "source": run_id},
                            "prefix": ""})
    return obs


# ---- sources: dev knockouts (parity reference vs a replay of the build under test) -------------------------------

def replay_projection(raw):
    m = raw if isinstance(raw, dict) else json.loads(raw)
    if "unsupported" in m:
        return {"outcome": "unsupported"}
    o = m.get("observation") or m.get("final") or {}
    d = {"outcome": o.get("status")}
    if o.get("application_protocol"):
        d["family"] = o["application_protocol"]
    return d


def dev_observations(rows, replay, run_id, detector_version, contract_version):
    """rows: traffic rows {input_id, transport, hex, label}; replay: {input_id: replay result} of the build under test.
    The assertion is the supplied reference label: identified F, or an abstention status ("!unknown" ...)."""
    obs = []
    for r in rows:
        lab = r["label"]
        a = {"outcome": lab[1:]} if lab.startswith("!") else {"outcome": "identified", "family": lab}
        if lab == "!none":
            a = None
        missing = r["input_id"] not in replay
        act = {} if missing else replay_projection(replay[r["input_id"]])
        o = {"run_id": run_id, "witness_id": r["input_id"], "direction": "datagram" if r["transport"] == "udp" else "client",
             "assertion": a, "actual": act, "traffic_ok": True, "runtime_profile": "real",
                    "version": {"detector": detector_version, "contract": contract_version, "source": "parity reference"},
             "prefix": r["hex"][:4]}
        if missing:   # recorded traffic exists; the detector produced nothing for it
            o["stage_failure"] = "detector replay missing (crash, timeout or dropped input)"
        obs.append(o)
    return obs


# ---- retained contracts (store artifact kind "contract", Phase IV decision §2.2) -----------------------------------

CONTRACT_IDENTITY = ("content_sha256", "scenario_id", "direction", "engine_config", "profile_version")


def contract_artifact(content, scenario_id, direction, assertion, engine_config, profile_version, acquisition_cost,
                      invalidation=("content_sha256 changes", "engine_config changes", "profile_version changes"),
                      observed_benefit=None, negative_findings=(), origin="supplied", provenance="runner SCENARIOS"):
    """A content-addressed, immutable contract for the store. It is reusable only under the exact identity, and it is
    never an admission certificate."""
    if not (scenario_id and direction and engine_config and profile_version):
        raise ContractError("a retained contract needs scenario id, direction, engine config and profile version")
    ident = {"content_sha256": sha(content), "scenario_id": scenario_id, "direction": direction, "engine_config": engine_config,
             "profile_version": profile_version}
    return {"id": "k" + sha(json.dumps(ident, sort_keys=True))[:16], "kind": "contract", "origin": origin, "provenance": provenance,
            "payload": dict(ident, assertion=assertion, invalidation=list(invalidation), negative_findings=list(negative_findings),
                            admission_certificate=False),
            "applicability": {"predicate": "exact identity %s; rechecked before every reuse" % ",".join(CONTRACT_IDENTITY), "checker_id": "contract.reusable"},
            "evidence": {"dev": [ident["content_sha256"]], "counterexamples": list(negative_findings)},
            "interface_version": {"detector_commit": engine_config, "ruleset_hash": ident["content_sha256"]},
            "acquisition_cost": acquisition_cost, "application_cost": 0,
            "benefit": {"baseline": "re-read the source", "value": observed_benefit}, "fallback": "re-read the source"}


def reusable(artifact, current):
    """(ok, reason): a stored contract applies only when every identity field equals the current one. A reuse still
    compares every observation; it never authorizes an admission."""
    p = artifact.get("payload") or {}
    if artifact.get("kind") != "contract":
        return False, "not a contract"
    for k in CONTRACT_IDENTITY:
        if p.get(k) != current.get(k):
            return False, "%s changed (%r -> %r)" % (k, p.get(k), current.get(k))
    return True, "identity matches"
