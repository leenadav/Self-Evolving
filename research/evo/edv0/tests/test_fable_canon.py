import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(os.path.dirname(HERE), "learners", "fable", "server.py")
PROG = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("fable_server", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
atoms = (('t.bigram', ('id', 0), (b' =<>', 39, -1), frozenset({'a ', '=Ā', '?>', '>ă', 'Ā ', 'Ā>', 'a=', '?a', 'Ă<', ' a', ':a', 'Ā?', 'a:', '<a', '<?', '><'})),
         ('e', 0, frozenset({62})), ('tr', 'tcp'), ('x', frozenset(), [frozenset({'b', 'a', 'c'})], {'k': frozenset({'q', 'r', 's'}), 'j': 1}))
print(repr(atoms)); print(m.canon(atoms))
"""


def run(seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    out = subprocess.run([sys.executable, "-c", PROG, SERVER], env=env, stdout=subprocess.PIPE, universal_newlines=True, check=True).stdout.splitlines()
    return out[0], out[1]


class Canon(unittest.TestCase):
    def test_rule_text_does_not_depend_on_the_hash_seed(self):
        runs = [run(s) for s in (1, 2, 3, 4, 5)]
        self.assertGreater(len(set(r for r, _ in runs)), 1, "the plain repr must differ between seeds, else this test checks nothing")
        self.assertEqual(len(set(c for _, c in runs)), 1)
        self.assertIn("frozenset()", runs[0][1]); self.assertIn("(b' =<>', 39, -1)", runs[0][1]); self.assertIn("('tr', 'tcp')", runs[0][1]); self.assertIn("{'j': 1, 'k': frozenset({'q', 'r', 's'})}", runs[0][1])


if __name__ == "__main__":
    unittest.main()
