import json, os, sys, tempfile, hashlib, unittest, types, itertools, random
sys.path.insert(0, os.path.dirname(__file__))
import learner

def unit_in(s, want):
    for i in itertools.count():
        u = f"u{i}.pcap"
        if learner.in_s(u) == want: yield u
def units(n, want, pre="u"):
    out = []; g = unit_in(None, want)
    while len(out) < n:
        u = next(g)
        if u not in out: out.append(u)
    return out

def make(tmp, flows, protos):
    lab = os.path.join(tmp, "lab.jsonl")
    with open(lab, "w") as f:
        for u, tr, hexmsg, label in flows: f.write(json.dumps(dict(pcap=u, proto=tr, c2s=hexmsg, label=label, confidence="DPI")) + "\n")
    mod = os.path.join(tmp, "md.py")
    open(mod, "w").write("P = %r\ndef build(entries):\n    out = {}\n    for label, transport, conf, source, msgs in entries:\n        out.setdefault((label, transport), []).append((conf, source, msgs))\n    return out\n" % (protos,))
    return lab, mod

def go(tmp, flows, protos, nreq=5, cap=30):
    lab, mod = make(tmp, flows, protos)
    a = types.SimpleNamespace(labelled=lab, descriptions_module=mod, out=os.path.join(tmp, "out"), nreq=nreq, cap=cap, ncert_tcp=0, ncert_udp=0)
    return learner.run(a)

C = lambda h, off: {"kind": "const", "hex": h, "offset": off}
def msg(*fields): return {"name": "m", "message_length": None, "length_is_observable": False, "fields": list(fields)}
def proto(label, tr, *fields): return (label, tr, "high", "test", [msg(*fields)])

class T(unittest.TestCase):
    def corpus(self, n_s=40, n_v=12):
        S = units(n_s, True); V = units(n_v, False)
        rng = random.Random(1); flows = []
        for u in S + V:
            for k in range(3):
                flows.append((u, "tcp", bytes(rng.randrange(256) for _ in range(20)).hex(), "OTHER"))
        return flows, S, V

    def test_clean_rule_survives_hit_rule_is_cut_and_hash_is_deterministic(self):
        flows, S, V = self.corpus()
        good = proto("GOOD", "tcp", C("deadbeef", 0), C("cafe", 8))
        bad = proto("BAD", "tcp", C("aa", 0))                                   # 1 byte: negatives (random) contain it
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            o1 = go(t1, flows, [good, bad]); o2 = go(t2, flows, [good, bad])
            names = [c["protocol"] for c in o1["strata"]["tcp-c2s"]["candidates"]]
            self.assertIn("GOOD", names); self.assertNotIn("BAD", names)
            self.assertEqual(o1["list_sha256"], o2["list_sha256"]); self.assertEqual(o1["weights_sha256"], o2["weights_sha256"])

    def test_reach_cap_removes_deep_rungs(self):
        flows, S, V = self.corpus(n_v=6)
        deep = proto("DEEP", "tcp", C("deadbeef", 0), C("cafe", 40))            # offset 40 is beyond every 20-byte message
        with tempfile.TemporaryDirectory() as t:
            o = go(t, flows, [deep], nreq=3)
            names = [c["protocol"] for c in o["strata"].get("tcp-c2s", {"candidates": []})["candidates"]]
            c = [c for c in o["strata"]["tcp-c2s"]["candidates"] if c["protocol"] == "DEEP"] if "tcp-c2s" in o["strata"] else []
            # the deep atom is unreachable, so the chosen rung can only use the shallow atom
            for x in c: self.assertLessEqual(x["extent"], 20)
            self.assertGreater(o["stats"]["tcp-c2s"].get("rungs_cut_reach", 0), 0)

    def test_near_miss_cut_and_header_screen(self):
        flows, S, V = self.corpus()
        # 5 negatives differ from the rule's constant in exactly one byte: fragile
        rule = proto("NEAR", "tcp", C("deadbeef", 0), C("cafe", 8))
        extra = []
        for i, u in enumerate(S[:5]): extra.append((u, "tcp", "deadbeee" + "00" * 4 + "cafe" + "00" * 8, "OTHER"))
        with tempfile.TemporaryDirectory() as t:
            o = go(t, flows + extra, [rule])
            self.assertGreater(o["stats"]["tcp-c2s"].get("rungs_cut_near_miss", 0), 0)

    def test_weights_sum_to_pool_and_buckets_are_thirds(self):
        flows, S, V = self.corpus()
        rng = random.Random(5); protos = []
        for i in range(9): protos.append(proto(f"P{i:02d}", "tcp", C(bytes(rng.randrange(256) for _ in range(4)).hex(), 0), C(bytes(rng.randrange(256) for _ in range(2)).hex(), 8)))
        with tempfile.TemporaryDirectory() as t:
            o = go(t, flows, protos); cs = o["strata"]["tcp-c2s"]["candidates"]; M = o["strata"]["tcp-c2s"]["M"]
            self.assertEqual(M, 9); self.assertAlmostEqual(sum(c["weight"] for c in cs), M, places=6)
            self.assertEqual(sorted(collections_count(cs, "bucket").items()), [("high", 3), ("low", 3), ("mid", 3)])

    def test_rarity_uses_eligible_negatives_not_all(self):
        # D-036 item 2: 100 short negatives must not make a deep atom look rare; the 5 long ones all match it.
        S = units(105, True); V = units(12, False); flows = []
        for i, u in enumerate(S + V):
            long = i % 21 == 0
            flows.append((u, "tcp", ("00" * 6 + "ab" * 4) if long else "00" * 6, "OTHER"))
        deep = proto("DEEP", "tcp", C("abababab", 6))
        with tempfile.TemporaryDirectory() as t:
            o = go(t, flows, [deep], nreq=3)
        # eligible negatives all match -> q = 1 -> no surviving rung (with all-flow denominators q would be ~0.05 and it would survive)
        self.assertNotIn("tcp-c2s", o["strata"])

    def test_near_miss_counts_units_not_flows(self):
        # D-036 item 4: three flows of one unit that each miss by one byte are one near miss and do not cut the rung.
        flows, S, V = self.corpus(); u = S[0]
        for _ in range(3): flows.append((u, "tcp", "deadbeef" + "ff" * 8 + "ca" + "00" * 2, "OTHER"))
        p = proto("NM", "tcp", C("deadbeef", 0), C("cafe", 12))
        with tempfile.TemporaryDirectory() as t: o = go(t, flows, [p])
        self.assertIn("NM", [c["protocol"] for c in o["strata"]["tcp-c2s"]["candidates"]])

    def test_jmin_rung_is_proposed_and_readout_flags(self):
        flows, S, V = self.corpus()
        p = proto("JM", "tcp", C("deadbeef", 0), C("cafe", 8), C("beef", 12))
        with tempfile.TemporaryDirectory() as t: o = go(t, flows, [p])
        c = o["strata"]["tcp-c2s"]["candidates"][0]
        self.assertEqual(c["base_rung"], c["jmin"]); self.assertLessEqual(c["rung"], c["jmin"] + 1)
        self.assertFalse(o["strata"]["tcp-c2s"]["rho_testable"]); self.assertFalse(o["strata"]["tcp-c2s"]["weights_informative"])
        self.assertEqual(o["yield_ceiling"], 1)

    def test_never_reads_v_content(self):
        # changing the content of V units must not change the list (only their COUNT enters the reach table)
        flows, S, V = self.corpus()
        good = proto("GOOD", "tcp", C("deadbeef", 0), C("cafe", 8))
        flows2 = [(u, tr, ("ff" * 20 if u in V else h), l) for (u, tr, h, l) in flows]
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            self.assertEqual(go(t1, flows, [good])["list_sha256"], go(t2, flows2, [good])["list_sha256"])

def collections_count(cs, k):
    import collections
    return collections.Counter(c[k] for c in cs)

if __name__ == "__main__": unittest.main()
