"""SYNTH-1 unit tests (dev-only, opt-in). Synthetic protocols only: no real traffic, no family names.
A toy engine package carries the two generic anchors; generated diffs must apply, build and match on the local Go toolchain."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import synth as SY  # noqa: E402

TOY_CONTRACTS = """package contracts

type Status string

const (
	Detecting  Status = "detecting"
	Identified Status = "identified"
	Unknown    Status = "unknown"
)

type Kind string

const Updated Kind = "updated"

type Evidence struct{ Field, Value, Source, Strength string }

type Observation struct {
	Status              Status
	Transport           string
	ApplicationProtocol *string
	Evidence            []Evidence
	Reason              string
	Scope               string
}

func Initial(transport string) Observation {
	return Observation{Status: Detecting, Transport: transport, Evidence: []Evidence{}, Scope: "initial_message"}
}
"""

TOY_INSPECTOR = """package engine

import "toy/internal/contracts"

const Unknown = "unknown"

type metrics struct{ BytesInspected int }

type Inspector struct {
	prefix  []byte
	Metrics metrics
}

func (in *Inspector) finish(o contracts.Observation, k contracts.Kind) contracts.Observation { return o }

func Select(p []byte) string { return Unknown }

func (in *Inspector) Feed(chunk []byte) contracts.Observation {
	candidate := Select(chunk)
	if candidate == Unknown {
		o := contracts.Initial("tcp")
		o.Status, o.Reason = contracts.Unknown, "Prefix outside supported protocol families"
		return in.finish(o, contracts.Updated)
	}
	return contracts.Initial("tcp")
}
"""

TOY_DATAGRAM = """package engine

import "toy/internal/contracts"

type Datagram struct{}

func (d *Datagram) unknown(data []byte, base contracts.Observation, reason, hint string) contracts.Observation {
	base.Status, base.Reason = contracts.Unknown, reason
	return base
}

func (d *Datagram) Inspect(data []byte) contracts.Observation {
	return d.unknown(data, contracts.Initial("udp"), "No supported datagram structure selected", "")
}
"""

TOY_MAIN = """package main

import (
	"encoding/hex"
	"fmt"
	"os"

	"toy/internal/engine"
)

func main() {
	for _, a := range os.Args[2:] {
		b, _ := hex.DecodeString(a)
		var o interface{}
		if os.Args[1] == "udp" {
			o = (&engine.Datagram{}).Inspect(b)
		} else {
			o = (&engine.Inspector{}).Feed(b)
		}
		fmt.Println(engine.Describe(o))
	}
}
"""

TOY_DESCRIBE = """package engine

import "toy/internal/contracts"

func Describe(x interface{}) string {
	o := x.(contracts.Observation)
	if o.ApplicationProtocol != nil {
		return string(o.Status) + " " + *o.ApplicationProtocol
	}
	return string(o.Status)
}
"""


def toy_tree(d):
    files = {"go.mod": "module toy\n\ngo 1.21\n", "go/internal/contracts/contracts.go": TOY_CONTRACTS,
             SY.TCP_FILE: TOY_INSPECTOR, SY.UDP_FILE: TOY_DATAGRAM, "go/internal/engine/describe.go": TOY_DESCRIBE,
             "go/cmd/toy/main.go": TOY_MAIN}
    for rel, src in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(src.replace('"toy/internal/', '"toy/go/internal/'))
    return d


# A synthetic binary protocol: magic 0xa5 0x5a, a version byte in {1, 2}, a big-endian u16 total length at offset 3.
def rec(target="synthetic-proto", conj=None, transport=("tcp",), n_pos=8, **kw):
    r = {"schema": "structure/1", "target": target, "n_pos": n_pos, "n_neg": 50, "transport": list(transport),
         "length": {"min": 7, "max": 40, "values": None},
         "positions": [{"offset": 0, "kind": "const", "values": [0xa5], "counts": [n_pos]},
                       {"offset": 1, "kind": "const", "values": [0x5a], "counts": [n_pos]},
                       {"offset": 2, "kind": "enum", "values": [1, 2], "counts": [4, 4]}],
         "length_fields": [{"offset": 3, "width": 2, "order": "big", "adjust": 0}], "ascii": None,
         "const_runs": [{"offset": 0, "hex": "a55a", "len": 2}],
         "conjunction": conj if conj is not None else [
             {"pred": "transport", "values": list(transport), "removes": 10, "neg_left": 40},
             {"pred": "const", "offset": 0, "values": [0xa5], "removes": 38, "neg_left": 2},
             {"pred": "length_field", "offset": 3, "width": 2, "order": "big", "adjust": 0, "removes": 2, "neg_left": 0},
             {"pred": "len_max", "value": 40, "removes": 0, "neg_left": 0}],
         "neg_fp": 0, "separated": True, "min_prefix": 5, "needs_full_message": True, "abstain": None,
         "provenance": "acquired", "source": "struct0: labelled dev flows of the target label"}
    r.update(kw)
    return r


def msg(version=1, body=b"xy"):
    n = 5 + len(body)
    return bytes([0xa5, 0x5a, version]) + n.to_bytes(2, "big") + body


def write(d, name, obj):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        json.dump(obj, f)
    return p


class Candidates(unittest.TestCase):
    def test_ranks_shortest_separating_prefix_first(self):
        cs = SY.candidates([rec()])
        self.assertEqual([c["rank"] for c in cs], ["prefix3", "full", "strict"])
        self.assertEqual([p["pred"] for p in cs[0]["clauses"][0]], ["transport", "const", "length_field"])
        self.assertLessEqual(len(cs), SY.CAP)

    def test_too_few_unique_payloads_abstains(self):
        with self.assertRaises(SY.Abstain):
            SY.candidates([rec(n_pos=3)])

    def test_abstained_and_other_target_records_are_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            a = write(d, "a.json", rec(abstain="too_few"))
            b = write(d, "b.json", rec(target="other"))
            with self.assertRaises(SY.Abstain):
                SY.load_records([a, b], "synthetic-proto")

    def test_disjunction_of_records(self):
        r2 = rec(conj=[{"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 9},
                       {"pred": "prefix", "hex": "4845", "removes": 9, "neg_left": 0}])
        cs = SY.candidates([rec(), r2])
        self.assertTrue(all(len(c["clauses"]) == 2 for c in cs))

    def test_capacity_flag(self):
        c = SY.candidates([rec(n_pos=4)])[-1]
        self.assertEqual(c["unique_payloads"], 4)
        self.assertIn("capacity_high", c)

    def test_summary_carries_no_bytes_or_target(self):
        s = json.dumps(SY.summary(SY.candidates([rec()])))
        self.assertNotIn("synthetic-proto", s)
        self.assertNotIn("165", s)   # 0xa5

    def test_unknown_predicate_refused(self):
        with self.assertRaises(ValueError):
            SY.go_expr({"pred": "regex", "value": "x"}, "h")


class Hooks(unittest.TestCase):
    def test_hooks_inserted_once_and_idempotent(self):
        t, u = SY.insert_hooks(TOY_INSPECTOR, TOY_DATAGRAM, ["tcp", "udp"])
        self.assertEqual(t.count(SY.TCP_HOOK_MARK), 1)
        self.assertEqual(u.count(SY.UDP_HOOK_MARK), 1)
        self.assertEqual(SY.insert_hooks(t, u, ["tcp", "udp"]), (t, u))

    def test_only_needed_transport_hooked(self):
        t, u = SY.insert_hooks(TOY_INSPECTOR, TOY_DATAGRAM, ["udp"])
        self.assertEqual(t, TOY_INSPECTOR)
        self.assertIn(SY.UDP_HOOK_MARK, u)

    def test_missing_or_ambiguous_anchor_abstains(self):
        with self.assertRaises(SY.Abstain):
            SY.insert_hooks(TOY_INSPECTOR.replace("if candidate == Unknown {", "if candidate == \"\" {"), TOY_DATAGRAM, ["tcp"])
        two = TOY_INSPECTOR + "\nfunc x(candidate string) {\n\tif candidate == Unknown {\n\t}\n}\n"
        with self.assertRaises(SY.Abstain):
            SY.insert_hooks(two, TOY_DATAGRAM, ["tcp"])


class ReadsOnlyRecordsAndAnchors(unittest.TestCase):
    """Red-team S6: output unchanged when JSON / comment / doc files of the tree are noise, and when row metadata is rewritten
    (SYNTH never reads rows: the records are its only family input)."""

    def test_noise_files_do_not_change_the_diff(self):
        with tempfile.TemporaryDirectory() as d:
            toy_tree(d)
            p = write(d, "rec.json", rec())
            base = [x[1] for x in SY.synthesize(d, "synthetic-proto", [p])]
            for rel in ("go/internal/content/pack.json", "go/internal/serve/catalog.json", "PROTOCOLS.md", "README.md"):
                q = os.path.join(d, rel)
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(q, "w") as f:
                    f.write("noise " * 50)
            self.assertEqual([x[1] for x in SY.synthesize(d, "synthetic-proto", [p])], base)


@unittest.skipUnless(shutil.which("go") and shutil.which("patch"), "needs a Go toolchain and patch")
class ToyBuild(unittest.TestCase):
    def run_toy(self, d, transport, msgs):
        env = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="-mod=mod", GOPROXY="off", GOWORK="off")
        r = subprocess.run(["go", "run", "./go/cmd/toy", transport] + [m.hex() for m in msgs], cwd=d, env=env,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split("\n")[:len(msgs)]

    def apply(self, d, diff):
        r = subprocess.run(["patch", "-p1", "--batch", "-s"], cwd=d, input=diff, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_each_candidate_builds_and_matches_only_its_structure(self):
        with tempfile.TemporaryDirectory() as root:
            p = write(root, "rec.json", rec(transport=("tcp", "udp")))
            src = toy_tree(os.path.join(root, "src"))
            self.assertEqual(self.run_toy(src, "tcp", [msg()]), ["unknown"])
            for cand, diff in SY.synthesize(src, "synthetic-proto", [p]):
                d = os.path.join(root, cand["id"])
                shutil.copytree(src, d)
                self.apply(d, diff)
                bad_len = msg()[:-1]                       # length field no longer equals the length
                wrong_magic = b"\x00" + msg()[1:]
                self.assertEqual(self.run_toy(d, "tcp", [msg(1), msg(2, b"abcdef"), bad_len, wrong_magic]),
                                 ["identified synthetic-proto", "identified synthetic-proto", "unknown", "unknown"], cand["rank"])
                self.assertEqual(self.run_toy(d, "udp", [msg(2)]), ["identified synthetic-proto"])
                if cand["rank"] == "strict":
                    self.assertEqual(self.run_toy(d, "tcp", [msg(3)]), ["unknown"])   # version 3 is outside the enum

    def test_second_family_reuses_registry_and_hooks(self):
        with tempfile.TemporaryDirectory() as root:
            src = toy_tree(os.path.join(root, "src"))
            p1 = write(root, "a.json", rec())
            c1, d1 = SY.synthesize(src, "synthetic-proto", [p1])[0]
            self.apply(src, d1)
            p2 = write(root, "b.json", rec(target="second-proto", conj=[
                {"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 3},
                {"pred": "prefix", "hex": "53594e", "removes": 3, "neg_left": 0}]))
            c2, d2 = SY.synthesize(src, "second-proto", [p2])[0]
            self.assertNotIn(SY.REGISTRY_FILE, d2)
            self.assertNotIn(SY.TCP_FILE, d2)
            self.apply(src, d2)
            self.assertEqual(self.run_toy(src, "tcp", [msg(), b"SYNxx"]), ["identified synthetic-proto", "identified second-proto"])


if __name__ == "__main__":
    unittest.main()
