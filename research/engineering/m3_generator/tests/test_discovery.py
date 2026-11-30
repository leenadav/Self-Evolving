"""Self-tests of the discovery variant (discover.py): one per part. Development seeds only."""
import json, math, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import generate as G, discover as D

COND = ("E1", 1, 3, 5)


def task():
    return G.draw(COND[0], COND[1], COND[2], COND[3], "D")


def build(beta=0.05, n=1000, labels=False, spec=False, t=None):
    out = os.path.join(tempfile.mkdtemp(), "b")
    t = t or task()
    info = D.write_discovery_bundle(t, out, beta, n, labels, spec)
    return t, out, info


def lines(p):
    return [json.loads(x) for x in open(p)]


class Discovery(unittest.TestCase):
    def test_symptom_withdrawn_and_nothing_states_a_failure(self):
        _, out, info = build()
        self.assertFalse(os.path.exists(out + "/inputs/symptom.jsonl"))
        self.assertFalse(os.path.exists(out + "/space.json"))
        self.assertNotIn("inputs/symptom.jsonl", info["files"])
        self.assertNotIn("symptom", open(out + "/TASK.md").read().lower().replace("no failing input", ""))
        for root, _, names in os.walk(out):
            for nm in names:
                self.assertNotIn("symptom", nm)
        self.assertTrue(os.path.exists(out + ".hidden/key.json") and not os.path.exists(out + "/key.json"))

    def test_traffic_holds_the_gap_kind_at_mass_beta(self):
        t = task()
        for beta, n in ((0.0, 500), (0.02, 4000), (0.1, 4000), (0.3, 2000)):
            _, out, info = build(beta, n, t=t)
            rows = lines(out + "/inputs/traffic.jsonl")
            self.assertEqual(len(rows), n)
            gap = sum(1 for r in rows if t.fE(bytes.fromhex(r["hex"])) != t.fT(bytes.fromhex(r["hex"])))
            self.assertEqual(gap, info["traffic_gap_count"])
            key = json.load(open(out + ".hidden/key.json"))
            self.assertEqual(len(key["traffic_gap_indices"]), gap)
            sd = math.sqrt(n * beta * (1 - beta))
            self.assertLessEqual(abs(gap - n * beta), 4 * sd + (0 if beta else 0))
            if beta == 0.0:
                self.assertEqual(gap, 0)

    def test_same_engine_and_seeds_as_the_default_bundle_and_deterministic(self):
        t = task()
        _, a, _ = build(0.05, 300, t=t)
        _, b, _ = build(0.05, 300, t=task())
        for rel in ("engine.py", "inputs/traffic.jsonl", "inputs/ordinary.jsonl", "docs/ENGINE.md", "tests/test_engine.py"):
            self.assertEqual(open(a + "/" + rel).read(), open(b + "/" + rel).read(), rel)
        dflt = os.path.join(tempfile.mkdtemp(), "d")
        G.write_bundle(task(), dflt)
        for rel in ("engine.py", "inputs/ordinary.jsonl", "tests/test_engine.py"):
            self.assertEqual(open(a + "/" + rel).read(), open(dflt + "/" + rel).read(), rel)
        _, c, _ = build(0.05, 300, t=t)
        _, d, _ = build(0.07, 300, t=t)
        self.assertNotEqual(open(c + "/inputs/traffic.jsonl").read(), open(d + "/inputs/traffic.jsonl").read())

    def test_labels_switch_joins_the_traffic(self):
        t, off, _ = build()
        self.assertFalse(os.path.exists(off + "/labels.json"))
        out = os.path.join(tempfile.mkdtemp(), "b")
        D.write_discovery_bundle(t, out, 0.1, 600, True, False, 150)
        lab = json.load(open(out + "/labels.json"))
        traffic = {r["id"]: r["hex"] for r in lines(out + "/inputs/traffic.jsonl")}
        self.assertEqual(len(lab), 150)
        for r in lab:
            self.assertEqual(traffic[r["id"]], r["hex"])
            self.assertEqual(r["label"], t.fE(bytes.fromhex(r["hex"])))
        with self.assertRaises(ValueError):
            D.write_discovery_bundle(t, out + "z", 0.1, 600, True, False, None)

    def test_spec_switch_lists_every_oracle_branch_unmarked(self):
        t, off, _ = build()
        self.assertFalse(os.path.exists(off + "/SPEC.md"))
        _, on, _ = build(0.05, 300, spec=True, t=t)
        spec = open(on + "/SPEC.md").read()
        rows = [x for x in spec.splitlines() if x.startswith("- `")]
        self.assertEqual(len(rows), len(t.mE["kinds"]))
        for w in ("missing", "removed", "gap", "knock", "bug"):
            self.assertNotIn(w, spec.lower())

    def test_constants_table_is_a_spec_arm_file_only(self):
        t, off, _ = build()
        self.assertFalse(os.path.exists(off + "/docs/constants.md"))
        _, on, _ = build(0.05, 300, spec=True, t=t)
        self.assertTrue(os.path.exists(on + "/docs/constants.md"))
        # no arm-visible file of the default bundle names a kind or site that engine.py does not handle
        import re
        gap_kind = t.mE["kinds"][t.site["kind_i"]]["label"]
        for root, _, names in os.walk(off):
            for nm in names:
                rel = os.path.relpath(os.path.join(root, nm), off)
                text = open(os.path.join(root, nm)).read()
                self.assertIsNone(re.search(r"\bk\d+\.[tg]\d*\b", text), rel)
                if gap_kind not in t.srcT and rel not in ("engine.py", "labels.json"):
                    self.assertIsNone(re.search(r"\b%s\b" % re.escape(gap_kind), text), rel)

    def test_key_records_beta_site_stratum_and_scoring(self):
        import score_discovery as S
        t, out, info = build(0.05, 2000)
        key = json.load(open(out + ".hidden/key.json"))
        self.assertAlmostEqual(key["beta_est"], key["traffic_gap_count"] / 2000.0)
        self.assertIn(key["stratum"], ("abstain", "relabel", "mixed"))
        self.assertFalse(key["decoys_supported"])
        self.assertEqual(key["gap_input_ids"], ["t%05d" % i for i in key["traffic_gap_indices"]])
        src = open(out + "/engine.py").read().splitlines()
        self.assertTrue(key["gap_site_lines"] and all(1 <= a <= b <= len(src) for a, b in key["gap_site_lines"]))
        a, b = key["gap_site_lines"][0]
        perfect = S.score([(1, 1), (a, b)], key["gap_input_ids"], key)
        self.assertEqual((perfect["cluster"]["jaccard"], perfect["site"]["first_hit_rank"], perfect["site"]["top1_hit"], perfect["site"]["hit_at_k"]), (1.0, 2, False, True))
        wrong = S.score([{"start_line": len(src) + 5, "end_line": len(src) + 6}], ["t99999"], key)
        self.assertEqual((wrong["cluster"]["recall"], wrong["site"]["precision"], wrong["site"]["first_hit_rank"]), (0.0, 0.0, None))

    def test_cli_builds_a_bundle_with_every_switch(self):
        out = os.path.join(tempfile.mkdtemp(), "b")
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "discover.py"), "--condition", "E1", "--stage", "1", "--index", "3", "--seed", "5", "--beta", "0.05",
                            "--traffic-n", "300", "--with-labels", "--n-labels", "64", "--with-spec", "--out", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(json.load(open(out + "/labels.json"))), 64)
        self.assertTrue(os.path.exists(out + "/SPEC.md") and os.path.exists(out + "/docs/constants.md"))

    def test_oracle_stays_hidden_and_cli_refuses_non_development_parts(self):
        _, out, _ = build()
        for root, _, names in os.walk(out):
            for nm in names:
                self.assertNotIn("oracle", nm)
        base = [sys.executable, os.path.join(os.path.dirname(HERE), "discover.py"), "--beta", "0.05", "--traffic-n", "100", "--out", out + "x"]
        self.assertNotEqual(subprocess.run(base + ["--part", "H"], capture_output=True).returncode, 0)
        self.assertNotEqual(subprocess.run([a for a in base if a not in ("--beta", "0.05")], capture_output=True).returncode, 0)  # beta is required
        with self.assertRaises(ValueError):
            D.write_discovery_bundle(task(), out + "y", 1.5, 10)
        with self.assertRaises(ValueError):
            D.label_indices(task(), 0.1, 10, 11)


class IndependentKindShare(unittest.TestCase):
    """Independent kind-share mode (KIND_SHARE_PLAN.md): the gap kind keeps its own share, the gap mass is beta, refusals and re-picks are recorded."""

    def tasks(self, beta, n=12):
        out = []
        for i in range(n):
            out.append(G.draw("E1", 1, i, 7, "D", relabel_share=0.4, decorrelate_dispatch=True, kind_share_beta=beta))
        return out

    def test_gap_kind_share_is_its_own_and_at_least_beta(self):
        for t in self.tasks(0.02):
            ks = t.kind_share
            self.assertGreaterEqual(ks["gap_kind_share"], 0.02)
            self.assertEqual(ks["gap_kind_share"], ks["shares"][t.site["kind_i"]])
            self.assertAlmostEqual(sum(ks["shares"]), 1.0)
            self.assertIsNone(t.w_gap)
            self.assertAlmostEqual(t.target_derived, ks["gap_kind_share"] * t.q_gap)

    def test_traffic_kind_marginal_follows_the_shares_and_gap_mass_is_beta(self):
        t = self.tasks(0.05, 1)[0]
        xs, gap = D.traffic_for(t, 0.05, 20000)
        masses = D.site_masses(t, xs)
        self.assertAlmostEqual(len(gap) / 20000.0, 0.05, delta=0.008)
        self.assertAlmostEqual(masses[t.site["id"]], t.kind_share["gap_kind_share"], delta=0.012)

    def test_traffic_refuses_a_beta_the_task_was_not_built_for(self):
        t = self.tasks(0.02, 1)[0]
        with self.assertRaises(ValueError):
            D.traffic_for(t, 0.03, 100)

    def test_a_task_whose_smallest_kind_share_is_below_beta_is_refused_whole_and_counted(self):
        import m3_task as T
        for t in self.tasks(0.06, 6):   # beta 0.06: only engines whose smallest kind share is at least 0.06 are accepted; nothing is capped or re-drawn
            ks = t.kind_share
            self.assertGreaterEqual(ks["min_share"], 0.06)
            self.assertEqual(ks["min_share"], min(ks["shares"]))
            self.assertIn("kind_share_refusals", t.draw_info)
            for p in t.draw_info["kind_share_refused_profiles"]:
                self.assertLess(p["min_share"], 0.06)
        with self.assertRaises(T.Infeasible):
            G.draw("E1", 1, 0, 7, "D", tries_per_recipe=3, kind_share_beta=0.9)

    def test_gap_kind_is_uniform_over_the_candidate_kinds_from_its_own_stream_whatever_beta_is(self):
        a, b = self.tasks(0.001, 8), self.tasks(0.002, 8)
        for t, u in zip(a, b):
            self.assertEqual(t.kind_share["gap_kind"], u.kind_share["gap_kind"])
            self.assertEqual(t.site["id"], u.site["id"])

    def test_sites_M_and_g_do_not_depend_on_the_gap_kind(self):
        import m3_task as T
        t = self.tasks(0.001, 1)[0]
        ids = [s["id"] for s in T.sites_of(t.mE)]
        for s in [s for s in T.sites_of(t.mE) if s["key"] == t.key]:
            try:
                u = T.plant(t.family, t.seed, t.key, t.recipe, t.relabel, site_id=s["id"])
            except T.Infeasible:
                continue
            self.assertEqual([x["id"] for x in T.sites_of(u["E"])], ids)

    def test_gap_and_ordinary_inputs_come_from_one_generator_differing_only_by_the_predicate(self):
        import random
        t = self.tasks(0.05, 1)[0]
        gi = t.site["kind_i"]
        r1, r2 = random.Random(5), random.Random(5)
        for _ in range(30):
            x = t.gap_of_kind(r1, gi)
            # replaying the same stream through the shared generator must reach the same input and it must be accepted by the gap predicate alone
            y = None
            while y is None:
                c = t._sample_kind(r2, gi)
                if t.fE(c) != t.fT(c):
                    y = c
            self.assertEqual(x, y)
            self.assertNotEqual(t.fE(x), t.fT(x))
        for _ in range(30):
            self.assertEqual(t.fE(t.ordinary_of_kind(random.Random(9), gi)), t.fT(t.ordinary_of_kind(random.Random(9), gi)))

    def test_no_legacy_constructive_gap_sampler_output_reaches_the_discovery_bundle(self):
        # `_gap_input` (the legacy constructive sampler) still builds task.symptom and task.comp_pos in independent mode; neither is written to the discovery bundle
        # (symptom withdrawn, companion positives key-side only), so the discoverer's gap inputs all come from the within-kind generator
        t = self.tasks(0.02, 1)[0]
        _, out, info = build(0.02, 800, t=t)
        text = "".join(open(os.path.join(r, f)).read() for r, _, fs in os.walk(out) for f in fs)
        traffic = {x["hex"] for x in lines(out + "/inputs/traffic.jsonl")}
        self.assertFalse(os.path.exists(out + "/inputs/symptom.jsonl"))
        for x in t.symptom:
            self.assertNotIn(x.hex(), text if x.hex() not in traffic else "")
        for x in t.comp_pos:
            self.assertNotIn(x.hex(), text if x.hex() not in traffic else "")

    def test_key_records_mode_and_derived_target_and_legacy_is_unchanged(self):
        t = self.tasks(0.02, 1)[0]
        _, out, info = build(0.02, 500, t=t)
        key = json.load(open(out + ".hidden/key.json"))
        self.assertEqual(key["kind_share_mode"], "independent")
        self.assertNotIn("kind_share_mode", json.load(open(build(0.02, 200, t=G.draw(*COND, "D"))[1] + ".hidden/key.json")))
        self.assertAlmostEqual(key["target_derived"], t.target_derived)
        self.assertEqual(key["kind_share"]["min_share"], t.kind_share["min_share"])
        leg = G.draw("E1", 1, 3, 5, "D")
        self.assertIsNone(leg.kind_share)
        self.assertIsNotNone(leg.beta_target)


class RelabelAndKey(unittest.TestCase):
    def test_default_engines_unchanged_and_relabel_mode_answers_a_wrong_label(self):
        base = G.draw(*COND, "D")
        same = G.draw(*COND, "D", relabel_share=0.0)
        self.assertEqual(base.srcT, same.srcT)
        self.assertFalse(base.relabel)
        self.assertTrue(all(base.fT(x) is None for x in base.comp_pos))  # abstain-only today
        rel = G.draw(*COND, "D", relabel_share=1.0)
        self.assertTrue(rel.relabel and rel.mE.get("default_label"))
        for x in rel.comp_pos[:50]:
            self.assertIsNotNone(rel.fT(x))              # a wrong identified label, not an abstention
            self.assertNotEqual(rel.fT(x), rel.fE(x))
        self.assertEqual(D.stratum(rel), "relabel")
        self.assertEqual(D.stratum(base), "abstain")

    def test_relabel_share_is_a_seeded_per_task_share(self):
        flags = [G.draw("E1", 1, i, 11, "D", relabel_share=0.4).relabel for i in range(60)]
        self.assertEqual(flags, [G.draw("E1", 1, i, 11, "D", relabel_share=0.4).relabel for i in range(60)])
        self.assertTrue(10 <= sum(flags) <= 40)

    def test_key_records_M_site_masses_beta_and_beta_prime(self):
        t = G.draw(*COND, "D")
        out = os.path.join(tempfile.mkdtemp(), "b")
        D.write_discovery_bundle(t, out, 0.05, 1500)
        with open(out + ".hidden/key.json") as f:
            k = json.load(f)
        self.assertEqual(k["M"], len(k["site_masses"]))
        self.assertEqual(k["beta_true"], 0.05)
        non = max(m for s, m in k["site_masses"].items() if s != k["gap_site_id"])
        self.assertEqual(k["beta_prime_nongap"], non)
        self.assertEqual(k["beta_prime"], max(0.05, non))
        self.assertIn("relabel", k)

    def test_gap_inputs_come_from_the_conditioned_d_process(self):
        import random
        t = task()
        rng = random.Random(7)
        for _ in range(30):
            x = D.gap_input_conditioned(t, rng)
            self.assertNotEqual(t.fE(x), t.fT(x))

    def test_decorrelated_draw_uses_only_style_free_keys(self):
        free = set(G.unbound_keys())
        self.assertEqual(free & {1, 2, 6}, set())
        for i in range(40):
            self.assertIn(G.draw("E1", 1, i, 11, "D", decorrelate_dispatch=True).key, free)


class FamilySalt(unittest.TestCase):
    def setUp(self):
        import m3_common as C
        C.set_family_salt(None)
        C.allow_burned_public_h(False)

    tearDown = setUp

    def test_part_h_refused_without_a_salt_and_marked_burned_when_opted_in(self):
        import m3_common as C
        with self.assertRaises(PermissionError):
            G.draw("E1", 1, 3, 5, "H")
        out = os.path.join(tempfile.mkdtemp(), "b")
        self.assertNotEqual(subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "discover.py"), "--part", "H", "--beta", "0.05", "--traffic-n", "50", "--out", out],
                                           capture_output=True).returncode, 0)
        C.allow_burned_public_h(True)
        t = G.draw("E1", 1, 3, 5, "H")
        self.assertEqual(t.draw_info["h_status"], "burned: public")
        D.write_discovery_bundle(t, out, 0.05, 100)
        with open(out + ".hidden/key.json") as f:
            self.assertEqual(json.load(f)["h_status"], "burned: public")

    def test_two_salts_give_different_h_and_leave_s_and_d_identical(self):
        import m3_common as C
        fam = {f: C.family_part(f) for f in C.all_families()}
        sd = {}
        for part in ("S", "D"):
            sd[part] = [(G.write_bundle(G.draw("E1", 1, j, 5, part), os.path.join(tempfile.mkdtemp(), "b"))["bundle_sha256"]) for j in range(3)]
        pools, engines = {}, {}
        for salt in ("unit-salt-A", "unit-salt-B"):
            C.set_family_salt(salt)
            self.assertEqual(fam, {f: C.family_part(f) for f in C.all_families()})  # the partition of S and D (and the combos left for H) is public and fixed
            for part in ("S", "D"):
                got = [(G.write_bundle(G.draw("E1", 1, j, 5, part), os.path.join(tempfile.mkdtemp(), "b"))["bundle_sha256"]) for j in range(3)]
                self.assertEqual(got, sd[part], "part %s differs under salt %s" % (part, salt))
            pools[salt] = set(C.part_words("H"))
            engines[salt] = [G.draw("E1", 1, j, 5, "H").srcT for j in range(3)]
            self.assertEqual(G.draw("E1", 1, 0, 5, "H").draw_info["family_salt_sha256"], C.family_salt_digest())
            self.assertEqual(G.draw("E1", 1, 0, 5, "H").draw_info["h_status"], "salted")
        a, b = pools["unit-salt-A"], pools["unit-salt-B"]
        public = set(C.vocabulary())
        self.assertFalse(a & public or b & public)          # no public word in a salted H pool
        self.assertLess(len(a & b), 0.1 * len(a))           # two salts: (nearly) disjoint word sets
        self.assertNotEqual(engines["unit-salt-A"], engines["unit-salt-B"])
        C.set_family_salt("unit-salt-A")
        self.assertEqual(engines["unit-salt-A"], [G.draw("E1", 1, j, 5, "H").srcT for j in range(3)])  # same salt: reproducible

    def test_digest_never_contains_the_salt(self):
        import m3_common as C
        C.set_family_salt("unit-salt-A")
        t = G.draw("E1", 1, 3, 5, "H")
        out = os.path.join(tempfile.mkdtemp(), "b")
        D.write_discovery_bundle(t, out, 0.05, 100)
        for root, _, names in os.walk(out + ".hidden"):
            for nm in names:
                with open(os.path.join(root, nm)) as f:
                    self.assertNotIn("unit-salt-A", f.read())


if __name__ == "__main__":
    unittest.main()
