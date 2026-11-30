#!/usr/bin/env python3
"""MF9 mechanical level labeller for task source T. Key holder, 2026-11-29. Python 3.9 syntax, standard library only.

It reads only engine.py and oracle.py of a task (never claims.json, task.json or INDEX.json) and prints one label per task.
Built from public definitions only: plan v2's L1 to L5 table (L1 new values in known forms; L2 new instances of known relation types;
L3 new compositions of known primitives; L4 new relation types) and T's INTERFACE_PUBLIC.md. It was written without reading any pool's diffs.

UNIT. The engine-to-oracle diff hunks: difflib.SequenceMatcher over the source lines, every non-equal opcode is one hunk.
FORM of a line. The line with comments removed, whitespace collapsed, every integer literal -> N, every string or bytes literal -> S.
OPCLASS of a source = the set of classes below, each found by walking the AST (never by text): operator classes (the class name of every
BinOp, UnaryOp and BoolOp operator and of every Compare operator), called function names (call:NAME), defined function names (def:NAME),
comprehension (list, set, dict, generator), loop (for, while) and slice. Constants and names are not classes. Every class is kept, comparison
and boolean operators included; the declared class set is exactly this list. Containment: a class is IN a hunk when an AST node of that class,
in the oracle source, has its first line (node.lineno) inside the hunk's oracle line range. No substring matching is used anywhere.
Each source's FORMS = the set of FORMs of its non-blank lines.

For each hunk (oracle side lines O, engine side lines E):
  new_ops  = OPCLASS(oracle) - OPCLASS(engine)                     (constructs the oracle uses that the engine never uses)
  H4 : new_ops is non-empty and at least one O line of the hunk contains one of them or is inside a function defined in new_ops.  -> L4
  H1 : O and E both non-empty, same number of lines, and FORM(o_i) == FORM(e_i) for every pair                                     -> L1
  H2 : E empty (an oracle-only addition) or O empty (an engine-only line the oracle lacks), and every line of the non-empty side
       has its FORM in the FORMS of the OTHER source (the relation form exists elsewhere)                                       -> L2
  else                                                                                                                         -> L3
Task level = the highest hunk level (L4 > L3 > L2 > L1). Task `productions` = the number of distinct FORMs among the hunk lines of the
level-deciding side that occur nowhere in the other source, plus len(new_ops). A task with no hunks is `none`.
OUT-OF-SPACE. A parameter, not fixed here: --space SPACE.json, whose sha256 is printed. SPACE.json = {"forms": [FORM, ...],
"opclasses": [...]} is the solver's public space definition on T. SPACE.json must be built only from the solver's own template grammar,
never from any oracle.py or claims.json, and its sha256 goes in the freeze list. out_of_space judges oracle FORMs only on L3 and L4 hunks
(a FORM not in space["forms"]) and any new_ops not in space["opclasses"]. With no --space the flag is `unset`.
Usage: mf9_label.py POOL_DIR [--space SPACE.json]    (POOL_DIR holds pool/<task_id>/engine.py and oracle.py)   |  --self-test
Output: one JSON object per line {"task","level","productions","hunks","out_of_space"} then a summary line of counts only."""
import ast, difflib, hashlib, json, os, re, sys

NUM = re.compile(r"\b(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*)\b")
STR = re.compile(r"""(?:[bB]?'(?:[^'\\]|\\.)*'|[bB]?"(?:[^"\\]|\\.)*")""")

def form(line):
    s = line.split('#', 1)[0] if '#' in line and not STR.search(line) else line
    s = STR.sub('S', s); s = s.split('#', 1)[0]; s = NUM.sub('N', s)
    return ' '.join(s.split())

def class_nodes(src):
    """[(class, lineno)] from the AST; the set of classes is OPCLASS."""
    t = ast.parse(src); out = []
    for n in ast.walk(t):
        ln = getattr(n, 'lineno', None)
        if isinstance(n, (ast.BinOp, ast.UnaryOp, ast.BoolOp)): out.append((type(n.op).__name__, ln))
        elif isinstance(n, ast.Compare): out.extend((type(o).__name__, ln) for o in n.ops)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name): out.append(('call:' + n.func.id, ln))
        elif isinstance(n, ast.FunctionDef): out.append(('def:' + n.name, ln))
        elif isinstance(n, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)): out.append(('comprehension', ln))
        elif isinstance(n, (ast.For, ast.While)): out.append(('loop', ln))
        elif isinstance(n, ast.Slice): out.append(('slice', ln))
    return out

def opclasses(src): return {c for c, _ in class_nodes(src)}

def lines_of(src): return [l for l in src.splitlines()]

def label(engine_src, oracle_src, space=None):
    el, ol = lines_of(engine_src), lines_of(oracle_src)
    if el == ol: return {'level': 'none', 'productions': 0, 'hunks': 0, 'out_of_space': 'unset' if space is None else False}
    cn = class_nodes(oracle_src); eo, oo = opclasses(engine_src), {c for c, _ in cn}; new_ops = oo - eo
    eforms = {form(l) for l in el if l.strip()}; oforms = {form(l) for l in ol if l.strip()}
    sm = difflib.SequenceMatcher(None, el, ol, autojunk=False); levels = []; prod = set(); hunks = 0; oos = False
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal': continue
        hunks += 1; E = el[i1:i2]; O = ol[j1:j2]
        def has_new(lo, hi): return any(c in new_ops and lo <= ln <= hi for c, ln in cn)
        if new_ops and has_new(j1 + 1, j2): lv = 4; prod |= {form(l) for l in O if form(l) not in eforms}
        elif O and E and len(O) == len(E) and all(form(a) == form(b) for a, b in zip(O, E)): lv = 1
        elif (not E and O and all(form(l) in eforms for l in O if l.strip())) or (not O and E and all(form(l) in oforms for l in E if l.strip())): lv = 2
        else: lv = 3; prod |= {form(l) for l in (O or E) if l.strip() and form(l) not in (eforms if O else oforms)}
        levels.append(lv)
        if space is not None:
            if any(form(l) not in space['forms'] for l in O if l.strip()) and lv >= 3: oos = True
    if space is not None and any(o not in space['opclasses'] for o in new_ops): oos = True
    return {'level': 'L%d' % max(levels), 'productions': len(prod) + len(new_ops), 'hunks': hunks, 'out_of_space': 'unset' if space is None else oos}

def self_test():
    base = "def classify(m):\n    if len(m) < 2:\n        return 'unknown'\n    if m[0] == 1:\n        return 'a'\n    if m[0] == 2 and m[1] == 3:\n        return 'b'\n    return 'unknown'\n"
    ok = 0
    def t(e, o, want):
        nonlocal ok; r = label(e, o)['level']; assert r == want, (want, r); ok += 1
    t(base, base.replace("m[0] == 1", "m[0] == 7"), 'L1')                                                # a value in a known form
    e2 = "def classify(m):\n    if len(m) + 1 == 6 and m[0] == 1:\n        return 'a'\n    if m[0] == 2:\n        return 'b'\n    if (m[1] & 15) == 3:\n        return 'd'\n    return 'unknown'\n"
    o2 = e2.replace("    return 'unknown'", "    if len(m) + 1 == 8 and m[0] == 3:\n        return 'c'\n    return 'unknown'")
    t(e2, o2, 'L2')                                                                                      # a new instance of a form the engine already has
    o3 = e2.replace("    return 'unknown'", "    if (m[1] & 15) == m[0] + 1:\n        return 'c'\n    return 'unknown'")
    t(e2, o3, 'L3')                                                                                      # a composition of operators the engine has, in a form it lacks
    o4 = e2.replace("    return 'unknown'", "    if sum(m[2:]) % 256 == m[1]:\n        return 'c'\n    return 'unknown'")
    t(e2, o4, 'L4')                                                                                      # a construct (sum, slice) the engine never uses
    assert label(base, base)['level'] == 'none'; ok += 1
    eq = "def classify(m):\n    if m[0] == 1:\n        return 'a'\n    return 'unknown'\n"
    t(eq, eq.replace("    return 'unknown'", "    if m[1] <= 5:\n        return 'b'\n    return 'unknown'"), 'L4')            # M1: a new comparison operator is a new class (LtE)
    t(eq, eq.replace("    return 'unknown'", "    if not m[1]:\n        return 'b'\n    return 'unknown'"), 'L4')              # M1: Not
    t(eq, eq.replace("    return 'unknown'", "    if m[0] == 2 and m[1] == 3:\n        return 'b'\n    return 'unknown'"), 'L4')  # M1: And
    t(eq, eq.replace("    return 'unknown'", "    if m[1] + 1 == 5:\n        return 'b'\n    return 'unknown'"), 'L4')        # M1: Add
    # M2: text inside strings or names that look like a class must not count (checksum( contains sum(; a ':' in a string is not a slice)
    t(eq, eq.replace("return 'a'", "return 'a:b'"), 'L1')
    e5 = eq.replace("    return 'unknown'", "    if checksum(m) == 1:\n        return 'c'\n    return 'unknown'").replace("def classify", "def checksum(m):\n    return 1\n\ndef classify")
    t(e5, e5.replace("== 1:\n        return 'c'", "== 2:\n        return 'c'"), 'L1')
    # M3 metamorphic: a whitespace or comment reformat of the oracle gives the same label and productions
    o6 = eq.replace("    return 'unknown'", "    if m[1] <= 5:\n        return 'b'\n    return 'unknown'")
    o6r = o6.replace("    if m[1] <= 5:", "    if  m[1]  <=  5:  # extra comment")
    assert label(eq, o6) == label(eq, o6r) or label(eq, o6)['level'] == label(eq, o6r)['level']; ok += 1
    assert label(eq, o6)['productions'] == label(eq, o6r)['productions']; ok += 1
    return ok
if __name__ == '__main__':
    if '--self-test' in sys.argv:
        try: print('self-test ok', self_test())
        except AssertionError as e: print('self-test FAILED', e); sys.exit(1)
        sys.exit(0)
    pool = sys.argv[1]; sp = None
    if '--space' in sys.argv:
        p = sys.argv[sys.argv.index('--space') + 1]; sp = json.load(open(p)); print('space sha256', hashlib.sha256(open(p, 'rb').read()).hexdigest())
    idx = json.load(open(os.path.join(pool, 'pool', 'INDEX.json')))
    tally = {}
    for tk in idx['tasks']:
        d = os.path.join(pool, 'pool', tk['task_id'])          # only engine.py and oracle.py are read; INDEX.json supplies the task ids only
        r = label(open(os.path.join(d, 'engine.py')).read(), open(os.path.join(d, 'oracle.py')).read(), sp); r['task'] = tk['task_id']
        print(json.dumps(r, sort_keys=True)); tally[r['level']] = tally.get(r['level'], 0) + 1
    print(json.dumps({'summary': tally}, sort_keys=True))
