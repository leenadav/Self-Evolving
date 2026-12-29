#!/usr/bin/env python3
"""Turn a learned vote (strings.learn_vote) into a mimetype detector, in an ISOLATED copy of the module. Never edits upstream."""
import re


def _lit(s):
    return '"' + "".join("\\x%02x" % c for c in s) + '"'


def go_func(name, rules):
    out = ["// %s is generated from labelled example files. %d rules, majority vote." % (name, len(rules)),
           "func %s(raw []byte, _ uint32) bool {" % name, "\tvotes := 0"]
    if any(rules):
        out.append("\thas := func(s string) bool { return bytes.Contains(raw, []byte(s)) }")
    for r in rules:
        alts = [" && ".join(("" if p else "!") + "has(%s)" % _lit(s) for p, s in conj) for conj in r]
        out.append("\tif %s {\n\t\tvotes++\n\t}" % (" ||\n\t\t".join("(%s)" % a for a in alts) if alts else "false"))
    out += ["\treturn 2*votes > %d" % len(rules), "}"]
    return "\n".join(out) + "\n"


def install(root, detectors):
    """detectors: {tree variable: rules, or None for the gap (never matches)}. Rewires each node's detector in root/tree.go."""
    p = root + "/tree.go"
    tree = open(p).read()
    src = ["package magic\n"] + (['import "bytes"\n'] if any(r for v in detectors.values() for r in (v or [])) else [])
    for var, rules in sorted(detectors.items()):
        name = "Learned" + var.capitalize()
        tree, n = re.subn(r'(\n\t%s\s*= newMIME\("[^"]*", "[^"]*", )magic\.\w+' % var, lambda m: m.group(1) + "magic." + name, tree)
        if n != 1:
            raise SystemExit("node %r found %d times: refused" % (var, n))
        src.append(go_func(name, rules or []))
    open(p, "w").write(tree)
    with open(root + "/internal/magic/learned.go", "w") as f:
        f.write("\n".join(src))
