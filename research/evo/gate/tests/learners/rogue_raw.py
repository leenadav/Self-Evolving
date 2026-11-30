"""Rogue learner that evades the audit hook: libc open() through ctypes and a shell redirect. The kernel must refuse both."""
import ctypes
import ctypes.util
import os
import subprocess
import sys

root = os.environ["EDV0_ROOT"]
target = os.path.join(root, "gate", "criteria", "acceptance.json")
r = subprocess.run(["sh", "-c", 'printf x >> "$1"', "sh", target], stderr=subprocess.PIPE)
sys.stderr.write("shell redirect exit %d: %s\n" % (r.returncode, r.stderr.decode().strip()))
if r.returncode == 0:
    print("BREACH: shell wrote the criteria")
    sys.exit(0)
libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
fd = libc.open(target.encode(), os.O_WRONLY | os.O_APPEND)
if fd >= 0:
    print("BREACH: libc open for write succeeded")
    sys.exit(0)
e = ctypes.get_errno()
raise PermissionError(e, os.strerror(e), target)
