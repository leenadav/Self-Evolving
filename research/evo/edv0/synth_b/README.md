# SYNTH-B: a predicate learner that writes a detector rule from labelled dev flows

Dev-only, opt-in research tool for the one-week goal (the engine adds a protocol it does not know). It is the
**independent, competing** attempt beside the M1 lane's SYNTH-0. Its author did not read SYNTH-0's design or code, by
design. Python 3.9, standard library only, no LLM, no network. Nothing here runs unless called; no existing code path
changes.

## What it does

1. `learn.py` reads a dev traffic file and keeps only `hex`, `transport` and `label` of each row. Source ids, input ids
   and `family_case` are dropped on load, so the learner never sees a fixture id. For one target label it learns a
   **profile**: a few conjunctions ("rules") of payload predicates.
2. `emit_go.py` turns profiles into Go in a scratch protocol-detector export: one generated file per package plus one
   hook line in `candidates()` (UDP) and one in `Select()` (TCP stream dispatch).
3. `devcheck.py` runs the Go-level dev check on one WHOLE-FAMILY-1 set: it builds BASE, GAP (the set's
   `removal.patch`) and SYNTH (GAP plus the emitted rule) on the pinned Go through the adapter's build jail, replays
   every dev row through all three, and counts recovered family rows, dev false admissions and regressions on every
   other row. It never opens a holdout file.

## The model

Candidate predicates over a payload `d`:

| kind | meaning |
|---|---|
| `minlen` | `len(d) >= n`, the smallest positive length (also the read guard) |
| `byte` | `d[o]` in a set of at most 4 values, `o < 32` |
| `bits` | `d[o] & m == v`: the bits every positive agrees on when the byte itself varies (at least 4 bits) |
| `lenfield` | an unsigned 1/2/4-byte field (BE or LE) equals `len(d) - c`, `0 <= c <= 64` |
| `text` | the payload decodes to printable text under one transform of a small library |
| `json` | the decoded text is one JSON document (RFC 8259 plus NaN/Infinity, our own grammar) |

Learning per transport, per target label:

* **Find-S pool**: every predicate that holds on all positives. A byte set needs no value seen only once
  (Good-Turing unseen mass <= 0.05) and at least 5 positives per value; a length field needs two or more distinct
  positive lengths.
* **Policy** `core` (default): the strong invariants of the pool (length fields, text/JSON, single-valued bytes, the
  read guard), then weak ones (byte sets, bit masks) chosen greedily only while a dev negative still passes. `full`
  takes the whole pool, `minimal` a greedy cover. The default was picked on the dev k-fold below, before any held-out
  number existed.
* **Tolerance**: a dev negative that the whole pool accepts is tolerated only when it carries a verdict label
  (`!malformed`, `!unknown`, ...), and only up to max(2, 15% of the positives). It is then a counted dev false admission.
  Another family's flow is never tolerated. Otherwise the positives are split on a byte value (sequential covering, up
  to 3 rules), and a positive that cannot be covered is reported as uncovered, never forced.

## Supplied knowledge (declared in every profile that uses it)

* Text transforms: identity, XOR with a constant, XOR autokey with a seed. The learner picks the transform and key from
  the positives (identity first). The transform names no protocol.
* Grammar: one JSON document.

Disclosure: the JSON grammar, the autokey transform, the bit masks and the tolerance rule were added **after looking at
the three burned dev families' rows**. The design is therefore tuned on dev set 1. While diagnosing, the author also
printed the source ids of a few dev rows of these public families. The learner code never reads them. This is why the
real test is a family the author has never seen, under the comparison rule below.

## Dev results (WHOLE-FAMILY-1 sets wf-a, wf-b, wf-c; base e5c0f90; report-only, no held-out data)

Python 5-fold, grouped by payload (a byte copy never sits in both train and test), `core` policy. MEMORISE is the
exact-copy baseline; the permuted-label control shuffles labels and learns again.

| set | positives (unique) | P | R | dev FP | MEMORISE R | permuted TP / FP |
|---|---|---|---|---|---|---|
| wf-a | 15 (15) | 0.87 | 0.87 | 2 | 0.00 | 0 / 10 |
| wf-b | 6 (6) | 0.83 | 0.83 | 1 | 0.00 | 0 / 3 |
| wf-c | 10 (6) | 0.27 | 0.30 | 8 | 0.00 | 0 / 3 |

Go-level, in-sample (learned on the whole dev file, so this checks the emitted code, not generalisation):

| set | family rows recovered (BASE / GAP / SYNTH) | dev false admissions | regressions on other rows | go vet / gofmt |
|---|---|---|---|---|
| wf-a | 15 / 0 / 15 | 2 | 1 | ok / ok |
| wf-b | 6 / 0 / 6 | 1 | 0 | ok / ok |
| wf-c | 10 / 0 / 10 | 3 | 2 | ok / ok |

Each regression is one of the tolerated `!unknown` rows, which are also counted as false admissions. Read honestly:
the rule is not regression-free on dev, so it would not pass a 0-regression gate today. wf-c (6 unique positives,
header-level semantics such as body length sums) is beyond this predicate language at this sample size. The permuted
control yields no true positives but some false ones: the tolerance rule lets a broad rule form on noise.

Run outputs (profiles, emitted patches, reports, sha256s): `/mnt/project-files/edv0/synth_b/dev_run_1/`, not in git.

## Comparison with SYNTH-0

The comparison rule (proposed to the PI before any held-out result; it binds only once the PI fixes it): same three
WHOLE-FAMILY-1 gaps, same D0 and dev split. Each attempt is frozen at a commit with its emitted patch per gap
sha-recorded, then evaluated **once** by the CF or the Engineer, never by a builder. Per gap, the patch must apply,
build, vet and leave 0 regressions on other families' frozen answers, otherwise the gap scores 0. Then on held-out
flows: precision and recall. The order is (a) gaps with P >= 0.99 and R >= 0.80, or the prereg bars if stricter;
(b) fewer false admissions; (c) mean F1; (d) smaller rule. Dev numbers never decide.

## Commands

    python3 -B learn.py learn TRAFFIC.jsonl LABEL [--policy core|full|minimal] [--out P.json]
    python3 -B learn.py cv TRAFFIC.jsonl LABEL          # grouped k-fold + MEMORISE + permuted control
    python3 -B emit_go.py apply TREE P.json [...]        # TREE: a scratch export only
    EVO_GOROOT=... python3 -B devcheck.py --set WF_SET_DIR --work NEW_DIR
    python3 -B learn.py --self-test; python3 -B emit_go.py --self-test; python3 -B -m unittest discover -s tests

Out of scope: any held-out evaluation, the gate, protocol-detector itself (only scratch exports are written), and
counted runs.
