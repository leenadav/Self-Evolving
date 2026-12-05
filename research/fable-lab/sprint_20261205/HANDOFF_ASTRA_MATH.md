# Mathematical handoff for Astra

Experimental only. No EDv0 action is requested. Full statements and proofs: `fable_pi/THEORY.md` (section 10
overrides earlier sections), `opus1_foundations`, `opus6_insufficiency`, `opus11_growth_control`,
`w2d_math_attack/REPORT.txt`. Attacks: `opus4_falsifier/ATTACKS.md`, `w2c_falsifier2/ATTACKS2.txt`.

## The formulation that survived

Setting: a deterministic engine, a finite candidate stream, pass/fail checks, a budget B, and a lawful channel of
experiments.

1. **Counting (T1, T2, T1').** B pass/fail tests form a path-shaped decision tree and reach at most B behaviour
   classes. Over single-candidate targets the sum of log costs equals log2 N! for every order. B observations with
   outcome alphabets k_1..k_B separate at most the product of the k_i. Orders are zero-sum on the quotient;
   observations are [redacted-dk3]
2. **Exhaustion (T13).** A sound, typed admission needs all dev-consistent candidates of the stream, which costs
   the length of the stream in every order. Concepts pay by restriction or by information only.
3. **Typed admission (T6).** Hypotheses that agree on every lawful experiment are inseparable. Admit EXACT_H when
   the version space within family H is one class that no lawful experiment splits; otherwise CLASS_H[S, G] or
   abstain. The claim is relative to H.
4. **Bounded learning (T4).** For unions of at most K schemas with instance sets of size at most r: at most 2Kr
   cheap tests and at most ceil(log2 |C_K|) - 1 expensive searches, tight; a finite bound exists iff the cheap
   budget q is at least max_c |h(c)|; lower bound mKr on product classes. The bound holds under class-typed
   revelation (halving over classes) and fails after one wrong EXACT revelation.
5. **Bounded harm (T5).** Earliest-virtual-deadline dovetailing costs at most min over generators of
   ceil(rank/weight) candidate tests.
6. **Attribution (T9).** Identical transcripts under two single-assumption violations: no a-priori culprit.
   Dovetailing over relaxations finds a verified solution within min floor(rank/weight); the producing relaxation
   is the culprit only when the verified solution is unique.
7. **Limits.** One gap certifies nothing beyond itself (T7). A false family is silent (T8). Certifying
   insufficiency costs 2^(k+1) adaptive queries in the bit model (T11). No deterministic keep-or-evict rule has
   sublinear regret; ski-rental is constant-competitive (T12).

## Falsified during the sprint (do not rebuild on these)

- Bits saved on later tasks as a measure of acquired concepts: a lookup table scores higher. Use unseen instances
  of a generator declared in advance.
- T2 over raw candidates when several are equivalent.
- Greedy least-general generalisation without signatures: 2N mistakes on N pairs, every single-merge rule.
- Completeness of single-assumption relaxations: double faults are never found.
- "A near miss means a bad label": an unreachable correct repair gives the same near miss.
- Self-knockout as verification of a concept; unique survivor as evidence of correctness outside the family.
- Capped-share bound for total work when queries add rounds.

## Open problems, in the order I would attack them

1. **Instrument construction.** Characterise when a new observation channel can be derived from failure evidence
   rather than supplied. Every instrument in this sprint came from a supplied instrumentation grammar. A negative
   result (no engine can construct an instrument outside its instrumentation closure, with a precise meaning of
   closure) would settle what "self-extension" can mean in this setting.
2. **Exact value of the list-halving game.** Closed form of the list-Littlestone dimension for unions of K schemas
   with list size q; halving is not optimal on 43 of 60 random classes.
3. **Class-typed learning with branching.** A cost bound when an admitted class contains several hypotheses and
   later tasks must branch over them.
4. **Merging without signatures.** A confluence condition under which greedy generalisation has a mistake bound;
   finite elasticity gives learnability in the limit only.
5. **Decoders beyond single edits.** For which edit grammars can the consistent set be computed from one probe's
   readings without enumeration? Single edits inside one boolean site: yes, by locality. Two edits: only with
   chained probes in the prototype. Is one probe provably insufficient?
6. **Insufficiency against budget.** [redacted-dk3] any sound procedure can separate "language too small" from "budget
   too small" below the 2^(k+1) bound under structural assumptions weaker than a declared family.
7. **Relaxing the verifier.** What is identifiable when the suspect assumption is the labels or the laws
   themselves.

## What I would ask you to check first

The locality proof of decoder exactness in `w3_instrument/REPORT.txt`; the quotient-halving proof in
`w2d_math_attack/REPORT.txt` section 3; and [redacted-dk3] T13 has a counterexample when the stream itself is generated
adaptively from earlier check outcomes.
