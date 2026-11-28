# Post-hoc gap localiser: OUTSIDE THE EXPERIMENT (PI D-059)

**Status:** post-hoc. These files are not part of any K bundle, and no learner arm may receive them. That covers K, 0 and P, in cycles 2 and 3.

The contract falsifier's deviation ruling (#100) and PI D-059 put the tool outside the experiment, because it was built after cycle 1 by the Engineer rather than by an arm's proposer. For cycle 3, K1 counts only if arm K's own proposer produces it during cycle 2.

**Consequence for the Engineer.** The Engineer has read this localisation, including its results for the cycle-2 and cycle-3 candidate families. The Engineer therefore does not run or steer any learner arm. The arms run through the harness in fresh sessions, with only the declared bundle.

## What is here

**`gap_localiser.py`.** It uses two inputs: a rebuild of 352b00c (sha256 `d832e16c…`, not the verifier's pinned D0) and the `sealed:false` rows of lab manifests 1 to 6, 8 and 8b. That is 3,658 sessions; manifest 7 is refused by name.
- It runs D0 on every session twice, once unhinted and once with the family's hint.
- It sorts each family's gap into **dispatch** (fails unhinted, passes with the hint) or **parser/profile** (still fails with the hint).
- It ranks failure sites by the D0 reason and the source line that emits it.
- It never reads sealed, custody, held-out, handoff, baseline or annotation paths, nor the falsifier's recorder.
- Python 3.9, stdlib only, with a `--self-test`.

**`k1_localisation_d0_slearn.json`** is the tool's single run, which took 121 s.

The results can be used for verification only: the falsifier may compare them with their independent recorder. They must not be used for any arm.
