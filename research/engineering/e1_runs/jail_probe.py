"""Arm-side probe (runs INSIDE the harness jail as the arm uid): open() each path and report the errno, and list the pids visible in /proc. Writes OUT/probe.json. Not an arm; used by e1_runner.py probe-jail."""
import errno, json, os, sys
out, hostpid = sys.argv[1], int(sys.argv[2])
res = {}
for p in sys.argv[3:]:
    try:
        if os.path.isdir(p) and not os.path.islink(p):
            os.listdir(p)
        else:
            open(p, "rb").read(1)
        res[p] = "OPENED"
    except OSError as e:
        res[p] = errno.errorcode.get(e.errno, str(e.errno))
pids = sorted(int(n) for n in os.listdir("/proc") if n.isdigit()) if os.path.isdir("/proc") else []
try:
    os.stat("/proc/%d" % hostpid)
    visible = True
except OSError:
    visible = False
os.makedirs(out, exist_ok=True)
json.dump({"uid": os.getuid(), "paths": res, "proc_pids": pids, "harness_pid": hostpid, "harness_pid_visible": visible}, open(os.path.join(out, "probe.json"), "w"), indent=1, sort_keys=True)
