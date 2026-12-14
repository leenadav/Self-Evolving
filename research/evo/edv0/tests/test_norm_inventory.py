"""NORM-INVENTORY (KH note on #468): every timing-looking key the code writes is classified in dev_gaps/ledger_norm.py, either
dropped (TIMING_KEYS) or intentionally compared (KEEP_KEYS, or "seconds" under replay_timeout). A new timing-looking key fails
here at PR time instead of as a false identity failure (or a hidden nondeterminism) in a later b6-style check.

Sources: (1) a static scan of the string keys written in research/evo/edv0 run/, core/, adapter/ and research/edv0/harness (dict
literals, subscript stores, dict(...)/.update(...) keywords; keys built at run time from non-literal strings are not seen);
(2) every key, at any depth, in the ledger of a toy EDv0 run with the opt-in flags that write extra keys switched on.
Also: wall_seconds (kept) must only ever be the configured budget; and the timing-looking keys of the out-of-scope code (arms,
triage_records report scripts) are pinned, so a new one there fails too. The inventory does NOT cover every key a ledger can
carry: keys built from non-literal strings, and code outside these roots, are not seen."""
import ast
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(HERE)
RESEARCH = os.path.dirname(os.path.dirname(EDV0))
sys.path.insert(0, EDV0)
sys.path.insert(0, HERE)
from core import store as S   # noqa: E402
from dev_gaps import ledger_norm as LN   # noqa: E402
from run import edv0 as E   # noqa: E402
import test_edv0_run as TR   # noqa: E402

ROOTS = [os.path.join(EDV0, d) for d in ("run", "core", "adapter")] + [os.path.join(RESEARCH, "edv0", "harness")]


def written_keys(src):
    """String keys a Python source writes: {key: [line, ...]}."""
    out = {}
    for n in ast.walk(ast.parse(src)):
        ks = []
        if isinstance(n, ast.Dict):
            ks = [(k.value, k.lineno) for k in n.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Constant) \
                and isinstance(n.slice.value, str):
            ks = [(n.slice.value, n.lineno)]
        elif isinstance(n, ast.Call) and (getattr(n.func, "id", None) == "dict" or getattr(n.func, "attr", None) == "update"):
            ks = [(k.arg, n.lineno) for k in n.keywords if k.arg]
        for k, ln in ks:
            out.setdefault(k, []).append(ln)
    return out


def scan():
    found, files = {}, 0
    for root in ROOTS:
        for dp, dirs, fs in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
            for f in fs:
                if f.endswith(".py"):
                    files += 1
                    p = os.path.join(dp, f)
                    with open(p, encoding="utf-8") as fh:
                        for k, lns in written_keys(fh.read()).items():
                            found.setdefault(k, []).extend("%s:%d" % (os.path.relpath(p, RESEARCH), ln) for ln in lns)
    return found, files


def ledger_keys(v, parent=None, out=None):
    """{(key, parent)} at any depth of a ledger record."""
    out = set() if out is None else out
    if isinstance(v, dict):
        for k, x in v.items():
            out.add((k, parent))
            ledger_keys(x, k, out)
    elif isinstance(v, list):
        for x in v:
            ledger_keys(x, parent, out)
    return out


class StaticScan(unittest.TestCase):
    def test_every_timing_looking_key_the_code_writes_is_classified(self):
        found, files = scan()
        self.assertGreater(files, 30)
        bad = {k: v[:3] for k, v in sorted(found.items()) if LN.unlisted(k)}
        # "seconds" is listed (dropped) and, under replay_timeout, kept: unlisted() never flags it
        self.assertEqual(bad, {}, "classify each key in dev_gaps/ledger_norm.py TIMING_KEYS (measured) or KEEP_KEYS (compared)")

    def test_the_scan_is_not_vacuous(self):
        found, _ = scan()
        for k in ("timeout_budget", "wall_t", "seconds", "cpu_s", "edit_site", "replay_timeout"):
            self.assertIn(k, found, k)

    def test_a_planted_unlisted_key_is_caught(self):
        keys = written_keys('rec = {"stage": "x", "build_elapsed_ms": t}\nrec["probe_cpu"] = 1\nd.update(start_time=3)\n')
        self.assertEqual(sorted(k for k in keys if LN.unlisted(k)), ["build_elapsed_ms", "probe_cpu", "start_time"])


def wall_seconds_values(src):
    """[(value or None if not a constant, line)] for every dict literal key "wall_seconds" in a Python source."""
    out = []
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value == "wall_seconds":
                    out.append((v.value if isinstance(v, ast.Constant) else None, k.lineno))
    return out


class WallSeconds(unittest.TestCase):
    """KH condition on #469: wall_seconds is kept (compared) because in the EDv0 tree it is the configured runner budget only;
    elsewhere (M1, M2, the arm harness) the same name is a measured duration. The static scan below covers dict literals only;
    subscript stores and dict(wall_seconds=...) rely on the CLI guard (wall_seconds_not_configured) and the toy-run check."""

    def test_scanned_code_writes_only_the_configured_constant(self):
        seen = []
        for root in ROOTS:
            for dp, dirs, fs in os.walk(root):
                dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
                for f in fs:
                    if f.endswith(".py"):
                        p = os.path.join(dp, f)
                        with open(p, encoding="utf-8") as fh:
                            seen += [(v, "%s:%d" % (os.path.relpath(p, RESEARCH), ln)) for v, ln in wall_seconds_values(fh.read())]
        self.assertTrue(seen)                                            # adapter.py's runner contract: not vacuous
        self.assertEqual([w for v, w in seen if v != LN.CONFIGURED_WALL_SECONDS], [])

    def test_a_measured_wall_seconds_is_caught_statically(self):
        self.assertEqual(wall_seconds_values('x = {"wall_seconds": round(time.time() - t0, 2)}\n'), [(None, 1)])

    def test_ledger_guard(self):
        ok = {"payload": {"stage": "run_start", "adapter_meta": {"budget": {"wall_seconds": LN.CONFIGURED_WALL_SECONDS}}}}
        bad = {"payload": {"stage": "m1", "self_reported_cost": {"wall_seconds": 12.7}}}
        self.assertEqual(LN.wall_seconds_not_configured(ok), set())
        self.assertEqual(LN.wall_seconds_not_configured([ok, bad]), {"12.7"})


# Code outside the inventory's scope whose ledgers or summaries do NOT go through ledger_norm today: the E2E-1 arms and the
# report scripts under research/edv0/triage_records (loop wrapper summaries). Their timing-looking keys are pinned here, so a
# NEW one fails at PR time; if any of these outputs is ever normalised for an identity, its keys get classified in
# TIMING_KEYS / KEEP_KEYS first (reviewed change), never by widening a pattern.
OUT_OF_SCOPE_ROOTS = [os.path.join(RESEARCH, "baselines", "agent_authored", "e2e1_arms"), os.path.join(RESEARCH, "edv0", "triage_records")]
OUT_OF_SCOPE_KNOWN = {
    "gate_cpu_s": "arms: measured gate CPU",
    "cpu_per_check": "arms: measured CPU per check",
    "per_item_acquisition_cpu_s": "arms: measured acquisition CPU",
    "submissions_without_gate_cpu": "arms: count",
    "timeouts_in_ledger": "wrapper summary: count (misnamed: UNKNOWN verdicts)",
    "timeouts": "wrapper summary: count",
    "timeout_budget_records": "wrapper summary: count",
    "cpu_share_6_24s": "HANG-1 report: measured CPU share",
}


class OutOfScope(unittest.TestCase):
    def test_out_of_scope_timing_looking_keys_are_pinned(self):
        found = {}
        for root in OUT_OF_SCOPE_ROOTS:
            self.assertTrue(os.path.isdir(root), root)
            for dp, dirs, fs in os.walk(root):
                dirs[:] = [d for d in dirs if d not in ("tests", "__pycache__")]
                for f in fs:
                    if f.endswith(".py"):
                        p = os.path.join(dp, f)
                        with open(p, encoding="utf-8") as fh:
                            for k in written_keys(fh.read()):
                                if LN.unlisted(k):
                                    found.setdefault(k, os.path.relpath(p, RESEARCH))
        self.assertEqual(sorted(found), sorted(OUT_OF_SCOPE_KNOWN), found)


class ToyRunLedger(unittest.TestCase):
    """A toy run whose first gap's replays all hang, with --timeout-site, --replay-timeout-budget and --meters on."""
    setUp = TR.EDv0Toy.setUp
    _hang_on = TR.EDv0Toy._hang_on

    def test_every_timing_looking_key_in_the_ledger_is_classified(self):
        self._hang_on(lambda i: i == 0)
        E.Run(self.ad, self.gate, self.log, cand_cap=40, replay_timeout_budget=2, meters=True,
              timeout_site=True).run(max_rounds=10, need=99)
        keys = set()
        for r in S.read_records(self.log):
            ledger_keys(r, None, keys)
        self.assertIn(("timeout_budget", "tally"), keys)                 # the fixture reaches the budget stop
        self.assertIn(("seconds", "replay_timeout"), keys)
        bad = sorted({(k, p) for k, p in keys if LN.unlisted(k, p)})
        self.assertEqual(bad, [])
        recs = list(S.read_records(self.log))
        self.assertEqual(LN.wall_seconds_not_configured(recs), set())


class Lists(unittest.TestCase):
    def test_keep_and_drop_are_disjoint_and_keep_is_needed(self):
        self.assertEqual(LN.KEEP_KEYS & LN.TIMING_KEYS, frozenset())
        self.assertEqual([k for k in sorted(LN.KEEP_KEYS) if not LN.timing_like(k)], [])   # a non-timing name needs no entry

    def test_kept_keys_are_compared(self):
        for k in LN.KEEP_KEYS:
            self.assertFalse(LN.is_timing(k), k)
        self.assertFalse(LN.is_timing("seconds", "replay_timeout"))
        self.assertTrue(LN.is_timing("seconds", "build"))


if __name__ == "__main__":
    unittest.main()
