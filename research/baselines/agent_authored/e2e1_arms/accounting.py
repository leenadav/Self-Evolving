"""Full-cost accounting for the E2E-1 arms.

Nothing is free: the meter charges ALL process CPU (this process plus every child it waited on, e.g. hermetic Go
builds) and all elapsed time between two consecutive ledger events to the later event, so ordering, table lookups,
candidate generation, failed proposals and bookkeeping are charged to the check they lead to. Abstract counts
(checks, builds, verifier submissions, layout checks, witness reruns) are kept apart from CPU seconds, and CPU
seconds apart from elapsed seconds (spec v2.1 section 10 L; prereg section 5).

Columns (prereg section 5): A = per-item (late-only) work; B = A plus the offline/acquisition work charged with
`acquire()` (table build from development logs, witness-store build, spec reading).
"""
import resource
import time

# One-budget rule (prereg section 5, CF 21:08Z, SYSTEM #372 12e397a): the per-gap cap counts CHARGED checks, and every
# charged check is a ledger event of SYSTEM's shape {stage "charge", gap, kind, check_n, cap}. SYSTEM's kinds:
# m1_observation, probe, candidate_verified, witness_recheck (by driver / core). The arms add layout_check (spec arms
# only: a check SYSTEM does not buy, charged against the arm). A failed build is logged, not charged; a gate
# submission is one check for every arm and SYSTEM (CF 21:16Z table; the loop lane adds it on SYSTEM's side). Without a
# dev check, the submission is the candidate's verification.
OPS = ("observe", "layout", "build", "dev", "submit", "witness", "generate", "triage", "admit", "abstain", "acquire", "gate_stop",
       "timeout_budget")   # timeout_budget: SYSTEM's --replay-timeout-budget stop, uncharged (only with the flag on)
CHARGE_KINDS = ("m1_observation", "probe", "candidate_verified", "witness_recheck", "layout_check", "submission")


def _cpu():
    s = resource.getrusage(resource.RUSAGE_SELF)
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime + s.ru_stime + c.ru_utime + c.ru_stime


class Meter(object):
    """Charges CPU and elapsed time since the previous mark to the next event."""

    def __init__(self, cpu=_cpu, clock=time.perf_counter):
        self._cpu, self._clock = cpu, clock
        self._c0, self._w0 = cpu(), clock()

    def take(self):
        c, w = self._cpu(), self._clock()
        dc, dw = c - self._c0, w - self._w0
        self._c0, self._w0 = c, w
        return max(dc, 0.0), max(dw, 0.0)


class Ledger(object):
    """Time-ordered, append-only list of events of one arm run. Replayable: every readout is a function of it."""

    def __init__(self, arm, salt, cap, meter=None):
        self.arm, self.salt, self.cap = arm, salt, cap
        self.meter = meter or Meter()
        self.events = []
        self.meta = {}                 # run-level facts (e.g. layout status), part of the replayable record

    def event(self, op, item=None, gap_checks=None, charge=None, **fields):
        """charge: the check kind when this event is one charged check (gap_checks is then the running count of the
        gap's charged checks, i.e. check_n); None for an uncharged event."""
        if op not in OPS:
            raise ValueError("unknown op %r" % op)
        if charge is not None and charge not in CHARGE_KINDS:
            raise ValueError("unknown charge kind %r" % charge)
        cpu, wall = self.meter.take()
        ev = {"seq": len(self.events), "op": op, "item": item, "gap_checks": gap_checks,
              "cpu_s": round(cpu, 6), "elapsed_s": round(wall, 6)}
        if charge is not None:
            ev.update(stage="charge", gap=item, kind=charge, check_n=gap_checks, cap=self.cap)
        ev.update(fields)
        self.events.append(ev)
        return ev

    def acquire(self, what, charged_cpu_s=0.0, charged_elapsed_s=0.0, charged_checks=0, **fields):
        """Offline / acquisition work (column B only), charged with the CPU since the previous event PLUS the cost of
        work done elsewhere that this arm consumes (e.g. the development runs that produced its table or witnesses,
        taken from their ledgers): charged_cpu_s, charged_elapsed_s, charged_checks."""
        return self.event("acquire", item=None, what=what, charged_cpu_s=charged_cpu_s,
                          charged_elapsed_s=charged_elapsed_s, charged_checks=charged_checks, **fields)

    def to_json(self):
        return {"arm": self.arm, "salt": self.salt, "cap": self.cap, "meta": dict(self.meta), "events": self.events}


def readout(ledger_json, fraction):
    """Prefix replay at `fraction` of the per-item check cap (prereg section 5). An item counts as closed only if its
    accepting submission was at check index <= floor(fraction * cap): no in-flight credit. CPU and elapsed of an item
    are the sums over its events up to that prefix. Column B adds every acquisition event (they precede the run)."""
    cap = ledger_json["cap"]
    lim = int(fraction * cap)
    per = {}
    acq = {"cpu_s": 0.0, "elapsed_s": 0.0, "checks": 0, "events": 0}
    gate = {"cpu_s": 0.0, "submissions_without_gate_cpu": 0}
    order = []
    for ev in ledger_json["events"]:
        if ev["op"] == "acquire":
            acq["cpu_s"] += ev["cpu_s"] + ev.get("charged_cpu_s", 0.0)
            acq["elapsed_s"] += ev["elapsed_s"] + ev.get("charged_elapsed_s", 0.0)
            acq["checks"] += ev.get("charged_checks", 0)
            acq["events"] += 1
            continue
        it = ev["item"]
        if it not in per:
            order.append(it)
            per[it] = {"item": it, "closed": False, "admitted_edit": None, "checks": 0, "builds": 0, "submissions": 0,
                       "layout": 0, "dev": 0, "witness": 0, "witness_batches": set(), "witness_still_failing": 0, "acquisition_cpu_s": 0.0, "cap_spent_on_witness_reruns": False, "cpu_s": 0.0, "elapsed_s": 0.0, "outcome": "abstain_budget"}
        p = per[it]
        gc = ev.get("gap_checks")
        if gc is not None and gc > lim:
            continue
        p["cpu_s"] += ev["cpu_s"]; p["elapsed_s"] += ev["elapsed_s"]
        if ev["op"] == "generate" and ev.get("acquisition_cpu_s"):   # per-gap acquisition: inside cpu_s A, shown apart
            p["acquisition_cpu_s"] += ev["acquisition_cpu_s"]
        key = {"build": "builds", "dev": "dev", "submit": "submissions", "layout": "layout", "witness": "witness"}.get(ev["op"])
        if key:
            p[key] += 1
        if ev.get("stage") == "charge":
            p["checks"] = max(p["checks"], gc)
        if key:
            if ev["op"] == "witness" and gc >= lim:
                p["cap_spent_on_witness_reruns"] = True
            if ev["op"] == "witness" and ev.get("batch") is not None:
                p["witness_batches"].add(ev["batch"])
            if ev["op"] == "witness" and ev.get("still_fails"):
                p["witness_still_failing"] += 1
        if ev["op"] == "submit":
            if ev.get("gate_cpu_s") is None:
                gate["submissions_without_gate_cpu"] += 1
            else:
                gate["cpu_s"] += ev["gate_cpu_s"]
        if ev["op"] == "submit" and ev.get("accept"):
            p["closed"], p["admitted_edit"], p["outcome"] = True, ev["edit"], "admitted"
        if ev["op"] == "gate_stop":
            p["outcome"] = "gate_stop:" + str(ev.get("reason_class"))
        if ev["op"] == "abstain" and ev.get("reason") != "budget":
            p["outcome"] = "abstain_" + ev["reason"]
    items = [per[i] for i in order]
    for p in items:                  # sensitivity only, never the cap: a batch of k replayed inputs counted as 1 check
        nb = len(p.pop("witness_batches"))
        p["witness_batches"] = nb
        p["checks_batch_as_1"] = p["checks"] - p["witness"] + nb if p["witness"] else p["checks"]
    tot = {k: sum(p[k] for p in items) for k in ("checks", "builds", "dev", "submissions", "layout", "witness")}
    cpu_a = sum(p["cpu_s"] for p in items)
    wall_a = sum(p["elapsed_s"] for p in items)
    return {"arm": ledger_json["arm"], "fraction": fraction, "cap_checks": lim, "meta": ledger_json.get("meta", {}),
            "admitted": [(p["item"], p["admitted_edit"]) for p in items if p["closed"]],
            "n_admitted": sum(1 for p in items if p["closed"]),
            "counts": tot,
            "cpu_s": {"A": round(cpu_a, 6), "B": round(cpu_a + acq["cpu_s"], 6)},
            "elapsed_s": {"A": round(wall_a, 6), "B": round(wall_a + acq["elapsed_s"], 6)},
            "per_item_acquisition_cpu_s": round(sum(p["acquisition_cpu_s"] for p in items), 6),
            "checks_batch_as_1_sensitivity": sum(p["checks_batch_as_1"] for p in items),
            "items_cap_spent_on_witness_reruns": [p["item"] for p in items if p["cap_spent_on_witness_reruns"]],
            "gate_cpu_s": {"cpu_s": round(gate["cpu_s"], 6),
                           "submissions_without_gate_cpu": gate["submissions_without_gate_cpu"],
                           "note": "the gate runs in its own process; its CPU is in no arm column unless the gate reports it"},
            "acquisition": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in acq.items()},
            "items": items}


STAGES = {"observe": "triage", "triage": "triage", "generate": "acquisition", "layout": "search", "build": "search",
          "dev": "search", "submit": "search", "witness": "search", "admit": "search", "abstain": "search",
          "gate_stop": "search"}


def neutrality(ledger_json, tau, tau_source, tau_entry_sha256, fraction=1.0):
    """The prereg's 3-tau flag (section 5, 'tau has exactly two jobs'): per stage, measured CPU per charged check over
    the run, compared with tau (median CPU per A0 query, read from the A0-only ledgered entry, never typed in here).
    Above 3*tau the report must say 'checks are not a CPU-fair unit for this arm at this stage'. tau never enters
    the cap. Within the prefix at `fraction`; acquisition-event (column B) CPU is reported as its own stage."""
    if not (isinstance(tau, (int, float)) and tau > 0):
        raise ValueError("tau must be a positive number from the A0 ledger entry")
    if not (isinstance(tau_entry_sha256, str) and len(tau_entry_sha256) == 64
            and all(ch in "0123456789abcdef" for ch in tau_entry_sha256)):
        raise ValueError("tau_entry_sha256 must be the sha256 of the A0 ledger entry tau comes from")
    ro = readout(ledger_json, fraction)
    lim = int(fraction * ledger_json["cap"])
    cpu, own = {}, {}
    for ev in ledger_json["events"]:
        if ev["op"] == "acquire":
            st = "offline_acquisition"
            cpu[st] = cpu.get(st, 0.0) + ev["cpu_s"] + ev.get("charged_cpu_s", 0.0)
            continue
        gc = ev.get("gap_checks")
        if gc is not None and gc > lim:
            continue
        st = STAGES[ev["op"]]
        cpu[st] = cpu.get(st, 0.0) + ev["cpu_s"]
        if ev.get("stage") == "charge":
            own[st] = own.get(st, 0) + 1
    checks = ro["counts"]["checks"]

    def row(st, c, stage_checks=None):
        c = round(c, 6)
        per = (c / checks) if checks else None
        ratio = (per / tau) if per is not None else None
        trip = bool(ratio is not None and ratio > 3.0)
        r = {"stage": st, "cpu_s": c, "checks": checks, "cpu_per_check": None if per is None else round(per, 6),
             "ratio_to_tau": None if ratio is None else round(ratio, 3), "flag": trip,
             "text": "checks are not a CPU-fair unit for this arm at this stage" if trip else None}
        if stage_checks is not None:
            r["stage_own_checks"] = stage_checks      # informational only, never the denominator
        return r
    rows = [row(st, cpu.get(st, 0.0), own.get(st, 0) if st in ("triage", "search") else None)
            for st in ("triage", "acquisition", "search", "offline_acquisition")]
    total = row("total", sum(cpu.values()))
    total["text"] = "checks are not a CPU-fair unit for this arm" if total["flag"] else None
    for r in rows:
        r["stage_only_trip"] = bool(r["flag"] and not total["flag"])
    return {"arm": ledger_json["arm"], "fraction": fraction, "tau": tau, "tau_source": tau_source,
            "tau_entry_sha256": tau_entry_sha256, "checks_denominator": "all charged checks of the run (prefix)",
            "headline": total, "stages": rows}
