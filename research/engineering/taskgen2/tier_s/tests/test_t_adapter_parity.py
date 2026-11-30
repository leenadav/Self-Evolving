import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TG); sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TG, "..", "..", "rnd", "t_space"))
import gen, t_adapter_s as TA, t_adapter as A0, engine_model as EM


class T(unittest.TestCase):
    def test_off_by_default_and_on_recovers_fix(self):
        for t in gen.build("dev-adapter", 6):
            d = tempfile.mkdtemp()
            open(d + "/engine.py", "w").write(t["task"]["engine_src"])
            with open(d + "/probes_train.jsonl", "w") as f:
                for m, lab, _ in t["parts"]["train"]:
                    f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")
            self.assertFalse(any("parity" in k for rows in A0.table(d)["admissible"].values() for k, _ in rows))
            self.assertTrue(any("parity" in k for rows in TA.table(d)["admissible"].values() for k, _ in rows))
            T_ = TA.task(d)
            site = [s for s in T_.sites if s["key"] == "u8@C==C" and T_.atom(s).left.args[1].value == t["target"]][0]
            kind = "to-parity-k%d" % t["k"]
            r = T_.values(site, kind)["v-parity"]
            want = (tuple(sorted(set(t["fields"]) - {t["target"]})), t["c"])
            self.assertIn(want, r)
            new = EM.compile_src(T_.materialise("%s %s v-parity %d" % (site["id"], kind, r.index(want))))
            ora = EM.compile_src(t["task"]["oracle_src"])
            self.assertTrue(all(new(m) == ora(m) for m, _, _ in t["parts"]["holdout"]))


if __name__ == "__main__":
    unittest.main()
