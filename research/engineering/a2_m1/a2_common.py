"""[CORE] Shared constants and helpers for the A2 pipeline (M1 side). Target-free: nothing here names a family, port, constant or site.
Python 3.9, standard library only."""
import hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
A0_DIR = os.path.join(os.path.dirname(HERE), "m1_pipeline")
SYSTEM_ID = "A2"
REPORT_SCHEMA = "m1-report/2"
GRAPH_SCHEMA = "a2-host-graph/1"
FINDINGS_SCHEMA = "a2-ledger-findings/1"

# Outcome classes of the specification (A2_SPEC section 3); the adapter maps host constructs to these.
CLASSES = ("Identified", "Unsupported", "Malformed", "Budget", "Ambiguous", "NoDispatch")
NEVER_EXCUSED = ("Malformed", "Budget", "Ambiguous")  # prereg section 8.2 (M08): these stay gap candidates
TAGS = ("declared_limit", "declared_scope", "undeclared")
PREDICATE_KINDS = ("Const", "Range", "LenRel", "Checksum", "Echo")
SWITCHES = ("ledger", "grammar", "precedence", "tests")  # the 16-cell ablation lattice is every subset of these

# Committed nonce for the placebo seeds: seeds are derived from it, the placebo kind and the tree's file list, so the pipeline hash commits them (prereg 8.1).
PLACEBO_NONCE = "c0a2b6e1d94f47a3b8e5f1209d7c36a4e81b5f02a7d3c9e64f18b0d52e7a9c31"


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def a0_sha256():
    sys.path.insert(0, A0_DIR)
    import m1_common
    return m1_common.pipeline_sha256()


def a2_sha256():
    """Hash of the A2 pipeline: its own top-level .py files and LOCK.txt (sorted names and contents), plus the hash of the frozen A0 code it imports."""
    h = hashlib.sha256()
    for name in sorted(n for n in os.listdir(HERE) if n.endswith(".py") or n == "LOCK.txt"):
        h.update(name.encode() + b"\0")
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read() + b"\0")
    h.update(b"a0=" + a0_sha256().encode())
    return h.hexdigest()


def placebo_seed(kind, files):
    """Seed of a placebo for one tree: sha256 of the committed nonce, the kind (P or L) and the sorted relative paths of the tree's files."""
    d = hashlib.sha256((PLACEBO_NONCE + "|" + kind + "|" + "\n".join(sorted(files))).encode()).digest()
    return int.from_bytes(d[:8], "big")
