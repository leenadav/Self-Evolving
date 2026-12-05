"""--meters (dev-only opt-in): separate keys only; charge totals, the cap arithmetic and every existing key unchanged."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)


def run_toy(**kw):
    import tempfile
    from core import store as S
    from run import edv0 as E, gate_client as G
    import test_edv0_run as T
    work = tempfile.mkdtemp()
    ad = T.ToyAdapter(T.SRC, T.traffic(1), work)
    log = os.path.join(work, "run.jsonl")
    r = E.Run(ad, G.LocalGateStub(lambda req: (True, "ok")), log, cand_cap=40, seed=0, **kw)
    s = r.run(max_rounds=10)
    return r, s, [x["payload"] for x in S.read_records(log)]


def strip(recs):
    """Records without the meters keys/records and without timing or temp-path fields."""
    out = []
    for p in recs:
        if p.get("stage") == "meters":
            continue
        out.append({k: v for k, v in p.items() if k != "meters"})
    return out


class Meters(unittest.TestCase):
    def test_off_writes_nothing_new(self):
        _, _, recs = run_toy()
        self.assertFalse(any("meters" in p or p.get("stage") == "meters" for p in recs))

    def test_on_keeps_charges_and_cap(self):
        r0, s0, recs0 = run_toy()
        r1, s1, recs1 = run_toy(meters=True)
        self.assertTrue(recs1[0]["meters"])
        self.assertEqual(r0.checks, r1.checks, "charge totals per gap")
        self.assertEqual(r0.check_counts(), r1.check_counts())
        ch0 = [(p["gap"], p["kind"], p["check_n"], p["cap"]) for p in recs0 if p.get("stage") == "charge"]
        ch1 = [(p["gap"], p["kind"], p["check_n"], p["cap"]) for p in recs1 if p.get("stage") == "charge"]
        self.assertEqual(ch0, ch1)
        self.assertEqual([p.get("stage") for p in strip(recs0)[1:]], [p.get("stage") for p in strip(recs1)[1:]])
        self.assertEqual((s0["streak"], len(s0["admitted"])), (s1["streak"], len(s1["admitted"])))

    def test_gap_totals_add_up(self):
        r, _, recs = run_toy(meters=True)
        charges = [p for p in recs if p.get("stage") == "charge"]
        self.assertTrue(all(set(p["meters"]) == set(r.METERS) for p in charges))
        for m in (p for p in recs if p.get("stage") == "meters"):
            mine = [p["meters"] for p in charges if p["gap"] == m["gap"]]
            self.assertEqual(m["checks"], len(mine))
            for k in r.METERS:
                self.assertEqual(m["charged"][k], sum(x[k] or 0 for x in mine), k)

    def test_unseen_cost_is_none_not_zero(self):
        r, _, recs = run_toy(meters=True)
        sub = [p for p in recs if p.get("stage") == "charge" and p["kind"] == "submission"]
        self.assertTrue(sub and all(p["meters"]["gate_bits"] == 1 and p["meters"]["builds"] is None for p in sub))

    def test_probe_meters_count_the_negatives(self):
        from run import threshold as TS
        import test_threshold as TT
        import test_typed_admission as TA
        site = {"path": "f.go", "start_line": 1, "end_line": len(TT.LINES)}
        pid = "f_go_%d_0" % TT.line_of("len(data) < 37")
        run = lambda d, ids: {i: "EVOPROBE%s 36\n" % pid for i in ids}
        _, i0 = TS.search(TA.Ad(), [site], {}, {}, lambda p: TT.SRC, TT.unified, runner=run)
        _, i1 = TS.search(TA.Ad(), [site], {}, {}, lambda p: TT.SRC, TT.unified, runner=run, typing=True, labels="withheld")
        self.assertEqual((i0["_meters"]["replays"], i1["_meters"]["replays"]), (2, 4), "typing's negatives are metered replays")
        self.assertEqual((i0["_meters"]["observed_values"], i1["_meters"]["observed_values"]), (2, 4))


if __name__ == "__main__":
    unittest.main()
