#!/usr/bin/env python3
"""Run the frozen M1 pipeline unchanged except for one function: the labels reference is read in the target's own vocabulary.

M1's discover.vocabulary_map maps each reference value to the target's MODAL projection for it, because a reference may speak another
vocabulary. This adapter writes its labels in the projection's own form (supplied knowledge, families.py), so the map is the identity.
Without this, a gap that flips half or more of a family's inputs is inverted: the knocked-out answer becomes the "expected" one and the
correct inputs are reported as the gap (seen on the development knockout ko-lifx, 19 of 37 inputs flipped, 30 Nov). No M1 file is edited;
the report's pipeline_sha256 is M1's own, and the adapter records `m1_vocabulary: exact` beside it.

    python3 -B m1_exact.py PATH/TO/m1.py --interface ... (the rest as m1.py)"""
import os
import runpy
import sys

m1_path = os.path.abspath(sys.argv[1])
sys.argv = [m1_path] + sys.argv[2:]
sys.path.insert(0, os.path.dirname(m1_path))
import discover  # noqa: E402  (M1's own module)


def exact_vocabulary(proj, ref, abst_vals=frozenset()):
    return dict((rv, rv) for rv in set(ref.values()))


discover.vocabulary_map = exact_vocabulary
runpy.run_path(m1_path, run_name="__main__")
