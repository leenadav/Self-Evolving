"""Run a command with the mask list hidden (custody by prevention; PI 22:24Z, CF conditions 22:24Z).
Runs as the first process inside `unshare -r -m` (a private mount namespace), then:
  1. checks the list sha; mounts an empty read-only tmpfs over every listed directory; checks each is a tmpfs mount with 0 entries
  2. canary: the harness-owned canary directory is on the list; reading its known file must fail inside the namespace
  3. hides the list file itself (bind-mounts /dev/null over it), so no child can read the folder names
  4. checks every needed path (MASK_NEED, os.pathsep-separated) is readable and not under a masked path
  5. writes a status JSON (no folder names: per path only "unreadable") to STATUS, then execs the command
Any failure exits 97 before the command starts (fail closed).
usage: unshare -r -m python3 -B mask_exec.py MASK_LIST.txt SHA256 STATUS.json -- CMD ARGS..."""
import hashlib
import json
import os
import subprocess
import sys

CANARY_FILE = "canary.txt"


def die(msg):
    sys.stderr.write("mask_exec: refused, %s\n" % msg)
    sys.exit(97)


def tmpfs_mounts():
    out = set()
    for line in open("/proc/self/mountinfo"):
        left, _, right = line.partition(" - ")
        if right.split()[0] == "tmpfs":
            out.add(left.split()[4])
    return out


def main():
    i = sys.argv.index("--")
    lst, sha, status = sys.argv[1], sys.argv[2], sys.argv[3]
    raw = open(lst, "rb").read()
    if hashlib.sha256(raw).hexdigest() != sha:
        die("list sha mismatch")
    # real paths: /mnt/project-files is a symlink, and /proc/self/mountinfo shows resolved mount points
    paths = [os.path.realpath(x.strip()) for x in raw.decode().splitlines() if x.strip().startswith("/")]
    canary = [p for p in paths if p.rstrip("/").endswith("canary_masked")]
    if len(canary) != 1:
        die("no canary directory on the list")
    for p in paths:
        if not os.path.isdir(p):
            die("a listed path is missing (#%d)" % paths.index(p))
        if subprocess.run(["mount", "-t", "tmpfs", "-o", "ro,size=4k,mode=0555", "none", p]).returncode != 0:
            die("cannot mask path #%d" % paths.index(p))
    mounted = tmpfs_mounts()
    per = []
    for p in paths:
        if p not in mounted or os.listdir(p):
            die("mask not in effect for path #%d" % paths.index(p))
        per.append("unreadable")
    try:
        open(os.path.join(canary[0], CANARY_FILE)).read()
        die("canary readable inside the namespace")
    except OSError:
        canary_res = "unreadable"
    if subprocess.run(["mount", "--bind", "/dev/null", os.path.realpath(lst)]).returncode != 0 or open(lst, "rb").read():
        die("cannot hide the list file")
    need = [x for x in os.environ.get("MASK_NEED", "").split(os.pathsep) if x]
    for n in need:
        a = os.path.realpath(n)
        if any(a == p or a.startswith(p.rstrip("/") + "/") for p in paths):
            die("a needed path is under a masked path (need #%d)" % need.index(n))
        if not os.access(a, os.R_OK):
            die("a needed path is not readable (need #%d)" % need.index(n))
    json.dump({"list_sha256": sha, "n_masked": len(paths), "per_path": per, "canary": canary_res, "list_file_hidden": True,
               "needed_paths_ok": len(need)}, open(status, "w"), sort_keys=True)
    os.execvp(sys.argv[i + 1], sys.argv[i + 1:])


if __name__ == "__main__":
    main()
