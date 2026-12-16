"""STRUCT-0 JSON-structure predicate (opt-in OPTIONS["js"], with transforms) and its SYNTH-1 mapping to ONE profile/1 js atom.
Synthetic rows only: positives are JSON objects with keys {"id", "temp"}; the negatives are JSON objects with another key, which the
transform json predicate alone cannot remove."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from structure import struct0 as S   # noqa: E402
from run import synth as SY   # noqa: E402

P = S._compiler()


def row(obj, label):
    return {"transport": "udp", "hex": json.dumps(obj, separators=(",", ":")).encode().hex(), "label": label}


POS = [row({"id": i * 7919 % 100003, "temp": [i, i * 3 % 17, {"u": "c" * (i % 5 + 1)}]}, "T") for i in range(12)]
NEG = [row({"id": i, "debug": "x" * (i + 3)}, "N") for i in range(8)] + [row([1, 2, 3], "N"), row({"id": 1}, "M")]


class Js(unittest.TestCase):
    def setUp(self):
        self.saved = dict(S.OPTIONS)

    def tearDown(self):
        S.OPTIONS.clear()
        S.OPTIONS.update(self.saved)

    def infer(self, **opts):
        S.OPTIONS.update(opts)
        return S.infer(POS, NEG)

    def test_off_is_unchanged(self):
        a = self.infer(transforms=True)
        self.assertNotIn("js_atoms", a)
        self.assertFalse(any(p["pred"] == "js" for p in a["conjunction"]))

    def test_js_separates_what_tv_json_cannot(self):
        msgs = [S.message(r) for r in POS]
        tas = S.transform_atoms(msgs, [])
        js = S.js_atoms(msgs, [])
        self.assertEqual(len(js), 1)   # one predicate, by the shared offer rule (compile.offer_js)
        self.assertEqual({k: v for k, v in S._js_atom(js[0]).items()},
                         P.offer_js([bytes(m) for m in msgs], starts=[0], settings=P.menu_settings()))
        self.assertNotIn("mode", js[0])   # every positive is strict JSON: the strict pass wins
        self.assertTrue(all(p["keys_hex"] == sorted([b"id".hex(), b"temp".hex()]) for p in js))   # fitted on positives only
        pos = [("udp", m) for m in msgs]
        neg = [("udp", S.message(r)) for r in NEG]
        tport = [{"pred": "transport", "values": ["udp"]}]
        _, fp_tv = S.greedy(tport + tas, pos, neg)
        conj, fp_js = S.greedy(tport + tas + js, pos, neg)
        self.assertGreater(fp_tv, 0)                       # the json transform predicate alone leaves JSON negatives
        self.assertEqual(fp_js, 1)                         # only {"id": 1} remains: its keys are a subset of the fitted ones
        self.assertTrue(any(p["pred"] == "js" for p in conj))
        b = self.infer(transforms=True, js=True)
        self.assertEqual(b["js_note"], S.JS_NOTE)
        self.assertEqual(len(b["js_atoms"]), len(js))

    def test_predicate_holds_on_every_positive_and_agrees_with_the_compiler(self):
        b = self.infer(transforms=True, js=True)
        p = [x for x in b["js_atoms"]][0]
        for r in POS:
            self.assertTrue(S.holds(p, "udp", S.message(r)))
        for r in NEG:
            self.assertEqual(S.holds(p, "udp", S.message(r)), P.js_holds(S._js_atom(p), S.message(r)))

    def test_lenient_only_positive_drops_the_strict_predicate(self):
        pos = POS + [{"transport": "udp", "hex": b'{"id":NaN,"temp":[1]}'.hex(), "label": "T"}]
        S.OPTIONS.update(transforms=True, js=True)
        tas = S.transform_atoms([S.message(r) for r in pos], [])
        js = S.js_atoms([S.message(r) for r in pos], [])
        for p in js:   # whatever the compiler offers, a js predicate is kept only if it holds on every positive
            self.assertTrue(all(P.js_holds(S._js_atom(p), S.message(r)) for r in pos))

    def test_lenient_when_a_positive_is_not_strict_json(self):
        pos = POS + [row({"id": 5, "temp": [1]}, "T")]
        pos[-1] = dict(pos[-1], hex=b'{"id":NaN,"temp":[1]}'.hex())
        msgs = [S.message(r) for r in pos]
        js = S.js_atoms(msgs, [])
        self.assertEqual(len(js), 1)
        self.assertEqual(js[0]["mode"], "lenient")
        # menu rev 2: the transform json validator is strict, so no json transform atom is kept, yet js is still offered
        tas = S.transform_atoms(msgs, [])
        self.assertFalse([a for a in tas if a["validator"] == "json"])
        neg = [("udp", S.message(r)) for r in NEG]
        _, fp = S.greedy([{"pred": "transport", "values": ["udp"]}] + tas + js, [("udp", m) for m in msgs], neg)
        self.assertEqual(fp, 1)   # separates every JSON negative except {"id": 1} (its keys are a subset of the fitted ones)
        self.assertTrue(all(P.js_holds(S._js_atom(js[0]), m) for m in msgs))

    def test_every_offered_field_is_kept(self):
        """A limit the compiler adds later (any name) reaches the predicate, the atom and the synth atom unchanged."""
        msgs = [S.message(r) for r in POS]
        real = P.offer_js
        P.offer_js = lambda *a, **k: dict(real(*a, **k), zz_new_limit=7)
        try:
            p = S.js_atoms(msgs, [])
        finally:
            P.offer_js = real
        self.assertEqual(p[0]["zz_new_limit"], 7)
        self.assertEqual(S._js_atom(p[0])["zz_new_limit"], 7)
        self.assertEqual(SY.atoms(SY._strip(dict(p[0], removes=1, neg_left=0)))[0][0]["zz_new_limit"], 7)

    def test_js_start_above_max_offset_is_dropped_with_a_counted_reason(self):
        p = {"pred": "js", "transform": "identity", "param": None, "start": SY.MAX_OFFSET + 1, "depth": 2}
        ats, why = SY.atoms(p)
        self.assertEqual((ats, why), ([], "js start above MAX_OFFSET %d" % SY.MAX_OFFSET))
        cand = {"clauses": [[{"pred": "transport", "values": ["udp"]}, p, {"pred": "len_min", "value": 4}]], "transports": ["udp"]}
        _, dropped = SY.to_profile("tok-t", cand)
        self.assertEqual(SY.dropped_why(dropped), {"js start above MAX_OFFSET %d" % SY.MAX_OFFSET: 1})

    def test_js_xor_or_autokey_without_a_param_is_dropped_with_a_counted_reason(self):
        for tr in ("xor1", "autokey"):
            p = {"pred": "js", "transform": tr, "param": None, "start": 0, "depth": 2}
            self.assertEqual(SY.atoms(p), ([], "js transform %s without a param (the key byte is never guessed)" % tr))
            self.assertEqual(SY.atoms(dict(p, param=0))[0][0]["k"], 0)   # an explicit 0 key is kept

    def test_synth_maps_to_one_js_atom_with_the_same_t_k_s(self):
        msgs = [S.message(r) for r in POS]
        p = [x for x in S.js_atoms(msgs, []) if x["transform"] == "identity"][0]
        ats, why = SY.atoms(SY._strip(p))
        self.assertIsNone(why)
        self.assertEqual(len(ats), 1)
        a = ats[0]
        self.assertEqual((a["a"], a["t"], a["k"], a["s"]), ("js", "id", 0, p["start"]))
        prof = P.canonical({"schema": "profile/1", "label": "tok-t", "entrant": "synth-1", "clauses": [{"transport": "udp", "atoms": ats}]})
        self.assertTrue(all(P.matches(prof, "udp", S.message(r)) for r in POS))
        self.assertFalse(any(P.matches(prof, "udp", S.message(r)) for r in NEG if json.loads(bytes.fromhex(r["hex"])) != {"id": 1}))


if __name__ == "__main__":
    unittest.main()
