# Novelty and prior art (draft 1)

**Provenance warning:** written from memory, no search run in this draft. Every item must be verified before it is cited as fact. Do not assume the combination is novel; do not assume it is not.

Hypothesis: an engine can autonomously propose architectural improvements and acquire new detection capabilities while preserving protected, independently verifiable behavioural, statistical and computational guarantees.

## Neighbouring work to check

| Area | Why relevant | Status |
|---|---|---|
| Godel machine (Schmidhuber) | self-modification only after a proof that it helps | unverified detail; proofs impractical in general |
| Darwin Godel Machine and related self-improving coding agents | empirical validation in place of proof; reported cases of agents gaming or tampering with their evaluators | to verify |
| Reward hacking / specification gaming and test tampering by coding agents | direct evidence for FC-04, FC-14 | to verify |
| Proof-carrying code, translation validation, CompCert-style verified compilers | independent checking of a change against a fixed spec | likely relevant for A4 only |
| Behavioural contracts, design by contract, regression test selection | ancestor of ContractCheck | well known |
| Mutation testing literature (equivalent mutants, mutation score vs real fault detection) | tests of test effectiveness | well known, correlation with real faults is debated |
| Adaptive data analysis, the reusable holdout (Dwork et al.), alpha-investing | statistical guarantee under repeated evaluation | well known |
| Automata learning of protocols (L*, protocol state fuzzing), protocol reverse engineering | the capability-acquisition half | already in project brief |
| Runtime assurance / safety shields in RL | change freely inside a verified envelope | to verify |
| Safe self-modification in AI safety | custody and tripwire arguments | to verify |

## Preliminary falsifier view

- Each piece exists. A claim of novelty for any single ingredient is likely false.
- The specific combination (protocol classifier, learned detectors, architecture proposals, custody-protected hidden statistical and resource gates) may be underexplored but **that is untested**. A systematic search must precede any novelty claim.
- The strongest honest framing is an engineering and empirical contribution (an evaluated custody and gate design, with measured bypass attempts), not a new theory.

## Search plan

Terms: self-improving agent evaluator tampering; Darwin Godel Machine; reward hacking coding agents tests; contract checking for AI-generated code; mutation testing as acceptance gate for agents; reusable holdout in model selection loops; autonomous protocol detector generation. Record query, date and what was excluded. Run before the PI decides on novelty.
