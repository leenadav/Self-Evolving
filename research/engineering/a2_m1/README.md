# A2, M1 side: typed host graph and intent ledger

Author: Engineer thread. Arm A2 of prereg rev 7 (`research/experiments/m1_discovery/PREREG_M1_M2_OUTPUT_AND_SCOPE.md` section 8, `A2_SPEC.md`).
A0 (frozen M1 rev 3, `4d17b18b…`) is imported unchanged and is not modified. A2 has its own `system_id` (`A2`) and its own pipeline hash.

`python3 -I a2.py --interface I --out DIR --arm R-label [--ablate ledger,grammar,precedence,tests] [--placebo P|L]` (Python 3.9, standard library only).
`python3 -B a2.py --self-test` runs the 9 tests.

**Scope: not engine-agnostic.** `go_lift.py` encodes the conventions of the D0 host: callee names ending in `Unsupported`, `Malformed`, `Budget` or `Ambiguous` that carry a reason argument, a package variable named `…noDispatch…`, and a catalog flag named `requires_hint` beside a `family` key. A2 results hold for hosts that follow those conventions; a host that does not gives an empty ledger (every cluster undeclared, so A2 equals A0), which is the safe failure but no evidence for or against the arm.

`SYSTEM.json` is the system declaration for the harness: `system_id` A2, `program_include` `["*.py","LOCK.txt"]` (the files the pipeline hash covers; `tests/` stays out of the jail).

## Components (labelled core or Go adapter)

| file | label | what |
|---|---|---|
| `go_lift.py` | **Go adapter** | Go lexer, function and block extraction, path enumeration per outcome, catalog, docs and tests. The only file that knows Go syntax. It knows one naming convention: a call whose callee ends in `Unsupported`, `Malformed`, `Budget` or `Ambiguous` and carries an argument emits that outcome class; a package variable named `…noDispatch…` holds the no-dispatch reasons. |
| `host_graph.py` | core | node and edge containers, JSON form (`a2-host-graph/1`), the A2-P and A2-L transforms |
| `ledger.py` | core | stage 1b: terminal outcome of a cluster, declarations naming it, tag, consistency findings |
| `a2.py` | core | the pipeline: A0's stages, then the graph and the ledger; writes `m1-report/2` |
| `a2_common.py` | core | constants, the A2 pipeline hash, the placebo seeds |

No component names a family, port, constant or site. A target-free check (`tests/test_a2.py`) scans the code for target names.

## What it does

1. Lifts `target_source` (static only; every file read is in `provenance_read.jsonl`) into the typed host graph: Field (offset, width, endianness or `dynamic`), Predicate (Const, Range, LenRel, Checksum, Echo), Validator, Probe (precedence position in the early-exit chain), Outcome (class, reason literal or format, site), Declaration (code, catalog or doc, with site), Example (test literals), edges checks, shadows, emits, declares, exemplifies. Written to `artifacts/host_graph.json` (kind `host_graph`, sha256 in the report). For the M2 side (integration engineer's request): Validator, Probe and Outcome carry `function_span` and `stmt_span` (`[first line, last line]`, the statement or if-block the predicate or emit sits on); Relation has `fields`, `predicates` and, for tier `correlated`, `state` (`present` or `absent`, one per function that emits an outcome, from a static test: pointer receiver or a write through a selector; `basis` says so); a dynamic Field may carry `bounds_from` (field ids of the locals that offset it); Outcome has `family` only where its file path names a catalog family, else null.
2. Runs the A0 stages (extract, discover, localise) on the same inputs and references.
3. Ledger: for each cluster, the modal projection is matched to Outcome reasons (literal or format pattern; the longest literal wins). Candidate sites are narrowed by the grammar (predicates over the decisive byte offsets) and by precedence (first in the chain). Then the tag:
   - **declared_limit**: all remaining candidate sites are typed `Unsupported` refusals, each with its code declaration; or a no-dispatch outcome whose cluster the reference labels name as a family that the catalog flags `requires_hint` for at least 0.8 of its inputs (R-label arms only; under R-none this path cannot fire, because the system cannot try hints).
   - **declared_scope**: a no-dispatch reason that a doc line (ledger) or a test literal (tests) names.
   - **undeclared**: everything else. **Malformed, Budget and Ambiguous are never tagged declared.** A cluster with no matching reason is undeclared.
4. Report: `m1-report/2`, gaps ranked undeclared first (A0's order), then declared ones, tagged; `declaration` has `tag`, `outcome_class`, `declaration_sites` (`relpath:line`, at most 8). `artifacts/ledger_findings.json` lists declaration-against-behaviour mismatches (a reason with two classes; an unsupported site with no declaration). Over-declaration is invisible to it (M08).

## Switches

- `--ablate`: `ledger` (no tags, no catalog or docs), `grammar` (no Field or Predicate or Probe nodes), `precedence` (no precedence numbers or shadows), `tests` (no test files, no Example). The 16 cells are all subsets; `tests/test_a2.py` runs all 16.
- `--placebo P`: field names and predicate kinds permuted within each family (the directory), same size. `--placebo L`: each code declaration reattached to a different outcome site and the catalog flags permuted among families. Seeds: `sha256(committed nonce | kind | the tree's sorted file list)`; the nonce is in `a2_common.py`, so the pipeline hash commits both seeds. In M1 the grammar only narrows ties and feeds the findings, so A2-P is mostly a switch for the M2 side that consumes the graph.

## Checks run (development only)

- 9 tests on a toy host (Go source text, catalog, docs, an executor): lifted outcomes, tag per cluster (declared limit, never-excused malformed, documented scope, hint path, undeclared gap), only undeclared ranks first, ledger off equals A0's order, A2-L moves a declaration, A2-P keeps the size, the 16-cell lattice, determinism, and an M3 development task where A2 equals A0 exactly (a host with no declared limits).
- The lifter was run read-only on the unmodified host tree to check the adapter against the frozen declared-set files, not tuned on them: 209 of the frozen 209 `Unsupported` sites match exactly (file and line), 88 catalog families with 9 `requires_hint` flags, 2 no-dispatch reasons. No knockout was read.

## Limits, said plainly

- Terminal outcomes are found by matching the projection's reason text to literals in the source. A host whose output has no reason text gives no match, so the cluster is undeclared (no excuse, no recall loss).
- A knockout that makes an input land on a declared `Unsupported` site is excused by A2; the scorer's E0 test anchors on the pre-knockout tree and counts that as a loss of recall, which is what H-A2-1 measures.
- Static only: no dynamic pass. Echo and Checksum predicates are classified from syntax and names, not from semantics.
- The A0 abstention rule decides which clusters exist; A2 cannot tag what A0 does not surface.
- **Switch dispatch (rev 2).** The lifter turns each `case` clause of a value switch into one Const predicate over the tag's fields and the clause's literals, and each clause of a tagless switch into the conditions of its expressions; clauses at function depth are Probes in order; `default` carries no predicate; type switches (`x.(type)`) are skipped. On the unmodified host tree this adds 459 predicates (Const 1934 to 2278, Range 1345 to 1436, LenRel 1146 to 1168, Echo 10 to 12) and 24 Field nodes; the 209 `Unsupported` sites still match exactly. Not modelled: `fallthrough`, case values that are not literals or plain names (calls, expressions in a value switch are kept as text only), switches on a computed tag with no byte read, and the order effect of a `default` placed before other cases. Rev 1 (`52acf900…`) did not lift switches; the M2 side's finding of this was made on the compiled Go toy of `m2_pipeline/tests`.

## Known issues (documented, not fixed; `703c685b…` stays frozen)
- **`python3 -I a2.py` fails to start**: `-I` leaves the script's directory off `sys.path`, so `import a2_common` (line 6 of `a2.py`) raises `ModuleNotFoundError`, although `SYSTEM.json` declares `python3 -I a2.py` as the entry. Reproduce with `python3 -I -B a2.py --self-test`. `m1_pipeline/m1.py` avoids it by inserting its own directory first. Found by the integration engineer; the decisive-run driver starts `a2.py` through `runpy` with the jailed copy's directory first on `sys.path`, so no frozen file is touched. The fix is one line (insert the script's directory at `sys.path[0]` before the import); it changes `a2.py` and so the hash, and is on the post-decisive backlog as a hashed change with a delta audit.
- **No-op conditional in the `default` branch of the switch lift** (`go_lift.py`): the `default` clause computes `j` with a conditional whose two arms are equal. Harmless; found by the contract falsifier in delta audit part 1.
- **Unchecked index at the end of a body** (`go_lift.py`): `toks[i + 1]` is read for `default` without a bound check when `default` is the last token of a function body. A malformed or truncated file could raise `IndexError`. Found by the contract falsifier in delta audit part 1.
Both audit nits were non-blocking, and neither is fixed because a fix changes the hash.
