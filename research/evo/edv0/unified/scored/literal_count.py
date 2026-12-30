#!/usr/bin/env python3
"""U1 for the protocol field: counts the literals of the adapter and the scored runner other than 0, 1, -1 and len (AST scan, no import of the scanned code).
    python3 literal_count.py [--self-test]        (from research/evo/edv0)
Counted: every int/float/bytes literal and every str literal that is not a docstring, a dict key of a keyword call, a format string for messages (str containing a space and used only
in raise/print/strings of length > 24 are still counted: only docstrings are skipped); bools and None are not literals here. Prints per file the numeric values (they are numbers, not
names) and, for strings and bytes, only their NUMBER and the total length class (never the text: the config holds opaque family tokens). The RESULT prints the grand total."""
import ast
import os
import sys

FILES = ["adapter/pchk/config.py", "adapter/pchk/loader.py", "adapter/pchk/maker.py", "adapter/pchk/oracle.py", "adapter/pchk/view.py",
         "unified/scored/engine_run.py", "unified/scored/run_arm.py"]
EXEMPT_NUMS = (0, 1, -1)


def scan(src):
    tree = ast.parse(src)
    doc_ids = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant) \
                and isinstance(n.body[0].value.value, str):
            doc_ids.add(id(n.body[0].value))
    nums, strs, byts = [], 0, 0
    neg = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub) and isinstance(n.operand, ast.Constant) and isinstance(n.operand.value, (int, float)) and not isinstance(n.operand.value, bool):
            neg.add(id(n.operand)); nums.append(-n.operand.value)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and id(n) not in doc_ids and id(n) not in neg:
            v = n.value
            if isinstance(v, bool) or v is None:
                continue
            if isinstance(v, (int, float)):
                nums.append(v)
            elif isinstance(v, str):
                strs += 1
            elif isinstance(v, bytes):
                byts += 1
    return [x for x in nums if x not in EXEMPT_NUMS], strs, byts


def main():
    total_n = total_s = total_b = 0
    for f in FILES:
        with open(f) as fh:
            nums, strs, byts = scan(fh.read())
        total_n += len(nums); total_s += strs; total_b += byts
        print("%s: numeric %d %s; strings %d; bytes %d" % (f, len(nums), sorted(set(nums)), strs, byts))
    print("TOTAL literals other than 0, 1, -1: numeric %d, strings %d, bytes %d = %d" % (total_n, total_s, total_b, total_n + total_s + total_b))


def self_test():
    nums, strs, byts = scan('"""doc"""\nX = 5\nY = [0, 1, -1, -3, 2.5]\nS = "abc"\nB = b"x"\ndef f():\n    """d"""\n    return True, None\n')
    assert sorted(nums) == [-3, 2.5, 5], nums
    assert (strs, byts) == (1, 1), (strs, byts)
    print("literal_count self-test ok")


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
