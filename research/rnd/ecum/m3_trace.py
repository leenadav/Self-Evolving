"""E-CUM M3 pilot: the arm launcher that records and refuses task access (CF condition 1, PI's assertion).

  python3 -I -B m3_trace.py --trace TRACE.json -- <solver.py arguments>

The M3 generator is public, so the arm process could import it and reach the reference fix. This launcher is the
harness's, not the arm's: it imports the generator, wraps every task generate.draw returns in a proxy, and then runs
solver.main with the given arguments in the same process. The proxy records each attribute name the solver reads on
the task and raises on any name outside solver.M3_ALLOWED (space, check_detail), so a read of submit, true_fix,
recipe, key, comp_pos, comp_neg or anything else fails the arm. It also refuses m3_bundle.Task being built
directly. At exit it writes {"accessed": {name: count}, "refused": [...]} to TRACE.json; the harness
requires that file, an empty "refused" and accessed names within M3_ALLOWED, and seals the trace's sha256 per task."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solver as SV  # noqa: E402

sys.path.insert(0, SV.M3_DIR)
import generate as G  # noqa: E402
import m3_bundle as MB  # noqa: E402

ACCESSED, REFUSED = {}, []


class Refused(Exception):
    pass


class TracedTask:
    __slots__ = ("_t",)

    def __init__(self, t):
        object.__setattr__(self, "_t", t)

    def __getattr__(self, name):
        if name not in SV.M3_ALLOWED:
            REFUSED.append(name)
            raise Refused("the arm read task.%s, which it may not" % name)
        ACCESSED[name] = ACCESSED.get(name, 0) + 1
        return getattr(object.__getattribute__(self, "_t"), name)

    def __setattr__(self, name, value):
        REFUSED.append("set:" + name)
        raise Refused("the arm wrote task.%s" % name)


_draw = G.draw


def traced_draw(*a, **k):
    return TracedTask(_draw(*a, **k))


def _no_task(*a, **k):
    REFUSED.append("Task()")
    raise Refused("the arm built a task directly")


def main(argv):
    i = argv.index("--")
    trace = argv[argv.index("--trace") + 1]
    G.draw = traced_draw
    MB.Task = _no_task  # generate.draw keeps its own binding of Task; a direct m3_bundle.Task(...) is refused
    rc = 1
    try:
        rc = SV.main(argv[i + 1:])
    finally:
        with open(trace, "w") as f:
            json.dump({"accessed": ACCESSED, "refused": REFUSED}, f, sort_keys=True)
    return rc


def check(trace_path):
    """Harness side: (ok, summary) for a trace file."""
    try:
        with open(trace_path) as f:
            t = json.load(f)
    except (OSError, ValueError):
        return False, "no trace"
    if t.get("refused"):
        return False, "refused access: %s" % t["refused"]
    extra = set(t.get("accessed", {})) - set(SV.M3_ALLOWED)
    if extra:
        return False, "accessed outside the allowed set: %s" % sorted(extra)
    return True, t


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
