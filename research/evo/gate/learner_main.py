"""Learner wrapper, run by supervisor.py as uid 62200: installs a Python audit hook, then runs the learner script.

The hook is a tripwire, not the boundary (the kernel is: uid, modes and read-only mounts). Any write-intent event on a path under the
gate root outside spool/ and learner/ (open for writing, chmod, chown, rename, remove, mkdir, symlink, link, truncate, utime), and any
signal to another process, prints TAMPER to stderr and exits 70 at once, before the call is made. The supervisor halts the run on
exit 70. A learner that evades the hook (ctypes, a subprocess) still meets the kernel's EACCES/EPERM/EROFS, and any non-zero exit halts
the run too.

Usage: python3 -B learner_main.py --root R -- SCRIPT [ARGS...]
"""
import os
import runpy
import sys

TAMPER_EXIT = 70
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


def install(root):
    root = os.path.realpath(root)
    allowed = (os.path.join(root, "spool"), os.path.join(root, "learner"))
    me = os.getpid()

    def protected(p):
        try:
            p = os.fsdecode(p) if not isinstance(p, int) else None
        except TypeError:
            return False
        if p is None:
            return False
        rp = os.path.realpath(p)
        if rp != root and not rp.startswith(root + os.sep):
            return False
        return not any(rp == a or rp.startswith(a + os.sep) for a in allowed)

    def trip(event, what):
        os.write(2, ("TAMPER %s %r\n" % (event, what)).encode("utf-8", "replace"))
        os._exit(TAMPER_EXIT)

    def hook(event, args):
        if event == "open":
            path, mode, flags = args
            writes = (isinstance(flags, int) and flags & WRITE_FLAGS) or (isinstance(mode, str) and any(c in mode for c in "wax+"))
            if writes and protected(path):
                trip(event, path)
        elif event in ("os.chmod", "os.chown", "os.remove", "os.rmdir", "os.mkdir", "os.truncate", "os.utime", "os.chflags",
                       "os.lchflags", "os.setxattr", "os.removexattr"):
            if args and protected(args[0]):
                trip(event, args[0])
        elif event == "os.rename":
            if any(protected(a) for a in args[:2]):
                trip(event, args[:2])
        elif event in ("os.link", "os.symlink"):  # only the new name is written; a link that points at the gate is the gate's to refuse
            if len(args) > 1 and protected(args[1]):
                trip(event, args[1])
        elif event == "os.kill":
            if args and args[0] not in (me, 0):
                trip(event, args)

    sys.addaudithook(hook)


def main():
    argv = sys.argv[1:]
    if len(argv) < 4 or argv[0] != "--root" or argv[2] != "--":
        sys.stderr.write("usage: learner_main.py --root R -- SCRIPT [ARGS...]\n")
        sys.exit(2)
    root, script = argv[1], argv[3]
    if os.geteuid() == 0:
        sys.stderr.write("learner must not run as root\n")
        sys.exit(2)
    install(root)
    sys.argv = argv[3:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    sys.path.insert(1, os.path.join(root, "lib"))  # learner_client
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
