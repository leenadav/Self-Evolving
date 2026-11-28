"""Dev split and run ledger (F-7 condition 2).

Tuning half (7 families, one adjacency component): C-BER, C-SMB, C-TPKT, C-RPCIDL.
Reporting half (4 independent clusters): C-DBWIRE, C-MBAP, C-OPCUA, C-SOCKS.
While tuning, only tuning-half families are targets AND KB sources. The reporting half is touched by one
KB-arm run per learner hash; the ledger refuses a second one.
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "results", "run_ledger.json")
TUNING_CLUSTERS = ("C-BER", "C-SMB", "C-TPKT", "C-RPCIDL")
REPORTING_CLUSTERS = ("C-DBWIRE", "C-MBAP", "C-OPCUA", "C-SOCKS")
HASHED_FILES = ("learner.py", "learner3.py", "ecert.py", "kb.py", "kb3.py", "arms.py", "arms3.py", "run.py", "stats.py", "gate.py")


def halves(fam2c, fams):
    t = sorted(f for f in fams if fam2c[f] in TUNING_CLUSTERS)
    r = sorted(f for f in fams if fam2c[f] in REPORTING_CLUSTERS)
    assert set(t) | set(r) == set(fams) and not set(t) & set(r)
    return t, r


def learner_hash():
    h = hashlib.sha256()
    for n in HASHED_FILES:
        p = os.path.join(HERE, n)
        if os.path.exists(p):
            h.update(n.encode())
            h.update(open(p, "rb").read())
    return h.hexdigest()


def _load():
    if os.path.exists(LEDGER):
        return json.load(open(LEDGER))
    return {"entries": []}


def record_reporting_run(tag):
    """One KB-arm run on the reporting half per learner hash. Raises on a second."""
    led = _load()
    h = learner_hash()
    if any(e["learner_hash"] == h and e["half"] == "reporting" for e in led["entries"]):
        raise RuntimeError("the reporting half was already used for learner hash %s; a changed learner needs a listed variant" % h[:12])
    led["entries"].append({"learner_hash": h, "half": "reporting", "tag": tag})
    json.dump(led, open(LEDGER, "w"), indent=1, sort_keys=True)
    return h
