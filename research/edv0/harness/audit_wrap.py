"""Run a Python script with an audit hook that logs every path the PYTHON process opens (open, os.open, listdir, exec of
subprocesses is logged by argv[0] only). Go builds and other subprocesses' own opens are NOT seen (disclosed limit).
usage: python3 -B audit_wrap.py LOG.jsonl SCRIPT.py [args...]"""
import json
import os
import runpy
import sys

log_path, script = sys.argv[1], sys.argv[2]
_f = open(log_path, "a")
_seen = set()


def hook(event, args):
    if event in ("open", "os.listdir", "os.scandir", "subprocess.Popen"):
        p = args[0] if args else None
        if event == "subprocess.Popen":
            p = (args[1] or [None])[0] if len(args) > 1 and isinstance(args[1], (list, tuple)) else args[0]
        if isinstance(p, (bytes, os.PathLike)):
            p = os.fsdecode(p)
        if isinstance(p, str) and (event, p) not in _seen:
            _seen.add((event, p))
            _f.write(json.dumps({"event": event, "path": os.path.abspath(p) if event != "subprocess.Popen" else p}) + "\n")
            _f.flush()


sys.addaudithook(hook)
sys.argv = [script] + sys.argv[3:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
