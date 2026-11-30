# Cumulative-knowledge view of the library-line operators (theorist, 30 Nov)

Request (PI, 13:25Z): map each operator to the learning levels and to rev 6's declared shared primitives, say what a T chain can reuse across cycles, and name one test of "knowledge from cycle n is used in cycle n+1" that needs no new sealed data. Levels: I use L1 to L4 as defined in `HOST_KNOWLEDGE_EXTRACTION.md` §3 (new value, new instance of a known relation, new composition, new relation type). I do not have the plan's fifth level written in the repository, so I say nothing about it here; if it is a change of representation, none of these operators touches it.

## 1. Operator by operator
| Operator | What is learned (K) | Level | Where it lives | Shared primitive in rev 6 terms | Reusable across cycles? |
|---|---|---|---|---|---|
| Library (rev 2.1, B frequency order) | A set of donor skeletons from earlier fixes, ordered by how often they fixed things | L2 (a skeleton from another rule); L3 only if the library holds a composition | Persistent, outside any one engine | Yes. A skeleton is a FORM in P(t); a library entry is a primitive that a later fix shares | **Yes, the clearest case.** It is the only operator whose state is built to carry over |
| Replace-atom (A) | A rule: swap one atom of a donor for the host's | L2 and L3 (a composition of known pieces) | Operator code plus the library it draws from | Uses shared primitives; does not create new ones | Yes through the library it reads; the rule itself is fixed |
| Label decomposition (C) | Which part of a fix (form vs constant vs field) was borrowed, so only that part is replaced | Mostly L2; makes L3 searchable | Per-task labels | The label separates FORM (a shared primitive) from constants (per-task) | Partly: the decomposition is reusable; per-task labels are not |
| Contrastive tightening (C, 10b) | Near-miss negatives that sharpen a new atom | L1 (it narrows a value or mask) | Per-task | None: it uses a task's own negatives | No (task-local) |
| Host refit (D3) | A new constant or mask for the host's own skeleton | L1 and L2 (host-internal) | Per-site | A host FORM is shared only if a later task's host uses the same skeleton | Only through the refitted atom if it is added to the library |
| Guarded refit (E3) | The same, admitted only if the guard passes | L1 and L2 | Same | Same, with fewer wrong atoms entering the library | Same, and its main value across cycles is that fewer wrong refits get stored |

Reading: of the four, only the library accumulates across cycles by design. The refit operators produce atoms that are cycle-local unless something writes them into the library. That write is not specified in any prereg yet, and it is exactly the step at which a wrong refit (E's wrong-refit rate) turns from a local error into a corrupted shared primitive that later cycles inherit. So Amendment E's guard matters more for a T chain than for a single pool.

## 2. What a rev 6 T chain could reuse
- **FORMs shared on the fix side** (rev 6 §2): the library entries, directly. The chain's declared sharing is the same relation the library exploits.
- **Admitted refit atoms** (E3 only, never E2), if a promotion rule copies them to the library: a candidate shared primitive for later cycles. The guard would be a precondition of promotion.
- **Frequency counts** of the B ordering: they update with each cycle and are the cheapest cumulative state (one integer per entry).
- **Not reusable:** constants, masks and offsets of one site, and the contrast sets C, which are task-local.

## 3. One test of "cycle n knowledge is used in cycle n+1", no new sealed data
**Carry-over test on development tasks.** Take the development tasks I already have (the demo set from D1 and E1, used only for development and never as evidence). Order them into two cycles by a fixed rule written before running (first half by task id, second half the rest). Arms for cycle 2:
- **Carry:** library = base ∪ atoms that E3 admitted and that covered a cycle 1 task (promotion rule fixed beforehand, no tuning).
- **Base:** library = base only.
- **Placebo:** library = base ∪ the same number of atoms admitted by E4 on cycle 1, or atoms drawn from a label-shuffled cycle 1.
Statistic: the number of cycle 2 tasks covered whose covering atom is a promoted atom ("use"), and the difference in cycle 2 covers, Carry minus Base, with Placebo as the reference. Passes only if Carry has at least 2 uses that Placebo lacks and Carry covers at least as many as Base; fails if Carry wrongly covers more than Base on the cycle 2 holdout (a promoted wrong atom shows as a new false cover). It reports a count, not a rate, since n is a few dozen.

Limits I state now: the dev set is small and was used to tune CMIN and RATE, so this is a mechanism check (can promoted knowledge be used and does a wrong one hurt) and not evidence of improvement. The honest evidence test is the rev 6 chain itself. A cheap variant on already-released pools 5 to 8 would need the key holder to re-run with a carry library; those pools are spent as confirmatory data, so such a run is exploratory and must be labelled so.

## 4. What I do not know
Whether the promotion rule should be "covered a task" or "covered a task and passed the holdout"; I propose the second, but the first is what the demo can measure. And whether rev 6's mismatched-fix gate (≥0.25 bit) already tests the carry-over claim at the primitive level: it tests that sharing is real, not that the operator uses it. That gap is what §3 targets.
