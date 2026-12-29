"""Hosting learners verbatim (UNI-REPAIR). A hosted learner's code is NOT copied or rewritten: the plug-in imports the original file at its
original path, and every hosted file must have the sha256 pinned in the plug-in's PINS.json (the bytes of Self-Evolving main cb935d2c, as
edv0/unified/MANIFEST.md lists them). `verify(pins)` is called before every use; a pinned file that is changed or missing refuses the run (files not listed in PINS are not checked).
`verify_module(mod, rel)` refuses a hosted module whose __file__ is not the pinned file (a copy imported from another path).

`Tap` counts what a hosted function returns without changing it: it replaces a module attribute by a wrapper that calls the original with the
same arguments and returns its result unchanged, and puts the original back on exit (also on an error). The file's bytes never change; only
names looked up at call time are wrapped. The tests show that the hosted results are the same with and without the tap."""
import hashlib
import importlib.util
import json
import os

EDV0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # research/evo/edv0
REPO = os.path.dirname(os.path.dirname(os.path.dirname(EDV0)))          # the repository root
BASE_COMMIT = "cb935d2c"                                              # Self-Evolving main, the MANIFEST's "main"


def file_sha(rel):
    with open(os.path.join(REPO, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_pins(pins_path):
    with open(pins_path) as f:
        return json.load(f)


def mismatches(pins_path):
    """[(repo path, have[:8], want[:8])] for every pinned file whose bytes differ or that is missing. Empty = all hosted bytes are the pinned ones."""
    out = []
    for rel, want in sorted(read_pins(pins_path)["files"].items()):
        try:
            have = file_sha(rel)
        except OSError:
            have = "missing"
        if have != want:
            out.append((rel, have[:8], want[:8]))
    return out


class PinMismatch(SystemExit):
    pass


def verify(pins_path):
    bad = mismatches(pins_path)
    if bad:
        raise PinMismatch("hosted files differ from the pin: %s" % bad)


def verify_module(mod, rel):
    f = getattr(mod, "__file__", None)
    if not f or os.path.realpath(f) != os.path.realpath(os.path.join(REPO, rel)):
        raise PinMismatch("module %s is %r, not the pinned %s" % (getattr(mod, "__name__", "?"), f, rel))


def load_path(rel, name):
    """Import a hosted file that is not in a package (synth_b/learn.py, profile1/compile.py) by its path, under `name`."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Tap(object):
    """with Tap(module, "fn", record): ... -> every call of module.fn records (args, kwargs, result) and returns the result unchanged."""
    def __init__(self, module, attr, record):
        self.module, self.attr, self.record = module, attr, record

    def __enter__(self):
        self.orig = getattr(self.module, self.attr)
        orig, record = self.orig, self.record

        def tapped(*a, **kw):
            r = orig(*a, **kw)
            record(a, kw, r)
            return r
        setattr(self.module, self.attr, tapped)
        return self

    def __exit__(self, *exc):
        setattr(self.module, self.attr, self.orig)
        return False


def canon(obj):
    """The rule text of a JSON-able rule: sorted keys, no spaces (distinct texts count toward N_max)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))
