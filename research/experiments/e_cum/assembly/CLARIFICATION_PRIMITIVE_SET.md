# Clarification of PREREG_E_CUM §2 (rev 5): primitive set, MF4 ids, chain assembly

Dated 2026-11-30. Written by the theorist (Sonnet 1) on the key holder's proposal. It is a definition of three terms that §2 uses and does not define. It changes none of rev 5's hypotheses, thresholds, arms, stops or readings. It must be committed, and its sha recorded in the freeze manifest, before supply filter 3 is computed.

## 1. Primitive set of a task

The key holder labels each task mechanically with the frozen MF9 labeller (`research/falsification/mf9_label.py`, sha256 d37294a9c9fd882d408fc8e12adf1d61ba0401b00fa71aed2fa194ff9c1f4822, never edited). For a task with engine source E and oracle source O, its **primitive set** P(t) is

- the set of FORMs (MF9's definition: comments removed, whitespace collapsed, integers to N, strings to S) of the lines of the level-deciding hunks (the L3 and L4 hunks) that occur on the deciding side and on no line of the other source, each written as the first 16 hex digits of sha256 of the FORM text; plus
- `op:<class>` for each new operator class (MF9's `new_ops`).

|P(t)| equals the labeller's `productions` for the task. `primset.py` (sha256 2d54c564131945c6a7d99d63b52cea5371d06bde977afdc4744b2da7ef5abdfc) computes P(t) by importing the frozen labeller, and its self-test checks |P(t)| = `productions` on 205 cases. The key holder may export P(t) as hashes, without source lines.

A task with no L3 or L4 hunk has an empty P(t). It shares nothing, so it can only be in cycle 1.

## 2. MF4 ids

A task's MF4 id values are its engine hash, gap id, site id and hidden-set id. Two tasks sharing any one value are one **unit**. A unit enters a cycle whole or not at all. A unit larger than one cycle is dropped.

## 3. "Shares a declared primitive", and assembly

A task **shares a declared primitive** with a set of earlier tasks when P(t) intersects the union of their P sets. Assembly is the fixed greedy rule of `assemble()` in `primset.py`, committed here by hash before any draw:

1. Order everything by sha256 of the task id (never of any content), ascending.
2. Cycle 1 takes whole units in descending order of primitive-sharing degree (the number of other tasks that share at least one primitive), ties by the order above, until it holds exactly 32 tasks.
3. Cycle j > 1 scans the unassigned units in the order above and takes a unit only when every task in it shares a primitive with some task of an EARLIER cycle (never the same cycle), until it holds exactly 32 tasks.
4. The chain ends when fewer than 32 tasks qualify. K = the number of cycles built.

The reading is K ≥ 4 for a testable chain, and "NOT TESTED (supply)" otherwise, as rev 5 already says. The rule is greedy, deterministic and independent of input order (self-test), and it is not claimed to find the largest possible chain. The key holder reports K from this rule and lists the shared primitives by hash, per task.

## 4. Limits stated in advance

- FORM-level sharing is coarse. Two tasks that share a FORM with only different integer values (N) count as sharing it, which is the intended reading of "known form, new value" for L3/L4 text, and it also means sharing can be cheap. This is disclosed; it changes no threshold.
- The rule maximises sharing. Cycle 1 takes the hubs (the tasks with the highest primitive-sharing degree), so the assembled chain is a best-case sharing chain and not a random sample of the pool. H-CUM-1 and H-CUM-2 readings apply only to chains built this way, and make no claim about chains drawn at random from the pool.
- Filter 3's count is a supply count, not a result.
- Hash-only export means the CF audit (point 9b) can check chain-mate leakage from the lists without seeing sources.

## 5. Key holder's attestation (quoted exactly)

"No variant of filter 3 or 4 (primitive sets, MF4 ids, or any chain assembly) has been computed on any sealed pool, including exploratory runs. Only filters 0 to 2 were computed (in-space coverage, MF9 level split, pool checker)."

Files: `primset.py` (sha256 2d54c564…abdfc), `research/falsification/mf9_label.py` (d37294a9…4822, frozen).
