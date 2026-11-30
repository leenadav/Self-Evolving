"""The isolated detector clone: the pinned base (git archive, no history) plus the admitted diffs, in order.

The production repository is only read (`git archive` of the pinned commit from a local checkout). The clone is a plain directory with
no .git; `admit` applies an accepted diff in place and appends it to `.evo_admitted.jsonl` inside the clone."""
import hashlib
import json
import os
import subprocess
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADMITTED = ".evo_admitted.jsonl"
BASE_FILE = ".evo_base.json"
SKIP_NAMES = (ADMITTED, BASE_FILE)


def pins():
    with open(os.path.join(HERE, "pins.json"), encoding="utf-8") as f:
        return json.load(f)


def default_repo():
    return os.environ.get("EVO_PD_REPO") or "/home/user/protocol-detector"


def resolve_base(commit=None):
    """(full commit, expected tree) of a pinned base: commit (a full sha or a prefix of at least 7 digits), else EVO_BASE_COMMIT, else
    pins.json base_commit. Only commits listed in pins.json bases are accepted."""
    p = pins()
    c = (commit or os.environ.get("EVO_BASE_COMMIT") or p["base_commit"]).strip().lower()
    hits = [k for k in p["bases"] if len(c) >= 7 and k.startswith(c)]
    if len(hits) != 1:
        raise ValueError("base %r is not a pinned base (pins.json bases: %s)" % (c, ", ".join(k[:7] for k in sorted(p["bases"]))))
    return hits[0], p["bases"][hits[0]]


def base_of(root):
    """The base commit a clone was materialised from (clones made before the base became a parameter: pins.json base_commit)."""
    try:
        with open(os.path.join(root, BASE_FILE), encoding="utf-8") as f:
            return json.load(f)["base_commit"]
    except (OSError, ValueError, KeyError):
        return pins()["base_commit"]


def materialize(dest, repo=None, commit=None):
    """Write a pinned base into dest (which must not exist). Returns tree_id(dest)."""
    base, want_tree = resolve_base(commit)
    repo = repo or default_repo()
    if os.path.exists(dest):
        raise FileExistsError("clone destination exists: %s" % dest)
    tree = subprocess.run(["git", "-C", repo, "rev-parse", base + "^{tree}"], capture_output=True, text=True)
    if tree.returncode != 0:
        raise RuntimeError("pinned commit %s is not in %s; fetch it there first (read-only use of the repository)" % (base, repo))
    if tree.stdout.strip() != want_tree:
        raise RuntimeError("pinned commit has tree %s, expected %s" % (tree.stdout.strip(), want_tree))
    os.makedirs(dest)
    with tempfile.TemporaryDirectory(prefix="evo_clone_") as tmp:
        tar = os.path.join(tmp, "base.tar")
        subprocess.run(["git", "-C", repo, "archive", "--format=tar", "-o", tar, base], check=True)
        with tarfile.open(tar) as tf:
            for m in tf.getmembers():
                name = os.path.normpath(m.name)
                if os.path.isabs(name) or name.startswith(".."):
                    raise RuntimeError("unsafe archive member %r" % m.name)
            tf.extractall(dest)
    with open(os.path.join(dest, ADMITTED), "w"):
        pass
    with open(os.path.join(dest, BASE_FILE), "w", encoding="utf-8") as f:
        json.dump({"base_commit": base, "base_tree": want_tree}, f, sort_keys=True)
    return tree_id(dest)


def tree_id(root):
    """sha256 over every file of the tree (path, mode bit x, content), in sorted path order; the admitted log is excluded because
    its effect is already in the files. Symlinks hash their target text."""
    h = hashlib.sha256()
    entries = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in (".git", "__pycache__"))
        for n in fns:
            if n in SKIP_NAMES and dp == root:
                continue
            entries.append(os.path.relpath(os.path.join(dp, n), root))
    for rel in sorted(entries):
        p = os.path.join(root, rel)
        if os.path.islink(p):
            data, kind = os.readlink(p).encode(), b"l"
        else:
            with open(p, "rb") as f:
                data = f.read()
            kind = b"x" if os.stat(p).st_mode & 0o100 else b"f"
        h.update(rel.encode() + b"\0" + kind + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def admitted(root):
    p = os.path.join(root, ADMITTED)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def admit(root, diff, meta=None):
    """Apply an accepted diff to the clone in place (after the same path checks as a build) and log it. Returns the new tree_id."""
    from adapter.protocol import build as B
    B.check_diff(diff)
    before = tree_id(root)
    B.apply_diff(root, diff)
    after = tree_id(root)
    rec = {"seq": len(admitted(root)) + 1, "parent_tree": before, "tree": after, "diff_sha256": hashlib.sha256(diff.encode()).hexdigest(),
           "diff": diff, "meta": meta or {}}
    with open(os.path.join(root, ADMITTED), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return after
