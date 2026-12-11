"""Replay-timeout fixture for the arms parity of SYSTEM's --replay-timeout-budget (plan ARMS_PARITY_PLAN_RTB 98d14e61).

TimeoutToy is test_arms.DevToy with planted hung dev replays: a planted candidate's dev check returns UNKNOWN (what the
shared adapter's dev_verify returns on a replay timeout) and `dev_timed_out` says so. A gap G3 comes first: every one of
its candidates that builds hangs and the gate accepts none, so every search arm meets at least 3 timeouts there (and the
CONVENTIONAL tables carry its outcomes to the later items). G1 has 6 hung candidates, G2 has 2 (below a budget of 3). The arms code at the time the golden ledgers were recorded never called `dev_timed_out`,
so golden_rtb_off.json is the flag-off behaviour of every arm on this fixture.

  python3 -B tests/rtb_fixture.py --write   record golden_rtb_off.json from the arms code in this checkout
  python3 -B tests/rtb_fixture.py --check   exit 0 iff this checkout reproduces golden_rtb_off.json byte for byte
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_arms as T   # noqa: E402

GOLDEN = os.path.join(HERE, "golden_rtb_off.json")
HUNG = {"A:mask_refit:0", "A:mask_refit:1", "A:length_refit:0", "A:length_refit:1", "A:validator_widen:0",
        "A:validator_widen:1", "B:const_replace:0", "B:length_refit:1"}
SEARCH_ARMS = [a for a in T.R.ARMS if a != "NULL"]


class TimeoutToy(T.DevToy):
    def __init__(self):
        T.DevToy.__init__(self)
        self.fix["G3"] = None

    def items(self):
        return [{"id": "G3", "evidence": dict(T.GAP_EV), "cluster": "unknown_verdict"}] + T.DevToy.items(self)

    def candidates(self, item):
        if item["id"] == "G3":
            return T.gap_cands("C", "new_rule", "0x0dea")
        return T.DevToy.candidates(self, item)

    def spec_constants(self, item):
        return {"0x0dea"} if item["id"] == "G3" else T.DevToy.spec_constants(self, item)

    def dev_verify(self, item, c):
        if c["edit"] in HUNG or c["edit"].startswith("C:"):
            self.calls.append(("dev", c["edit"]))
            return "UNKNOWN"
        return T.DevToy.dev_verify(self, item, c)

    def dev_timed_out(self, item, c):
        return c["edit"] in HUNG or c["edit"].startswith("C:")


def ledgers(**kw):
    """{arm: stripped events} for every arm (NULL included) on TimeoutToy, cap 40; `kw` goes to the runner."""
    out = {}
    for arm in T.R.ARMS:
        ad = TimeoutToy()
        led = T.A.Ledger(arm, T.SALT, 40)
        st = T.R.build_state(arm, led, T.DEV_LOGS, T.WITNESSES, T.DEV_LEDGERS)
        T.R._run(arm, ad, 40, T.SALT, T.triage, st, led, None, **kw)
        out[arm] = {"events": T.strip(led.to_json()), "meta": led.to_json()["meta"]}
    return out


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        with open(GOLDEN, "w") as f:
            f.write(dump(ledgers()))
    elif sys.argv[1:] == ["--check"]:
        with open(GOLDEN) as f:
            same = f.read() == dump(ledgers())
        print("golden_rtb_off: %s" % ("equal" if same else "DIFFERENT"))
        sys.exit(0 if same else 1)
    else:
        raise SystemExit(__doc__)
