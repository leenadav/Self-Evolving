"""Executor wrapper for an M3 bundle engine: run_engine.py ENGINE_PY INPUT_FILE -> one word."""
import importlib.util, sys
spec = importlib.util.spec_from_file_location("engine", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
r = m.classify(open(sys.argv[2], "rb").read())
print("none" if r is None else r)
