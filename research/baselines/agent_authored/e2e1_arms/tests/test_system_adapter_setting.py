"""v8 freeze, CF ruling R4 (14 Dec): SYSTEM's driver gets an opt-in counted adapter setting (--e2e1-protocols-md), and
check_setup refuses a run whose adapter setting differs from SYSTEM's run_start adapter_meta (go_only, local_verify,
protocols_md_sha256, go_test_subset_sha256); under --counted a run_start without adapter_meta is refused."""
import ast
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

REPO = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", ".."))
SHA = C.PROTOCOLS_SHA256
COUNTED = {"go_only": True, "local_verify": "replay only (replay-pass, test pending; go test at the gate)",
           "protocols_md_sha256": SHA, "go_test_subset_sha256": None, "tree_id": "t"}
DEFAULT = dict(COUNTED, go_only=False, local_verify="replay + full go test")


def rs(meta):
    p = {"stage": "run_start", "tree": "t"}
    if meta is not None:
        p["adapter_meta"] = meta
    return {"payload": p}


def run(meta):
    return {"adapter_meta": dict(meta, tree_id="other")}   # tree_id is not part of the adapter setting


class AdapterSettingVsSystem(unittest.TestCase):
    def test_equal_setting_passes(self):
        self.assertEqual(C.system_run_start_errors([("a", run(COUNTED)), ("b", run(COUNTED))], rs(COUNTED)), [])

    def test_system_default_vs_counted_arms_is_refused(self):
        errs = C.system_run_start_errors([("a", run(COUNTED))], rs(DEFAULT))
        self.assertEqual(sorted(e.split(":")[0] for e in errs), ["adapter_meta.go_only", "adapter_meta.local_verify"])
        errs = C.system_run_start_errors([("a", run(COUNTED))], rs(DEFAULT), counted=True)
        self.assertTrue(any(e.startswith("adapter_meta.go_only") for e in errs), errs)

    def test_other_protocols_md_is_refused(self):
        errs = C.system_run_start_errors([("a", run(COUNTED))], rs(dict(COUNTED, protocols_md_sha256="0" * 64)))
        self.assertEqual([e.split(":")[0] for e in errs], ["adapter_meta.protocols_md_sha256"])

    def test_missing_run_start_meta(self):
        self.assertEqual(C.system_run_start_errors([("a", run(COUNTED))], rs(None)), [])   # dev: nothing to compare
        errs = C.system_run_start_errors([("a", run(COUNTED))], rs(None), counted=True)
        self.assertTrue(any("no adapter_meta" in e for e in errs), errs)


class SystemDriverOption(unittest.TestCase):
    """The option is opt-in and the adapter gets e2e1_kwargs only when it is given (read from the source; nothing is run)."""

    def test_option_is_opt_in(self):
        src = open(os.path.join(REPO, "research", "evo", "edv0", "run", "dev_run.py")).read()
        calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_argument"
                 and n.args and getattr(n.args[0], "value", None) == "--e2e1-protocols-md"]
        self.assertEqual(len(calls), 1)
        kw = {k.arg for k in calls[0].keywords}
        self.assertNotIn("default", kw)
        self.assertNotIn("required", kw)
        self.assertIn("akw = A.e2e1_kwargs(os.path.abspath(a.e2e1_protocols_md))", src)
        self.assertIn("akw = {}", src)


if __name__ == "__main__":
    unittest.main()
