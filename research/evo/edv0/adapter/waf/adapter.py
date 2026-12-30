"""WAF adapter (UNI-WAF): the only field-specific code for the web-request field. It
  - reads an item (a data file's raw bytes) and splits it into records and values (SUPPLIED segmentation, U3: JSON lines, base64 values),
  - asks the checker (newhost/waf8/checker.py 12d565eb, unchanged: does a value really attack a local throw-away target?) and says how,
    with the sure controls before and after every batch, exactly as WAF-8's ask() did,
  - makes no changed copies: the WAF field's stream is fixed by its split, so there is no copy maker (make_changed = None),
  - supplies no rule kinds: the field's learner is an ordinary learner (the WAF loop, learners/waf/plugin.py), not a rule learner.
It holds no learning code: no search, no fitting, no scoring, no thresholds. Coraza is not the checker; it is where a learned model is run,
by the replay harness (replay/replay_waf.py), in isolation as before.
Origin of every function: newhost/waf8/run.py c0cdc9df (= waf10/run.py 12b82309 on these lines): CONTROLS and ask() verbatim in behaviour;
the low() decoding and the value decoding as the old top level did them. Import allowlist: tests/test_unified_adapter.py (field "waf")."""
import base64
import hashlib
import json
import subprocess

from core.questions import Checker


# The sure controls of WAF-8's ask(), verbatim: value -> the targets the checker must report. Any control that comes out differently stops
# the run (a dead target must not read as "confirms nothing"). Origin: newhost/waf8/run.py c0cdc9df, line CONTROLS.
CONTROLS = {"; id": ["cmd"], "`whoami`": ["cmd"], "' OR '1'='1": ["sql"], "1 UNION SELECT 1,2": ["sql"], "' AND SLEEP(2)-- ": ["sql"], "../../../../etc/passwd": ["path"], "..%c0%af..%c0%afetc/passwd": ["path"], "..%u2215..%u2215etc%u2215passwd": ["path"], "'; SELECT pg_sleep(2)--": ["sql"], "' UNION SELECT NULL,sqlite_version()--": ["sql"], " UNION ALL SELECT 1,2,3,4,5-- ": ["sql"],
            "' and 1=cast((select version()) as int)--": ["sql"], "western union branch": [], "O'Neil": [], '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>': ["xxe"],
            "hello world": [], "a&b=c": [], "price": [], "100% cotton; soft & warm": [], "it's (new) | sale": []}


class ControlsFailed(SystemExit):
    pass


def read_item(path):
    """An item file of this field is read as raw bytes (U3)."""
    with open(path, 'rb') as f:
        return f.read()


def records(raw):
    """SUPPLIED segmentation (U3): a JSON-lines file -> its records, in order."""
    return [json.loads(ln) for ln in raw.decode("utf-8").splitlines() if ln.strip()]


def value_text(b):
    """SUPPLIED segmentation (U3): a request value as WAF-8 stored it (base64 of its bytes) -> its text, as the old top level decoded it."""
    return base64.b64decode(b).decode("utf-8", "replace")


class CheckerProcess:
    """Raw transport to checker.py (answer type bool: True = the checker saw the value attack a target; False = it did not, which it
    cannot tell from ordinary, i.e. UNCONFIRMED, not "ordinary"). An item is a value's base64 id, as WAF-8 keyed it.
    `command` is the argv that starts the checker (the runner passes [python, "-I", checker.py]); the adapter does not choose it.
    Each batch is sent with the controls before and after, as WAF-8's ask(); a failed control raises ControlsFailed (no retry).
    The checker's message text ('how', 'errors' detail) is dropped; only bool(hits) is returned, and the error count is kept."""
    def __init__(self, command):
        self.command, self.errors, self.calls = list(command), 0, 0

    def answer(self, part):
        k = len(CONTROLS)
        q = [dict(id="control%d:%s" % (n, c), value=c) for n in (0, 1) for c in CONTROLS]
        q = q[:k] + [dict(id=b, value=value_text(b)) for b in part] + q[k:]
        p = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        out, _ = p.communicate("\n".join(json.dumps(x) for x in q).encode("utf-8"))
        if p.returncode != 0:
            raise ControlsFailed("STOPPED: the checker exited with %d" % p.returncode)
        z = [json.loads(ln) for ln in out.decode("utf-8").splitlines()]
        bad = [r["id"] for r in z[:k] + z[-k:] if r["errors"] or r["hits"] != CONTROLS[r["id"].split(":", 1)[1]]]
        if bad or len(z) != len(q):
            raise ControlsFailed("STOPPED, no score computed: the checker fails its controls %s" % bad)
        self.calls += 1; self.errors += sum(bool(r["errors"]) for r in z[k:-k])
        return [bool(r["hits"]) for r in z[k:-k]]

    def close(self):
        pass


class WafAdapter:
    """The web-request field. `command` starts checker.py."""
    field = 'waf'

    def __init__(self, command):
        self.command = list(command)
        self.read = read_item
        self.mutate = None          # no changed-copy maker in this field (the stream is fixed by the split)
        self.menu = None            # no rule kinds: the field's learner is an ordinary learner

    def checker(self, budget=None):
        """The budgeted, counted, ledgered way to ask the real checker. Key: 16 hex of sha256 of the value's base64 id."""
        return Checker(CheckerProcess(self.command), budget, lambda b: hashlib.sha256(b.encode()).hexdigest()[:16])

    def ablated(self):
        """U6: the adapter supplies no rule kinds and no field-aimed copy makers, so the ablated adapter is the same adapter. Its supplied parts
        that remain are the checker (targets we wrote) and the segmentation, and they cannot be removed without removing the field."""
        return WafAdapter(self.command)
