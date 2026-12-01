"""The isolated detector clone: the pinned base (git archive, no history) plus the admitted diffs, in order.

The production repository is only read (`git archive` of the pinned commit from a local checkout). The clone is a plain directory with
no .git; `admit` applies an accepted diff in place and appends it to `.evo_admitted.jsonl` inside the clone."""
import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADMITTED = ".evo_admitted.jsonl"
BASE_FILE = ".evo_base.json"
LEGACY_BASE = "352b00cce317ec513494ce4ce0e93fc25643ba63"  # the only base before the base became a parameter (clones without BASE_FILE)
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


def clone_source(root):
    """The clone's .evo_base.json record ({"base_commit", "base_tree"} for a pinned base; {"source": "tarball", "tarball_sha256"} for
    a custody tarball), or {} for clones made before the record existed."""
    try:
        with open(os.path.join(root, BASE_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def check_tar_members(tf):
    """Strict member check for a tarball from outside git (a custody D0 tree): only regular files and directories; no symbolic or
    hard links, devices or fifos; no absolute names, no '..' component. Raises RuntimeError naming the first bad member."""
    for m in tf.getmembers():
        name = m.name
        parts = name.replace("\\", "/").split("/")
        if name.startswith("/") or os.path.isabs(name) or ".." in parts:
            raise RuntimeError("unsafe tar member name %r" % name)
        if not (m.isfile() or m.isdir()):
            raise RuntimeError("tar member %r is not a regular file or directory (type %r)" % (name, m.type))


def materialize_tarball(tar_path, dest, sha256):
    """Write a custody tarball (e.g. the key holder's D0 learner tree) into dest (which must not exist), after checking the tarball's
    sha256 and every member (check_tar_members). The driver calls this, never the learner. Returns tree_id(dest), which the driver
    asserts equal to the tree hash the key holder ledgered."""
    if os.path.exists(dest):
        raise FileExistsError("clone destination exists: %s" % dest)
    with open(tar_path, "rb") as f:
        data = f.read()  # read once: the bytes hashed are the bytes extracted
    got = hashlib.sha256(data).hexdigest()
    if got != sha256:
        raise RuntimeError("tarball sha256 %s, expected %s" % (got, sha256))
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        check_tar_members(tf)
        os.makedirs(dest)
        for m in tf.getmembers():
            m.mode = (m.mode & 0o755) | (0o700 if m.isdir() else 0o600)
        tf.extractall(dest)
    with open(os.path.join(dest, ADMITTED), "w"):
        pass
    with open(os.path.join(dest, BASE_FILE), "w", encoding="utf-8") as f:
        json.dump({"source": "tarball", "tarball_sha256": sha256}, f, sort_keys=True)
    return tree_id(dest)


def base_of(root):
    """The base commit a clone was materialised from (clones made before the base became a parameter: LEGACY_BASE, 352b00c; a
    custody tarball: None, since its tree is not a public commit)."""
    src = clone_source(root)
    if src.get("source") == "tarball":
        return None
    return src.get("base_commit") or LEGACY_BASE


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
