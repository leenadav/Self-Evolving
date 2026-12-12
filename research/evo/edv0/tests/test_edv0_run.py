"""EDv0 run driver on a toy Go-like detector with two planted development knockouts and two decoys.

The toy is NOT the real detector: a one-file `if` table interpreted by a tiny evaluator. It checks the wiring only:
gap order, triage of the decoys, operators (one-atom replacement, host mask refit), witness recheck, the stub gate,
admission into the isolated tree, the four economics fields, the stop rule, and replay."""
import json
import collections
import os
import random
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from core import checker as C, loop as L, store as S   # noqa: E402
from run import edv0 as E, gate_client as G, operators as OP   # noqa: E402

SRC = """package toy

func Classify(b []byte) string {
	if len(b) >= 2 && b[0] == 0x16 && b[1] == 0x03 {
		return "tls"
	}
	if len(b) >= 1 && b[0]&0xFF == 0x30 {
		return "mqtt"
	}
	if len(b) >= 4 && b[0] == 0x53 && b[1] == 0x53 {
		return "ssh"
	}
	if len(b) >= 3 && b[0] == 0x05 && b[1] == 0x02 {
		return "socks"
	}
	return "unknown"
}
"""
# planted knockouts against the "true" detector: mqtt mask over-strict (0xF0 -> 0xFF), socks constant off by one (0x01 -> 0x02)
ATOM = re.compile(r"(len\(b\) >= (\d+))|(b\[(\d+)\]&(0x[0-9A-Fa-f]+) == (0x[0-9A-Fa-f]+))|(b\[(\d+)\] == (0x[0-9A-Fa-f]+))")


def classify(src, b):
    lines = src.splitlines()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s.startswith("if "):
            continue
        ok = True
        for m in ATOM.finditer(s):
            if m.group(1):
                ok = ok and len(b) >= int(m.group(2))
            elif m.group(3):
                k = int(m.group(4))
                ok = ok and len(b) > k and (b[k] & int(m.group(5), 16)) == int(m.group(6), 16)
            else:
                k = int(m.group(8))
                ok = ok and len(b) > k and b[k] == int(m.group(9), 16)
        if ok:
            return re.search(r'"(\w+)"', lines[i + 1]).group(1)
    return "unknown"


def traffic(seed):
    r = random.Random(seed)
    out = []
    for i in range(16):
        out.append(("tls", bytes([0x16, 0x03, r.randrange(4)]) + bytes(r.randrange(256) for _ in range(8))))
        out.append(("ssh", b"SSH-2.0-" + bytes([97 + i])))
        out.append(("mqtt", bytes([0x30 | r.choice([0, 2, 8, 9, 11]), r.randrange(100)]) + b"topic"))
        out.append(("socks", bytes([0x05, 0x01, 0x00]) + bytes([r.randrange(256)])))
    for i in range(12):   # decoy: random-looking payloads (encrypted)
        out.append(("?enc", bytes([r.randrange(0x80, 0x100)]) + bytes(r.randrange(256) for _ in range(23))))
    for i in range(3):    # decoy: thin evidence, a family with 3 samples
        out.append(("?thin", bytes([0x7E, 0x45, i])))
    return out


def entropy_share(bs):
    flat = b"".join(bs)
    return len(set(flat)) / 256.0 if len(flat) >= 256 else min(1.0, len(set(flat)) / max(1, len(flat)))


class ToyAdapter(object):
    """Implements INTERFACE.md section 2 over the toy. A diff is a JSON {path, old, new} string."""

    def __init__(self, src, dev, workdir):
        self.files = {"detect.go": src}
        self.dev = dev
        self.work = workdir
        self.n_art = 0

    def tree_id(self):
        return E.sha(self.files)[:16]

    def _clusters(self):
        src = self.files["detect.go"]
        cl = {}
        for i, (lab, b) in enumerate(self.dev):
            if classify(src, b) == "unknown":
                key = lab if not lab.startswith("?") else lab
                cl.setdefault(key, []).append(i)
        return cl

    def _site(self, lab):
        if lab.startswith("?"):
            return [{"file": "detect.go", "start_line": 1, "end_line": 1, "role": "none", "confidence": 0.1}]
        lines = self.files["detect.go"].splitlines()
        for i, ln in enumerate(lines):
            if '"%s"' % lab in ln:
                return [{"file": "detect.go", "start_line": i, "end_line": i, "role": "decision", "confidence": 0.6}]

    def observe(self):
        gaps = []
        for n, (lab, ids) in enumerate(sorted(self._clusters().items(), key=lambda kv: (-len(kv[1]), kv[0]))):
            gaps.append({"gap_id": "g%02d" % (n + 1), "rank": n + 1, "input_cluster": {"input_ids": ["i%d" % i for i in ids], "definition": lab},
                         "evidence": [{"kind": "reference_disagreement" if not lab.startswith("?") else "abstention_cluster"}],
                         "claimed_missing_capability": {"behaviour_now": "unknown"}, "sites": self._site(lab), "_label": lab})
        return {"gaps": gaps}

    def _ids(self, g):
        return [int(x[1:]) for x in g["input_cluster"]["input_ids"]]

    def evidence(self, g):
        bs = [self.dev[i][1] for i in self._ids(g)]
        return {"n_samples": len(bs), "has_structure": len({b[0] >> 4 for b in bs}) == 1, "high_entropy_share": 0.95 if g["_label"] == "?enc" else 0.1,
                "spec_supports": not g["_label"].startswith("?"), "family_hint": g["_label"],
                "encryption_indicator": getattr(self, "enc_indicator", "toy: outer record type") if g["_label"] == "?enc" else None}

    def acquire(self, g):
        lab = g["_label"]
        pos = [b for (l, b) in self.dev if l == lab]
        out = []
        for off in range(2):
            vals = sorted({b[off] for b in pos if len(b) > off})
            out.append({"kind": "field_values", "payload": {"offset": off, "values": vals}, "provenance": "acquired", "source": "dev traffic"})
        return out

    def candidates(self, g, knowledge):
        return []    # the toy has no M2 site templates; the operators carry it

    def file_text(self, rel):
        return self.files[rel]

    def library_files(self):
        return dict(self.files)

    def apply_text_edit(self, rel, old, new):
        if self.files[rel].count(old) != 1:
            return None
        return json.dumps({"path": rel, "old": old, "new": new}, sort_keys=True)

    def _apply(self, diff, files=None):
        files = dict(files or self.files)
        d = json.loads(diff)
        files[d["path"]] = files[d["path"]].replace(d["old"], d["new"], 1)
        return files

    def build(self, diff):
        files = self._apply(diff)
        self.n_art += 1
        p = os.path.join(self.work, "art%d.go" % self.n_art)
        with open(p, "w") as f:
            f.write(files["detect.go"])
        return {"ok": True, "artifact": p, "artifact_sha256": E.sha(files["detect.go"])}

    def _src(self, artifact):
        with open(artifact) as f:
            return f.read()

    def dev_verify(self, artifact, g, observations=None):
        new, old = self._src(artifact), self.files["detect.go"]
        ids = set(self._ids(g))
        gain = sum(1 for i in ids if classify(new, self.dev[i][1]) == g["_label"])
        harmed = [i for i, (l, b) in enumerate(self.dev) if i not in ids and classify(new, b) != classify(old, b)]
        missed = [i for i in ids if classify(new, self.dev[i][1]) != g["_label"]]
        wit = [{"id": "i%d" % i, "input_hex": self.dev[i][1].hex(), "transport": "tcp", "expected": classify(old, self.dev[i][1]),
                "observed": classify(new, self.dev[i][1])} for i in harmed[:1]]
        ok = gain == len(ids) and not harmed
        return {"verdict": "VALID" if ok else "INVALID", "witnesses": wit,
                "trace": {"gain": gain, "harm": len(harmed), "collisions": 0, "regressions": len(harmed), "fn_heldout": len(missed),
                          "go_test": "pass", "observations": len(observations or [])}}

    def rerun(self, w, artifact):   # INTERFACE: rerun(witness, artifact path)
        return "VALID" if classify(self._src(artifact), bytes.fromhex(w["input_hex"])) == w["expected"] else "INVALID"

    def perf(self, artifact):
        return {"ns_op": 1.0, "allocs_op": 0, "bytes_op": 0, "p99_ns": 2.0}

    def boundary_pool(self, g):
        return ["i%d" % i for i, (l, b) in enumerate(self.dev) if len(b) <= 3]

    def uncertain_pool(self, g):
        return g["input_cluster"]["input_ids"]

    def admit(self, diff):
        self.files = self._apply(diff)


class EDv0Toy(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()
        self.ad = ToyAdapter(SRC, traffic(1), self.work)
        held = traffic(2)

        def check(req):   # stub gate: held-out traffic of another seed, no regression, every family that the change touches right
            new = self.ad._apply(req["diff"])["detect.go"]
            old = self.ad.files["detect.go"]
            reg = sum(1 for l, b in held if classify(old, b) != "unknown" and classify(new, b) != classify(old, b))
            wrong = sum(1 for l, b in held if classify(new, b) != classify(old, b) and classify(new, b) not in ("unknown", l))
            return (reg == 0 and wrong == 0), ("ok" if reg == wrong == 0 else "regression")
        self.gate = G.LocalGateStub(check)
        self.log = os.path.join(self.work, "run.jsonl")

    def test_two_dev_gaps_close_in_a_row_and_replay(self):
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, seed=0)
        s = run.run(max_rounds=10)
        by = s["by_stage"]
        self.assertEqual(s["streak"], 2, by)
        self.assertEqual(len(s["admitted"]), 2)
        self.assertTrue(s["replay_ok"])
        self.assertFalse(s["goal_met"], "a stub gate never meets the goal")
        tmpl = sorted(a["candidate"]["template"] for a in (r["payload"] for r in S.read_records(self.log)) if a.get("stage") == "attempt" and a.get("admitted"))
        self.assertEqual(tmpl, ["host_mask_refit", "one_atom_replace"])
        src = self.ad.files["detect.go"]
        for lab, b in traffic(3):
            if not lab.startswith("?"):
                self.assertEqual(classify(src, b), lab)
        for a in (r["payload"] for r in S.read_records(self.log)):
            if a.get("stage") == "attempt" and a.get("admitted"):
                self.assertEqual(a["candidate_universe"], "shared")   # no family sites or length knowledge on the toy
        econ = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "econ"]
        self.assertEqual(len(econ), 2)
        for e in econ:
            for k in ("acquisition_cpu_s", "discovery_cpu_s", "dataplane_perf", "capability_value"):
                self.assertIn(k, e)
            self.assertFalse(e["economics_decides"])
        S.verify_chain(self.log)

    def test_gaps_without_any_contract_assertion_stay_reachable(self):
        def no_assertion(g):   # every observation lacks an applicable assertion: "no contract", ranked, never dropped
            return [{"run_id": "r", "witness_id": x, "direction": "client", "assertion": None, "actual": {"outcome": "unknown"},
                     "traffic_ok": True, "runtime_profile": "real", "version": {"detector": "d", "contract": "c"}}
                    for x in g["input_cluster"]["input_ids"]]
        self.ad.observations = no_assertion
        s = E.Run(self.ad, self.gate, self.log, cand_cap=40).run(max_rounds=10)
        self.assertEqual(s["streak"], 2, s["by_stage"])
        att = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "attempt"]
        self.assertTrue(all(a["contract"] == "no_contract" for a in att))

    def test_decoys_are_triaged_not_attacked(self):
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, seed=0)
        run.run(max_rounds=10, need=99)
        att = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "attempt"]
        st = {a["family_hint"]: a["outcome"] for a in att}
        self.assertEqual(st["?enc"], "triage:encrypted")
        self.assertEqual(st["?thin"], "triage:insufficient_evidence")
        self.assertEqual(st["mqtt"], "admitted")
        self.assertEqual(st["socks"], "admitted")

    def test_stored_witness_blocks_a_candidate_before_dev(self):
        # a witness of a previous wrong candidate: an mqtt input that must stay mqtt
        st = S.Store(self.log)
        w = {"id": "x", "input_hex": bytes([0x30, 1]).hex() + "aa", "transport": "tcp", "expected": "unknown", "observed": "mqtt"}
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40)
        run.store_witness({"id": "old"}, {"candidate_id": "c0"}, w)
        s = run.run(max_rounds=10, need=99)
        att = {a["family_hint"]: a for a in (r["payload"] for r in S.read_records(self.log)) if a.get("stage") == "attempt"}
        self.assertIn(att["mqtt"]["outcome"], ("recheck:witness", "dev:invalid"))
        self.assertGreater(att["mqtt"]["tally"]["witness_invalid"], 0)
        self.assertNotIn(att["mqtt"]["gap"], s["admitted"])
        del st

    def test_every_check_is_a_charged_event_and_the_cap_binds(self):
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, expect_cand_cap=39)
        st = S.Store(self.log)
        w = {"id": "ok", "input_hex": bytes([0x10, 1]).hex() + "aa", "transport": "tcp", "expected": "unknown", "observed": "unknown"}
        run = E.Run(self.ad, self.gate, self.log, cand_cap=200, expect_cand_cap=200)
        run.store_witness({"id": "old"}, {"candidate_id": "c0"}, w)
        run.run(max_rounds=10, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        ch = [p for p in recs if p.get("stage") == "charge"]
        kinds = {(p["kind"], p.get("by")) for p in ch}
        for k in (("m1_observation", None), ("candidate_verified", None), ("witness_recheck", "driver"), ("witness_recheck", "core"),
                  ("submission", None)):
            self.assertIn(k, kinds)
        per = {}
        for p in ch:
            per[p["gap"]] = per.get(p["gap"], 0) + 1
            self.assertEqual(p["check_n"], per[p["gap"]])     # a running count the prefix replay can cut anywhere
        self.assertLessEqual(max(per.values()), 200)
        end = [p for p in recs if p.get("stage") == "run_end"][-1]
        for g, c in end["checks"].items():
            self.assertEqual(c["binding"], per[g])
            self.assertLessEqual(c["sensitivity_batch_as_1"], c["binding"])
        # a tight cap binds: 3 checks per gap (observation + 2) and one stored witness
        for order in ("recheck_first", "dev_first"):
            self.setUp()   # a fresh detector: the first run admitted its fixes
            log2 = os.path.join(self.work, "run2_%s.jsonl" % order)
            run2 = E.Run(self.ad, self.gate, log2, cand_cap=3, witness_order=order)
            run2.store_witness({"id": "old"}, {"candidate_id": "c0"}, w)
            run2.run(max_rounds=10, need=99)
            recs2 = [r["payload"] for r in S.read_records(log2)]
            per2 = {}
            for p in recs2:
                if p.get("stage") == "charge":
                    per2[p["gap"]] = per2.get(p["gap"], 0) + 1
            self.assertLessEqual(max(per2.values()), 3)
            att = [p for p in recs2 if p.get("stage") == "attempt" and p.get("label") == "missing_capability"]
            if order == "recheck_first":   # the f0de126 reserve 2w+2 = 4 does not fit: nothing is built
                self.assertTrue(att and all(a["outcome"] == "budget:exhausted" for a in att), [a["outcome"] for a in att])
            else:                          # Option B reserves 2 (dev + submission): dev checks run; a dev-passer would need 2w+1 = 3, never 1
                self.assertTrue(att and all(a["outcome"] in ("budget:exhausted", "dev:invalid") for a in att), [a["outcome"] for a in att])
                self.assertFalse([p for p in recs2 if p.get("stage") == "charge" and p["kind"] == "submission"])
        del st

    def test_entropy_alone_never_labels_encrypted(self):
        self.ad.enc_indicator = None
        E.Run(self.ad, self.gate, self.log, cand_cap=40).run(max_rounds=10, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        st = {a["family_hint"]: a["outcome"] for a in recs if a.get("stage") == "attempt"}
        self.assertNotEqual(st["?enc"], "triage:encrypted")
        self.assertTrue(any(p.get("stage") == "triage_guard" for p in recs))

    def test_witness_stored_mid_gap_never_pushes_check_n_past_the_cap(self):
        """CF F3: a candidate's dev run stores witnesses mid-gap; the core recheck at admission must still fit the cap."""
        real_dev = self.ad.dev_verify
        n = {"k": 0}

        def dev_with_witnesses(artifact, gap, **kw):
            r = real_dev(artifact, gap, **kw)
            n["k"] += 1
            w = [{"id": "m%d-%d" % (n["k"], j), "input_hex": bytes([0x10, j]).hex() + "aa", "transport": "tcp", "expected": "unknown",
                  "observed": "unknown"} for j in range(3)]
            return dict(r, witnesses=w)
        self.ad.dev_verify = dev_with_witnesses
        for cap in (6, 9, 14, 30, 200):
            self.setUp()
            self.ad.dev_verify = dev_with_witnesses
            log = os.path.join(self.work, "cap%d.jsonl" % cap)
            E.Run(self.ad, self.gate, log, cand_cap=cap).run(max_rounds=10, need=99)
            ch = [r["payload"] for r in S.read_records(log) if r["payload"].get("stage") == "charge"]
            self.assertTrue(ch)
            self.assertLessEqual(max(p["check_n"] for p in ch), cap, cap)

    def test_gap_inputs_are_not_stored_as_witnesses_and_repeats_are_deduped(self):
        real_dev = self.ad.dev_verify

        def dev(artifact, gap, **kw):
            r = real_dev(artifact, gap, **kw)
            ids = gap["input_cluster"]["input_ids"]
            w = [{"id": "a%d" % k, "input_id": ids[0], "in_gap": True, "expected": "x", "observed": "y"} for k in range(2)]
            w += [{"id": "b%d" % k, "input_hex": "ff00", "expected": "unknown", "observed": "o%d" % k} for k in range(3)]
            return dict(r, witnesses=w)
        self.ad.dev_verify = dev
        E.Run(self.ad, self.gate, self.log, cand_cap=200).run(max_rounds=10, need=99)
        recs = list(S.read_records(self.log))
        stored = [r["payload"]["artifact"]["payload"] for r in recs if (r["payload"].get("artifact") or {}).get("kind") == "failure_witness"]
        self.assertEqual([w["input_hex"] for w in stored], ["ff00"])     # one regression witness, kept once
        self.assertTrue(any(r["payload"].get("stage") == "witness_in_gap" for r in recs))

    def test_hanging_candidate_replay_is_a_charged_failed_check_not_a_crash(self):
        """DK5 second harness run (7 Dec): a candidate whose dev replay hung past the replay timeout crashed the loop (rc 1).
        The adapter now returns that as UNKNOWN with trace["replay_timeout"]; the loop charges it like any dev check, records it
        under its own stage key, never submits it, and goes on to the next candidate."""
        real_dev = self.ad.dev_verify
        hung = []

        def dev(artifact, gap, **kw):
            if not hung:                       # the first dev check of the run hangs
                hung.append(artifact)
                return {"verdict": C.UNKNOWN, "label": "replay timeout", "replay_pass": False, "authorizes": False, "witnesses": [],
                        "trace": {"replay_timeout": {"seconds": 300, "artifact_sha256": "x"}, "inputs": 7}}
            return real_dev(artifact, gap, **kw)
        self.ad.dev_verify = dev
        E.Run(self.ad, self.gate, self.log, cand_cap=200).run(max_rounds=10, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        rt = [p for p in recs if p.get("stage") == "replay_timeout"]
        self.assertEqual(len(rt), 1)
        self.assertEqual(rt[0]["replay_timeout"]["seconds"], 300)
        ch = [p for p in recs if p.get("stage") == "charge" and p.get("candidate_id") == rt[0]["candidate_id"]]
        self.assertEqual([p.get("verdict") for p in ch if p.get("kind", p.get("charge")) in (None, "candidate_verified")][:1], [C.UNKNOWN])
        self.assertTrue(any(p.get("stage") == "run_end" for p in recs))   # the run went on to the end

    def _hang_on(self, which):
        """dev_verify that hangs (replay timeout) on every candidate of the gaps `which(gap_key)` says, real otherwise."""
        real_dev = self.ad.dev_verify
        seen = []

        def dev(artifact, gap, **kw):
            key = tuple(sorted(gap["input_cluster"]["input_ids"]))
            if key not in seen:
                seen.append(key)
            if which(seen.index(key)):
                return {"verdict": C.UNKNOWN, "label": "replay timeout", "replay_pass": False, "authorizes": False, "witnesses": [],
                        "trace": {"replay_timeout": {"seconds": 300, "artifact_sha256": "x"}, "inputs": 7}}
            return real_dev(artifact, gap, **kw)
        self.ad.dev_verify = dev

    def test_replay_timeout_budget_stops_the_gap_and_the_next_gap_still_runs(self):
        """BUILD SPRINT 1 PR B: with replay_timeout_budget=2, the first gap (every replay hangs) stops after its 2nd timeout
        with stage timeout_budget / status TIMEOUT_BUDGET, and the run goes on: the other gap is still admitted."""
        self._hang_on(lambda i: i == 0)
        s = E.Run(self.ad, self.gate, self.log, cand_cap=40, replay_timeout_budget=2).run(max_rounds=10, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        tb = [p for p in recs if p.get("stage") == "timeout_budget"]
        self.assertEqual(len(tb), 1)
        self.assertEqual((tb[0]["status"], tb[0]["replay_timeouts"], tb[0]["budget"], tb[0]["checks"]), ("TIMEOUT_BUDGET", 2, 2, 3))  # m1 + 2
        self.assertEqual(len([p for p in recs if p.get("stage") == "replay_timeout" and p["gap"] == tb[0]["gap"]]), 2)
        att = {p["gap"]: p["outcome"] for p in recs if p.get("stage") == "attempt"}
        self.assertEqual(att[tb[0]["gap"]], "timeout_budget")
        self.assertEqual(s["by_stage"][tb[0]["gap"]], "timeout_budget")
        self.assertFalse([p for p in recs if p.get("stage") == "charge" and p.get("gap") == tb[0]["gap"] and p["check_n"] > 3])
        self.assertEqual(len(s["admitted"]), 1)
        self.assertEqual([p for p in recs if p.get("stage") == "run_start"][0]["replay_timeout_budget"], 2)

    def test_replay_timeout_budget_off_keeps_the_old_walk(self):
        """Flag off (default None): no timeout_budget record, no run_start key, and the hanging gap walks its whole list
        (more than 2 timeouts), exactly as before the flag existed."""
        self._hang_on(lambda i: i == 0)
        E.Run(self.ad, self.gate, self.log, cand_cap=40).run(max_rounds=10, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        self.assertFalse([p for p in recs if p.get("stage") == "timeout_budget"])
        self.assertNotIn("replay_timeout_budget", [p for p in recs if p.get("stage") == "run_start"][0])
        self.assertGreater(len([p for p in recs if p.get("stage") == "replay_timeout"]), 2)

    def test_replay_timeout_budget_rejects_bad_values(self):
        for bad in (0, -1, 2.5, "3"):
            with self.assertRaises(ValueError):
                E.Run(self.ad, self.gate, self.log, cand_cap=40, replay_timeout_budget=bad)

    def test_replay_call_cap_rejects_bad_values(self):
        for bad in (0, -1, 2.5, "20", True):
            with self.assertRaises(ValueError):
                E.Run(self.ad, self.gate, self.log, cand_cap=40, replay_call_cap=bad)

    def test_replay_call_cap_is_recorded_and_set_on_the_adapter_only_when_given(self):
        """Dev-only opt-in (SELECTED-ON, g05 census): off = no run_start key and the adapter is untouched; on = the key and the adapter cap."""
        E.Run(self.ad, self.gate, self.log, cand_cap=40).run(max_rounds=1, need=99)
        recs = [r["payload"] for r in S.read_records(self.log)]
        self.assertNotIn("replay_call_cap_s", [p for p in recs if p.get("stage") == "run_start"][0])
        self.assertFalse(hasattr(self.ad, "replay_call_cap"))
        E.Run(self.ad, self.gate, self.log, cand_cap=40, replay_call_cap=20)
        self.assertEqual(self.ad.replay_call_cap, 20)

    def test_clean_replay_with_go_test_off_reaches_the_gate_and_invalid_never_does(self):
        """Adapter #379/#380: local go test "off" turns a clean replay into UNKNOWN + replay_pass True. SYSTEM must still
        submit it (the gate runs the tests); an INVALID replay must never reach the gate."""
        real_dev = self.ad.dev_verify
        submitted = []

        def dev(artifact, gap, **kw):
            r = dict(real_dev(artifact, gap, **kw))
            r["replay_pass"] = r["verdict"] == C.VALID
            if r["verdict"] == C.VALID:
                r["verdict"], r["label"] = C.UNKNOWN, "replay-pass, test pending"
            return r
        self.ad.dev_verify = dev
        orig = self.gate.submit

        def spy(req):
            submitted.append(req["request_id"])
            return orig(req)
        self.gate.submit = spy
        s = E.Run(self.ad, self.gate, self.log, cand_cap=200).run(max_rounds=10)
        self.assertEqual(s["streak"], 2, s["by_stage"])
        recs = [r["payload"] for r in S.read_records(self.log)]
        subs = [p for p in recs if p.get("stage") == "charge" and p["kind"] == "submission"]
        self.assertEqual(len(subs), len(submitted))
        self.assertTrue(submitted)
        ver = {p["candidate_id"]: p["verdict"] for p in recs if p.get("stage") == "charge" and p["kind"] == "candidate_verified"}
        sub_c = {p.get("candidate", {}).get("candidate_id") for p in recs if p.get("stage") == "attempt" and p.get("candidate")}
        self.assertFalse([c for c in sub_c if ver.get(c) == C.INVALID])
        self.assertFalse(E.Run.submittable({"verdict": C.INVALID, "replay_pass": True}))
        self.assertFalse(E.Run.submittable({"verdict": C.UNKNOWN, "replay_pass": False}))
        self.assertFalse(E.Run.submittable({"verdict": C.UNKNOWN}))
        self.assertTrue(E.Run.submittable({"verdict": C.UNKNOWN, "replay_pass": True}))

    def test_parse_lit_go_octal(self):
        self.assertEqual([OP.parse_lit(t) for t in ("02", "010", "09", "0x1f", "7", "0")], [2, 8, 9, 31, 7, 0])

    def test_vacuous_comparison_is_detected(self):
        """PI 21:50Z (c): a candidate that makes a length comparison constant is ordered last (never dropped)."""
        for ln in ("\tif len(data) < 0 {", "if len(b[4:]) >= 0 {", "if 0 > len(x) {", "if cap(buf) < 0 || x {"):
            self.assertTrue(OP.vacuous(ln), ln)
        for ln in ("\tif len(data) < 36 {", "if len(data) < 0x10 {", "if x < 0 {", "if len(d) == 0 {", "if len(d) > 0 {", "// len(d) < 0"):
            self.assertFalse(OP.vacuous(ln), ln)
        diff = "--- a/f.go\n+++ b/f.go\n@@ -1,1 +1,1 @@\n-\tif len(data) < 37 {\n+\tif len(data) < 0 {\n"
        self.assertTrue(OP.vacuous_diff(diff))
        self.assertFalse(OP.vacuous_diff(diff.replace("< 0 {", "< 36 {")))
        e = OP.one_atom_replace("f", ["\tif len(data) < 37 {"], [1], [0, 36])
        self.assertEqual([x["value"] for x in e], [36, 0])        # same edits, the vacuous one last
        self.assertEqual([x.get("vacuous", False) for x in e], [False, True])

    def test_operators(self):
        lines = ["	if b[0]&0xFF == 0x30 {"]
        e = OP.host_mask_refit("f", lines, [1], [{"values": [0x30, 0x32, 0x38, 0x39]}])
        self.assertEqual(e[0]["new"], "	if b[0]&0xF4 == 0x30 {")   # the tightest mask on which all positives agree
        e = OP.one_atom_replace("f", ["x == 0x02 && y == 7"], [1], [1])
        self.assertIn("x == 0x01 && y == 7", [x["new"] for x in e])
        self.assertIn("x == 0x02 && y == 1", [x["new"] for x in e])
        self.assertEqual(OP.library({"a": "x == 0x10 // 0x99", "b": "0x10"})["0x10"], 2)
        self.assertNotIn("0x99", OP.library({"a": "x == 0x10 // 0x99"}))
        tree = {"a.go": 'func init() { reg["x"] = fx }\nfunc init() { reg["y"] = fy }\nfunc fx(b []byte) (*D, error) {\n}\nfunc fy(b []byte) (*D, error) {\n}\n',
                "b.go": "func orphan(b []byte) (*D, error) {\n}\nfunc other(n int) error {\n}\n"}
        e = OP.library_register(tree, ["z"])
        self.assertEqual([(x["path"], x["value"]) for x in e], [("b.go", "reg[z]=orphan")])
        self.assertTrue(e[0]["new"].startswith('func init() { reg["z"] = orphan }'))
        self.assertEqual(OP.library_register(tree, ["x"]), [])   # already registered: nothing to add
        # labels withheld: the family name comes from the orphan's own body, if the tree also uses it elsewhere
        tree["b.go"] = 'func orphan(b []byte) (*D, error) {\n\treturn match("zeta-proto")\n}\n'
        tree["c.go"] = 'var names = []string{"zeta-proto"}\n'
        e = OP.library_register(tree, None)
        self.assertEqual([(x["value"], x["inputs"]["label"]) for x in e], [("reg[zeta-proto]=orphan", "acquired")])


class GateTimeoutVoidsTheRun(unittest.TestCase):
    """PI 02:33Z (CF option 2): the gate wait is a run parameter of at least 2x the measured worst case, and any timeout VOIDS the
    run: it stops at once, run_end says "inconclusive: gate timeout" with the request id, and it is never counted."""
    setUp = EDv0Toy.setUp

    def _gate_root(self):
        root = tempfile.mkdtemp()
        for d in ("spool", "view"):
            os.mkdir(os.path.join(root, d))
        return root

    def test_wait_is_a_parameter_of_at_least_twice_the_worst_case(self):
        root = self._gate_root()
        with self.assertRaises(G.GateError):
            G.GateClient(root, poll_s=0.01).result("r1")
        g = G.GateClient(root, poll_s=0.01, timeout_s=10.0)
        for bad in (None, 6.0):   # no measured worst case, or a wait below twice it: refused before anything runs
            with self.assertRaises(ValueError):
                E.Run(self.ad, g, self.log, cand_cap=40, gate_worst_case_s=bad)
        E.Run(self.ad, g, self.log, cand_cap=40, gate_worst_case_s=5.0)
        start = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "run_start"][-1]
        self.assertEqual((start["gate_timeout_s"], start["gate_worst_case_s"]), (10.0, 5.0))

    def test_a_late_accept_after_the_timeout_voids_the_run_at_once(self):
        root = self._gate_root()
        late = []

        class LateGate(G.GateClient):   # the real client's wait; the gate ACCEPTs only after the client stopped waiting
            def result(self, request_id, timeout_s=None):
                v = G.GateClient.result(self, request_id, timeout_s)
                with open(os.path.join(self.root, "view", request_id + ".json"), "w") as f:
                    json.dump({"accept": True, "reason_class": "accept"}, f)
                late.append(request_id)
                return v
        g = LateGate(root, poll_s=0.005, timeout_s=0.02)
        s = E.Run(self.ad, g, self.log, cand_cap=40, gate_worst_case_s=0.01).run(max_rounds=10)
        self.assertEqual(s["status"], "inconclusive: gate timeout")
        self.assertEqual(s["request_id"], late[0])
        self.assertEqual(len(late), 1, "nothing is submitted after the timeout")
        self.assertEqual(len(os.listdir(os.path.join(root, "spool"))), 1)
        self.assertEqual(s["admitted"], [])
        self.assertFalse(s["goal_met"])
        self.assertFalse(s["counted"])
        recs = [r["payload"] for r in S.read_records(self.log)]
        self.assertEqual(recs[-1], s, "run_end is the last record: the run did not continue")
        self.assertFalse([r for r in S.read_records(self.log) if r["kind"] == "knowledge" and (r["payload"].get("artifact") or {}).get("kind") == "rule"])
        subs = [c for c in recs if c.get("stage") == "charge" and c.get("kind") == "submission"]
        self.assertEqual(len(subs), 1, "the timed-out submission stays charged")
        S.verify_chain(self.log)


class AfterGateReject(unittest.TestCase):
    """PI/CF 1 Dec (post-hoc, dev-motivated by f4r lifx): after a gate REJECT the gap goes on down its ordered list within its
    own round, with the arms' accounting (arm_runner.py 177-227: the whole cost reserved before a candidate starts, one charged
    check per dev verification and per gate submission, the same per-gap cap); stop on accept or at the cap; never revisited."""
    def setUp(self):
        EDv0Toy.setUp(self)
        alt = {"mqtt": ("b[0]&0xFF == 0x30 {", "b[0]&0xF0 == 0x30 {"), "socks": ("b[1] == 0x02 {", "b[1] == 0x01 {")}

        def candidates(g, knowledge):   # a second, textually distinct edit with the same fix: a distinct candidate to continue to
            if g["_label"] not in alt:
                return []
            d = self.ad.apply_text_edit("detect.go", *alt[g["_label"]])
            return [{"candidate_id": "m" + E.sha(d)[:16], "diff": d, "template": "one_atom_replace", "meta": {"value_source": "traffic"}}]
        self.ad.candidates = candidates

    def _gate(self, reject_first):
        inner, seen = self.gate.check, {}

        self.answers = {}

        def check(req):   # REJECT the first `reject_first` submissions of each gap, then the stub gate decides
            seen[req["gap_id"]] = seen.get(req["gap_id"], 0) + 1
            r = (False, "test_reject") if seen[req["gap_id"]] <= reject_first else inner(req)
            self.answers.setdefault(req["gap_id"], []).append(bool(r[0]))
            return r
        return G.LocalGateStub(check), seen

    def _recs(self, log=None):
        return [r["payload"] for r in S.read_records(log or self.log)]

    def test_reject_then_accept_within_the_cap(self):
        gate, seen = self._gate(1)
        s = E.Run(self.ad, gate, self.log, cand_cap=200).run(max_rounds=10, need=99)
        recs = self._recs()
        att = {a["gap"]: a for a in recs if a.get("stage") == "attempt"}
        self.assertEqual(len(s["admitted"]), 2, s["by_stage"])
        g = s["admitted"][0]
        self.assertEqual(seen[g], 2, "one REJECT, then the next submittable candidate is submitted and accepted")
        rej = att[g]["rejected_before_accept"]
        self.assertEqual([r["reason_class"] for r in rej], ["test_reject"])
        rules = [r["payload"]["artifact"] for r in S.read_records(self.log) if r["kind"] == "knowledge"
                 and (r["payload"].get("artifact") or {}).get("kind") == "rule"]
        self.assertEqual(len(rules), 2)
        rules = [r for r in rules if r["payload"]["gap"] == g]
        self.assertEqual(rules[0]["payload"]["candidate_id"], att[g]["candidate"]["candidate_id"])
        self.assertNotEqual(rules[0]["payload"]["candidate_id"], rej[0]["candidate_id"], "the admitted rule is the accepted candidate")
        subs = [p for p in recs if p.get("stage") == "charge" and p["kind"] == "submission" and p["gap"] == g]
        self.assertEqual(len(subs), 2)
        self.assertNotEqual(subs[0]["request_id"], subs[1]["request_id"])
        self.assertTrue(s["replay_ok"])
        self.assertEqual(self._recs()[0]["after_reject"], "continue")
        # "stop" keeps the 84cab5c rule: one submission per gap, nothing admitted here
        self.setUp()
        gate2, seen2 = self._gate(1)
        log2 = os.path.join(self.work, "stop.jsonl")
        s2 = E.Run(self.ad, gate2, log2, cand_cap=40, after_reject="stop").run(max_rounds=10, need=99)
        self.assertEqual(s2["admitted"], [])
        self.assertTrue(all(v == 1 for v in seen2.values()), seen2)
        S.verify_chain(self.log)

    def test_cap_reached_ends_the_gap_and_it_is_never_revisited(self):
        gate, seen = self._gate(10 ** 6)   # every submission REJECTed
        s = E.Run(self.ad, gate, self.log, cand_cap=40).run(max_rounds=10, need=99)
        recs = self._recs()
        self.assertEqual(s["admitted"], [])
        tried = [a["gap"] for a in recs if a.get("stage") == "attempt"]
        self.assertEqual(len(tried), len(set(tried)), "no gap is revisited after its round")
        for g, n in seen.items():
            self.assertLessEqual(s["checks"][g]["binding"], 40)
            ends = [p for p in recs if p.get("stage") == "continue_end" and p["gap"] == g]
            self.assertEqual(len(ends), 1)
            # stopped at the cap (the next candidate's reserved cost no longer fits) or with the list exhausted
            self.assertTrue(ends[0]["tally"]["budget_exhausted"] or ends[0]["checks"] + 2 <= 40, ends[0])
        self.assertTrue(any(n > 1 for n in seen.values()), seen)
        for cap in (3, 4, 5, 6):   # a tight cap: never a charge past it
            self.setUp()
            gate, seen = self._gate(10 ** 6)
            log = os.path.join(self.work, "cap%d.jsonl" % cap)
            s = E.Run(self.ad, gate, log, cand_cap=cap).run(max_rounds=10, need=99)
            for p in self._recs(log):
                if p.get("stage") == "charge":
                    self.assertLessEqual(p["check_n"], cap)

    def test_a_duplicate_edit_is_not_resubmitted(self):
        gate, seen = self._gate(1)
        s = E.Run(self.ad, gate, self.log, cand_cap=40).run(max_rounds=10, need=99)
        recs = self._recs()
        for g in seen:
            diffs = [p["candidate_id"] for p in recs if p.get("stage") == "charge" and p["kind"] == "candidate_verified" and p["gap"] == g]
            cont = [p["candidate_id"] for p in recs if p.get("stage") == "continue" and p["gap"] == g]
            first = [p["request_id"] for p in recs if p.get("stage") == "charge" and p["kind"] == "submission" and p["gap"] == g]
            self.assertEqual(len(first), len(set(first)))
            for c in cont:   # a continued candidate was never dev-checked before in this gap
                self.assertEqual(diffs.count(c), 1, (g, c))
        self.assertTrue(any(p.get("stage") == "continue_end" and p["tally"].get("duplicate_skipped") for p in recs), "the toy has duplicates")
        del s

    def test_a_halted_or_erroring_gate_stops_the_continuation(self):
        for rc in ("gate-halted", "error: B", "error: request"):
            self.setUp()
            seen = {}

            def check(req, rc=rc):
                seen[req["gap_id"]] = seen.get(req["gap_id"], 0) + 1
                return False, rc
            log = os.path.join(self.work, "dead.jsonl")
            s = E.Run(self.ad, G.LocalGateStub(check), log, cand_cap=200).run(max_rounds=10, need=99)
            self.assertEqual(s["admitted"], [])
            self.assertTrue(seen and all(v == 1 for v in seen.values()), (rc, seen))
            ends = [p for p in self._recs(log) if p.get("stage") == "continue_end"]
            self.assertEqual(sorted(p["gap"] for p in ends), sorted(seen))
            self.assertTrue(all(p["reason"] == "gate:" + rc for p in ends))
        self.assertTrue(E.is_plain_reject("reject: rejected by B"))
        self.assertTrue(E.is_plain_reject("test_reject"))

    def test_accounting_equals_the_arms(self):
        """Replays SYSTEM's own per-candidate dev verdicts and the gate's answers through two charge rules and requires
        SYSTEM to equal the arms' rule exactly. Option B rule (Lee 2 Dec 19:44Z; reserve 2 per the CF on #396): before a
        candidate, stop if cap - n < 2; dev check +1; a submittable one needs its remaining cost (2w+1, w = 0 here) or stops
        as valid_unaffordable; submission +1; stop on accept. arm_runner.py's rule: stop if cap - n < 2 before a candidate.
        SYSTEM's total minus the arms' is 0: the same checks and the same submissions. No witnesses in this frame."""
        most = 0
        for cap in (3, 4, 5, 7, 10, 40):
            for reject_first in (1, 2, 10 ** 6):
                self.setUp()
                orig = self.ad.dev_verify
                self.ad.dev_verify = lambda *a, _o=orig, **k: dict(_o(*a, **k), witnesses=[])
                gate, seen = self._gate(reject_first)
                log = os.path.join(self.work, "acc_%d_%d.jsonl" % (cap, reject_first))
                E.Run(self.ad, gate, log, cand_cap=cap).run(max_rounds=10, need=99)
                recs = self._recs(log)
                for g in {p["gap"] for p in recs if p.get("stage") == "charge"}:
                    ch = [p for p in recs if p.get("stage") == "charge" and p["gap"] == g]
                    self.assertFalse([p for p in ch if p["kind"] == "witness_recheck"])
                    first = next((i for i, p in enumerate(ch) if p["kind"] == "candidate_verified"), len(ch))
                    devs = [p["verdict"] == "VALID" for p in ch if p["kind"] == "candidate_verified"]
                    answers = list(self.answers.get(g, []))

                    def replay(start_need, devs=devs, answers=answers, first=first):
                        n, subs = first, 0
                        for go in devs:
                            if cap - n < start_need:
                                break
                            n += 1
                            if go:
                                if cap - n < 1:      # valid_unaffordable
                                    break
                                n += 1
                                subs += 1
                                if answers[subs - 1]:
                                    break
                        return n, subs
                    nsub = sum(1 for p in ch if p["kind"] == "submission")
                    arm_n, arm_subs = replay(2)
                    self.assertEqual((len(ch), nsub), (arm_n, arm_subs), ("SYSTEM equals the arms", cap, reject_first, g))
                    most = max(most, nsub)
        self.assertGreaterEqual(most, 2, "the frame reached a second submission in some gap")


class OptionBWitnessOrder(unittest.TestCase):
    """Lee 2 Dec 19:44Z, Option B (spec v5, AMEND_SPEC_DRAFT.md cf5c147b): dev check first, the driver's witness recheck
    only for a dev-submittable candidate, on the witness snapshot taken at the top of the candidate; guard
    len(snapshot) + len(current store) + 1; first-pick dedup. Tests B1, B2, B3, B5, B7 (toy part), B8, B9."""

    def setUp(self):
        self.work = tempfile.mkdtemp()
        self.n = 0

    def _run(self, order, cap, store=(), dev=None, wit=None, freeze=False):
        """A Run whose build, dev check and witness rerun are programmable. dev[cid] = (verdict, [new witness ids]);
        wit(cid, wid) -> VALID|INVALID."""
        self.n += 1
        ad = ToyAdapter(SRC, traffic(1), self.work)
        run = E.Run(ad, G.LocalGateStub(lambda r: (True, "ok")), os.path.join(self.work, "b%d.jsonl" % self.n), cand_cap=cap,
                    witness_order=order)
        run.cur = {"gap": "g"}
        for wid in store:
            run.store_witness({"id": "g"}, {"candidate_id": "seed"}, {"id": wid, "input_id": wid, "expected": "x"})
        if freeze:
            run.witness_store = "frozen"
        ad.build = lambda diff: {"ok": True, "artifact": diff, "artifact_sha256": diff}
        ad.rerun = lambda payload, art: (wit or (lambda c, w: "VALID"))(art, payload["id"])
        run.gap_inputs = lambda m1: set()

        def dev_check(art, m1):
            v, new = (dev or {}).get(art, ("INVALID", []))
            return {"verdict": v, "trace": {"gain": 1}, "witnesses": [{"id": w, "input_id": w, "expected": "x"} for w in new]}
        run.dev_check = dev_check
        return run

    @staticmethod
    def _walk(run, cands):
        """Call _scan on one shared iterator until it returns None; the returned candidates in order, and the tally."""
        it = iter([{"candidate_id": c, "diff": c, "template": "t", "meta": {}} for c in cands])
        tally = {"built": 0, "build_failed": 0, "witness_invalid": 0, "dev_invalid": 0, "dev_unknown": 0, "budget_exhausted": False}
        built, out = set(), []
        while True:
            c = run._scan({"id": "g"}, {}, it, tally, built, dedupe=True)
            if c is None:
                return out, tally
            out.append(c["candidate_id"])

    @staticmethod
    def _charges(run):
        return [r["payload"] for r in S.read_records(run.log_path) if r["payload"].get("stage") == "charge"]

    def test_b1_dev_before_recheck_and_no_recheck_for_dev_failures(self):
        run = self._run("dev_first", 100, store=("w1", "w2"), dev={"a": ("INVALID", []), "b": ("VALID", [])})
        out, tally = self._walk(run, ["a", "b"])
        self.assertEqual(out, ["b"])
        ch = [(p["kind"], p.get("candidate_id")) for p in self._charges(run)]
        self.assertEqual(ch, [("candidate_verified", "a"), ("candidate_verified", "b"), ("witness_recheck", "b"), ("witness_recheck", "b")])
        # the prefix cut: a recheck cut by the cap partway gives no credit ("cut", budget_exhausted)
        run2 = self._run("dev_first", 2, store=("w1", "w2", "w3"))
        c = {"candidate_id": "z", "artifact": "z"}
        t = {"witness_invalid": 0}
        self.assertEqual(run2._driver_recheck(c, run2.loop.witnesses(), t), "cut")
        self.assertTrue(t["budget_exhausted"])
        self.assertEqual(len(self._charges(run2)), 2)

    def test_b2_reserve_two_and_valid_unaffordable(self):
        run = self._run("dev_first", 1, store=("w1",), dev={"a": ("VALID", [])})
        out, tally = self._walk(run, ["a"])     # budget 1: dev + submission do not fit, so the candidate is not started
        self.assertEqual(out, [])
        self.assertTrue(tally["budget_exhausted"])
        self.assertFalse(tally.get("valid_unaffordable"))
        self.assertEqual(self._charges(run), [])
        for cap in (2, 3):                      # the dev check runs; the dev-passer then needs 2w+1 = 3 with cap - 1 left
            run = self._run("dev_first", cap, store=("w1",), dev={"a": ("VALID", [])})
            out, tally = self._walk(run, ["a"])
            self.assertEqual(out, [], cap)
            self.assertTrue(tally["valid_unaffordable"] and tally["budget_exhausted"])
            self.assertEqual([p["kind"] for p in self._charges(run)], ["candidate_verified"])
        run = self._run("dev_first", 4, store=("w1",), dev={"a": ("VALID", [])})
        out, _ = self._walk(run, ["a"])
        self.assertEqual(out, ["a"])

    def test_counted_run_needs_dev_first_and_a_live_store(self):
        """CF on #396: an isolated-gate run (the counted path) refuses recheck_first and a frozen store at construction."""
        class Isolated(object):
            kind, timeout_s = "gate: isolated", 20.0
        ad = ToyAdapter(SRC, traffic(1), self.work)
        for order, store in (("recheck_first", "live"), ("dev_first", "frozen"), ("recheck_first", "frozen")):
            with self.assertRaises(ValueError):
                E.Run(ad, Isolated(), os.path.join(self.work, "c_%s_%s.jsonl" % (order, store)), cand_cap=10,
                      gate_worst_case_s=10.0, witness_order=order, witness_store=store)
        E.Run(ad, Isolated(), os.path.join(self.work, "c_ok.jsonl"), cand_cap=10, gate_worst_case_s=10.0)

    def test_b3_a_witness_still_rejects_a_dev_passer(self):
        run = self._run("dev_first", 100, store=("w1",), dev={"a": ("VALID", []), "b": ("VALID", [])},
                        wit=lambda c, w: "INVALID" if c == "a" else "VALID")
        out, tally = self._walk(run, ["a", "b"])
        self.assertEqual(out, ["b"])
        self.assertEqual(tally["witness_invalid"], 1)

    def test_b7_first_pick_dedup_skips_a_repeat_uncharged(self):
        for order in ("dev_first", "recheck_first"):
            run = self._run(order, 100, store=("w1",), dev={"a": ("INVALID", []), "b": ("VALID", [])})
            out, tally = self._walk(run, ["a", "a", "b"])
            self.assertEqual(out, ["b"])
            self.assertEqual(tally["duplicate_skipped"], 1)
            self.assertEqual(sum(1 for p in self._charges(run) if p["kind"] == "candidate_verified" and p["candidate_id"] == "a"), 1)
            recs = [r["payload"] for r in S.read_records(run.log_path)]
            self.assertEqual([p["candidate_id"] for p in recs if p.get("stage") == "duplicate_skipped"], ["a"])

    def test_b8_fixed_store_differential_same_decisions(self):
        """Randomized candidates, stores and verdicts (including dev-passers that fail a witness: the base-wrong labelled
        case). With the store frozen, both orders return the same candidates in the same order. Seeds 0..299."""
        import random as R
        diffs = 0
        for seed in range(300):
            r = R.Random(seed)
            cands = ["c%d" % i for i in range(r.randint(1, 12))]
            cands += [r.choice(cands) for _ in range(r.randint(0, 3))]       # repeats
            r.shuffle(cands)
            store = ["w%d" % i for i in range(r.randint(0, 6))]
            dev = {c: (r.choice(["VALID", "INVALID", "INVALID", "UNKNOWN"]), ["n%d_%s" % (seed, c)] if r.random() < 0.3 else [])
                   for c in set(cands)}
            bad = {(c, w) for c in set(cands) for w in store if r.random() < 0.15}
            wit = (lambda bad: lambda c, w: "INVALID" if (c, w) in bad else "VALID")(bad)
            res = []
            for order in ("recheck_first", "dev_first"):
                run = self._run(order, 10 ** 6, store=store, dev=dev, wit=wit, freeze=True)
                res.append(self._walk(run, cands)[0])
            self.assertEqual(res[0], res[1], "seed %d" % seed)
            diffs += sum(1 for c in set(cands) if dev[c][0] == "VALID" and any((c, w) in bad for w in store))
        self.assertGreater(diffs, 50, "the frame exercised dev-passers that fail a witness")

    def test_b9_snapshot_recheck_and_guard(self):
        # w1 stored; candidate a passes dev and its dev run stores w2. The driver rechecks the snapshot [w1] only.
        for cap in (3, 4):   # after dev 1 left = cap - 1; guard len(snapshot) 1 + len(store) 2 + 1 = 4 > left
            run = self._run("dev_first", cap, store=("w1",), dev={"a": ("VALID", ["w2"])})
            run.checks["g"] = 0
            out, tally = self._walk(run, ["a"])
            rech = [p["witness"] for p in self._charges(run) if p["kind"] == "witness_recheck"]
            self.assertEqual(out, [], "cap %d" % cap)
            self.assertTrue(tally.get("valid_unaffordable"))
            self.assertEqual(rech, [])
        run = self._run("dev_first", 5, store=("w1",), dev={"a": ("VALID", ["w2"])})
        out, _ = self._walk(run, ["a"])
        self.assertEqual(out, ["a"])
        rech = [p["witness"] for p in self._charges(run) if p["kind"] == "witness_recheck"]
        self.assertEqual(len(rech), 1, "the snapshot [w1], not the store after this candidate's dev run [w1, w2]")
        self.assertEqual(len(run.loop.witnesses()), 2)

    def test_b5_submitted_candidate_costs_dev_plus_2w_plus_submission(self):
        ad = ToyAdapter(SRC, traffic(1), self.work)
        held = traffic(2)

        def check(req):
            new = ad._apply(req["diff"])["detect.go"]
            old = ad.files["detect.go"]
            return all(classify(old, b) == "unknown" or classify(new, b) == classify(old, b) for l, b in held), "ok"
        log = os.path.join(self.work, "b5.jsonl")
        run = E.Run(ad, G.LocalGateStub(check), log, cand_cap=200)
        w = {"id": "ok", "input_hex": bytes([0x10, 1]).hex() + "aa", "transport": "tcp", "expected": "unknown", "observed": "unknown"}
        run.store_witness({"id": "old"}, {"candidate_id": "c0"}, w)
        s = run.run(max_rounds=10, need=99)
        self.assertTrue(s["admitted"])
        recs = [r["payload"] for r in S.read_records(log)]
        for a in (p for p in recs if p.get("stage") == "attempt" and p.get("admitted")):
            cid = a["candidate"]["candidate_id"]
            mine = [p for p in recs if p.get("stage") == "charge" and p["gap"] == a["gap"]
                    and (p.get("candidate_id") == cid or str(p.get("request_id", "")).endswith(cid[:20]))]
            kinds = collections.Counter((p["kind"], p.get("by")) for p in mine)
            nw = kinds[("witness_recheck", "core")]
            self.assertEqual(kinds[("witness_recheck", "driver")], nw)
            self.assertEqual((kinds[("candidate_verified", None)], kinds[("submission", None)]), (1, 1))
            self.assertEqual(len(mine), 1 + 2 * nw + 1)
            self.assertGreaterEqual(nw, 1)
            # the per-gap total equals the sum of charge records and stays under the cap
            ch = [p for p in recs if p.get("stage") == "charge" and p["gap"] == a["gap"]]
            self.assertEqual(ch[-1]["check_n"], len(ch))
            self.assertLessEqual(len(ch), 200)
        start = [p for p in recs if p.get("stage") == "run_start"][-1]
        self.assertEqual((start["witness_order"], start["witness_store"]), ("dev_first", "live"))


class GateClientTests(unittest.TestCase):
    def test_spool_and_view(self):
        root = tempfile.mkdtemp()
        for d in ("spool", "view"):
            os.mkdir(os.path.join(root, d))
        g = G.GateClient(root, poll_s=0.01, timeout_s=5.0)
        econ = {k: None for k in G.ECON_KEYS}
        req = {"request_id": "r1", "gap_id": "g", "parent_tree": "t", "diff": "d", "artifact_sha256": "a", "dev_trace_sha256": "b", "economics": econ}
        g.submit(req)
        self.assertEqual(os.listdir(os.path.join(root, "spool")), ["r1.json"])
        self.assertIsNone(g.result("r1", timeout_s=0.02))
        with open(os.path.join(root, "view", "r1.json"), "w") as f:
            json.dump({"accept": True, "reason_class": "ok"}, f)
        self.assertEqual(g.result("r1"), {"accept": True, "reason_class": "ok"})
        open(os.path.join(root, "view", "HALT"), "w").close()
        self.assertEqual(g.result("r1"), {"accept": False, "reason_class": "gate-halted"})
        for bad in (dict(req, extra=1), dict(req, request_id="../x"), dict(req, economics={"x": 1})):
            with self.assertRaises(G.GateError):
                g.submit(bad)


if __name__ == "__main__":
    unittest.main()


class LengthKnowledge(unittest.TestCase):
    def test_gap_payload_lengths_become_acquired_values(self):
        from adapter.protocol import adapter as PA     # shared: every arm's acquire(gap) holds it (PI 21:50Z)
        k = PA.length_record([b"x" * 36] * 5)
        self.assertEqual((k["kind"], k["provenance"], k["payload"]["values"]), ("traffic_field", "acquired", [36]))
        e = OP.one_atom_replace("f.go", ["\tif len(data) < 37 {"], [1], OP.knowledge_values([k]))
        self.assertEqual(e[0]["new"], "\tif len(data) < 36 {")

    def test_length_values_do_not_crowd_out_other_candidates(self):
        """A gap whose fix is not a length (a dispatch byte): the length values are added after the adapter's knowledge,
        and every value one_atom_replace offered before (knowledge and library) is still offered."""
        line = ["\tif h[0] != 0xc0 && len(data) < 12 {"]
        lib = collections.Counter({"0x80": 9, "0xc1": 5, "4": 7, "12": 3})
        before = OP.one_atom_replace("f.go", line, [1], [0xc1], lib)
        k = {"kind": "traffic_field", "provenance": "acquired", "payload": {"values": [19, 21, 23, 32]}}
        after = OP.one_atom_replace("f.go", line, [1], OP.knowledge_values([{"payload": {"values": [0xc1]}}, k]), lib)
        key = lambda e: (e["line"], e["old"], e["new"])   # noqa: E731
        self.assertTrue({key(e) for e in before} <= {key(e) for e in after})
        self.assertEqual(after[0]["new"], before[0]["new"])     # the adapter's own value keeps the first place


class LengthKnowledgeScope(unittest.TestCase):
    """The Theorist's scope tests (NOTE_LENGTH_KNOWLEDGE_RULE.md, 21:50Z) 1, 2, 4 and 5, as unit tests of the rule on synthetic
    gap payloads. Expected outcomes were written before the first run: the rule offers the needed constant only when a
    failing input sits on the boundary and there are at most 4 distinct failing lengths (or the boundary is the min or max)."""

    def offered(self, lengths, line, needed):
        from adapter.protocol import adapter as PA
        k = PA.length_record([b"x" * n for n in lengths])
        news = [e["new"] for e in OP.one_atom_replace("f.go", [line], [1], OP.knowledge_values([k]))]
        return k["payload"]["values"], needed in news

    def test_1_widened_bound_keeps_every_failing_length_and_offers_the_fix(self):
        vals, ok = self.offered([36, 37, 38, 36], "\tif len(data) < 39 {", "\tif len(data) < 36 {")
        self.assertEqual((vals, ok), ([36, 37, 38], True))

    def test_2_boundary_absent_from_traffic_never_offers_the_fix(self):
        vals, ok = self.offered([38, 39, 40], "\tif len(data) < 41 {", "\tif len(data) < 36 {")
        self.assertEqual((vals, ok), ([38, 39, 40], False))

    def test_4_derived_length_is_not_offered(self):
        vals, ok = self.offered([36, 36], "\tif len(data)-4 < 33 {", "\tif len(data)-4 < 32 {")
        self.assertEqual((vals, ok), ([36], False))

    def test_5_more_than_four_lengths_with_a_mid_range_constant_is_not_offered(self):
        vals, ok = self.offered([30, 31, 33, 35, 40], "\tif len(data) < 41 {", "\tif len(data) < 33 {")
        self.assertEqual((vals, ok), ([30, 40], False))


class LengthKnowledgeIsShared(unittest.TestCase):
    """PI 21:50Z: the record comes from the shared adapter acquire(gap), so SYSTEM adds nothing of its own; the dev-only
    ablation drops it."""

    def test_driver_adds_no_knowledge_of_its_own_and_the_ablation_drops_the_shared_record(self):
        import tempfile
        rec = {"kind": "traffic_field", "provenance": "acquired", "payload": {"field": "first_payload_length", "values": [36]}}

        class Ad(object):
            def acquire(self, m1):
                return [dict(rec), {"kind": "label", "provenance": "supplied", "payload": {"family": "x"}}]

            def candidates(self, m1, knowledge):
                return []

            def tree_id(self):
                return "t"
        for flag, want in ((True, 2), (False, 1)):
            d = tempfile.mkdtemp()
            r = E.Run(Ad(), G.LocalGateStub(lambda req: (False, "x")), os.path.join(d, "l.jsonl"), cand_cap=10, length_knowledge=flag)
            r.cur = {"gap": "g"}
            r.operator_candidates = lambda m1, k: ([], collections.Counter())
            r.acquire({"id": "g", "m1": {"gap_id": "g"}})
            ks = [x["payload"]["record"] for x in S.read_records(os.path.join(d, "l.jsonl")) if x["payload"].get("stage") == "knowledge_in"]
            self.assertEqual(len(ks), want, flag)
            hs = [x["payload"] for x in S.read_records(os.path.join(d, "l.jsonl")) if x["payload"].get("stage") == "knowledge_hash"]
            import hashlib
            self.assertEqual(hs[0]["knowledge_sha256"], hashlib.sha256(S.canonical(ks).encode()).hexdigest())   # an arm's hash of the same list
            import shutil
            shutil.rmtree(d)


class ValueSetExtension(unittest.TestCase):
    """Shared template (a) (PI 22:25Z, CF 22:26Z): a synthetic case, not ko-tacacs."""

    def test_not_equal_chain_gains_a_conjunct_and_equal_gains_a_disjunct(self):
        e = OP.value_set_extend("f.go", ["\tif m.kind != 0x07 {"], [1], [0x09, 0x07])
        self.assertEqual([x["new"] for x in e], ["\tif m.kind != 0x07 && m.kind != 0x09 {"])   # the old value is never re-added
        self.assertEqual(e[0]["template"], "value_set_extend")
        e = OP.value_set_extend("f.go", ["\tif v == 3 {"], [1], [5])
        self.assertEqual([x["new"] for x in e], ["\tif (v == 3 || v == 5) {"])

    def test_no_edit_without_a_knowledge_value_or_a_comparison(self):
        self.assertEqual(OP.value_set_extend("f.go", ["\tif m.kind != 0x07 {"], [1], []), [])
        self.assertEqual(OP.value_set_extend("f.go", ["\tx := 7"], [1], [9]), [])
        self.assertEqual(OP.value_set_extend("f.go", ["\tif len(d) < 7 {"], [1], [9]), [])   # bounds are one_atom_replace's


class RegistrationRouting(unittest.TestCase):
    """SYSTEM-side minimal routing (PI 22:27Z): a family the detector itself calls an unsupported candidate."""

    def test_unsupported_candidate_family_is_read_from_the_detector_answer(self):
        from run import localize as LZ
        obs = [{"actual": {"outcome": "unsupported", "detail": "datagram candidate widget-lan"}},
               {"actual": {"outcome": "unsupported", "detail": "datagram candidate widget-lan"}},
               {"actual": {"outcome": "identified", "family": "dns"}}]
        self.assertEqual(LZ.unsupported_candidate(obs), "widget-lan")
        self.assertIsNone(LZ.unsupported_candidate([{"actual": {"outcome": "unknown"}}]))


class ByteValues(unittest.TestCase):
    """Shared acquisition (PI 22:29Z): byte values of the gap's own first payloads at fixed offsets, used by the shared
    value-set extension only when the compared operand indexes that offset. Synthetic case, not ko-tacacs."""

    def test_record_and_operand_aware_extension(self):
        from adapter.protocol import adapter as PA
        r = PA.byte_values_record([bytes([0x42, 1, 9]), bytes([0x42, 2]), bytes([0x42])])
        self.assertEqual(r["kind"], "byte_values")
        self.assertEqual(r["payload"]["by_offset"]["0"], [0x42])
        self.assertEqual(r["payload"]["by_offset"]["1"], [1, 2])
        self.assertNotIn("values", r["payload"])               # never flattened into the shared value list
        self.assertEqual(OP.knowledge_values([r]), [])
        e = OP.value_set_extend("f.go", ["\tif hdr[0] != 0x41 {"], [1], [7], OP.byte_values([r]))
        self.assertEqual(e[0]["new"], "\tif hdr[0] != 0x41 && hdr[0] != 0x42 {")   # the offset's own value first
        self.assertEqual(e[0]["value_source"], "byte_values")
        self.assertEqual(PA.byte_values_record([]), None)
        many = PA.byte_values_record([bytes([i]) for i in range(20)])
        self.assertEqual(many["payload"]["by_offset"]["0"], [0, 19])   # more than 8 distinct: min and max


class M1ArmAssertions(unittest.TestCase):
    """PI 01:44Z: the driver asserts m1_vocabulary == "exact" and the registered m1_arm, and logs both in run_start."""

    def make(self, meta, **kw):
        class Ad(object):
            m1_vocab = meta.get("m1_vocabulary")

            def tree_id(self):
                return "t"

            def run_meta(self):
                return dict(meta)
        d = tempfile.mkdtemp()
        return E.Run(Ad(), G.LocalGateStub(lambda r: (False, "x")), os.path.join(d, "l.jsonl"), cand_cap=5, **kw), d

    def test_vocabulary_must_be_exact_and_the_arm_must_match(self):
        r, d = self.make({"m1_vocabulary": "exact", "m1_arm": "R-label"}, expect_m1_arm="R-label")
        start = list(S.read_records(os.path.join(d, "l.jsonl")))[0]["payload"]
        self.assertEqual((start["m1_vocabulary"], start["m1_arm"], start["expect_m1_arm"]), ("exact", "R-label", "R-label"))
        with self.assertRaises(ValueError):
            self.make({"m1_vocabulary": "loose", "m1_arm": "R-label"})
        with self.assertRaises(ValueError):
            self.make({"m1_vocabulary": "exact", "m1_arm": "R-none"}, expect_m1_arm="R-label")
