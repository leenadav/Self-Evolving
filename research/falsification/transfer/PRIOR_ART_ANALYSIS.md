# Prior Art Analysis: Cross-Protocol Knowledge Transfer

Method: independent web searches by the Falsifier, abstract-level reading only. Patents NOT yet searched (gap; next action). Nothing from the Theorist was read.

| Area | Source | Relevance | Overlap with CPKT |
|---|---|---|---|
| Deep transfer for protocol RE | TransRE, FSE 2026 research paper ("Protocol Reverse Engineering via Deep Transfer Learning") | Reuses syntax knowledge from standardized protocols to reverse-engineer proprietary ones; selects source domains by distance | HIGH: same core idea for message formats; not state machines, not compiled detectors |
| Few-shot encrypted traffic | Guarino et al., arXiv 2305.12432 (transfer vs contrastive vs meta-learning); Akbari et al., CNSM 2023; CL-MetaFlow (Electronics 2025); POPNet arXiv 2010.13285; GETA arXiv 2605.31277 | Learns new traffic classes from few samples; pretrained representation then prototypes often beats meta-learning from scratch | HIGH for the sample-efficiency claim; neural, not interpretable/structural |
| Library learning in synthesis | DreamCoder, Ellis et al., arXiv 2006.08381 | Wake-sleep library growth reduces search time and solves more tasks | HIGH for compositional/primitive-accumulation claim; domain is not traffic |
| Format inference tools | Netzob, NEMESYS (WOOT 2018), BinaryInferno (NDSS 2023), DynPre (NDSS 2024) | Field-type detectors are fixed, hand-built priors (ensemble of detectors for lengths, timestamps, etc.) | MEDIUM: these ARE a hand-written primitive library; they define the E3 strong baseline |
| Automata learning for protocols | PISE (NDSS BAR 2023, extended L*); Uijen thesis; LLM state-machine inference arXiv 2405.00393 | State machines from implementations | MEDIUM: no cross-protocol transfer of automata found in my search; absence is weak evidence |
| Spec-driven | AutoSpec arXiv 2511.17977; RAG over RFCs arXiv 2502.15727 | LLM prior knowledge of protocols used explicitly | Relevant to leakage (FX-06) rather than novelty |
| Theory | Zhang et al. negative-transfer survey arXiv 2009.00909; Tripuraneni, Jin, Jordan arXiv 2006.11650; optimal-transport sample complexity arXiv 2605.20545 | Gains need relatedness / task diversity; negative transfer defined as a positive gap | Constrains what can be claimed |

## Assessment
- The generic claim ("prior protocols help learn new ones") is not novel. Narrower candidate novelty: symbolic reusable primitives learned online from traffic, compiled into resource-bounded detectors, with a non-regression gate on a production engine. Not found in what I searched; not proven absent.
- Hand-built field-type detectors in BinaryInferno/NEMESYS are the natural null: any learned primitive library must beat them.

## Gaps / next actions
1. Patent search (Google Patents / USPTO) on "protocol identification" + "machine learning" + "transfer".
2. Read TransRE, DreamCoder cross-domain ablations and a minimax lower-bound transfer paper in full; I only saw abstracts.
3. Search closed-book LLM memorization of RFC formats.
