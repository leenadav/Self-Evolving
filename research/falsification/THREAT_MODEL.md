# Threat model for the self-evolving loop

Scope: threats to the *learning loop and its outputs*. The engine's own parser threats are covered in the protocol-detector repo's THREAT-MODEL and are out of scope here.

## Assets
- Existing detection accuracy (no regression).
- Integrity of the detector set deployed to a SWG.
- Reviewer attention (human gate).
- Training data confidentiality (captured traffic may be sensitive; the repo says not to capture external or user traffic).

## Threats

| ID | Threat | Actor | Impact | Mitigation to test |
|---|---|---|---|---|
| T-01 | Training-set poisoning (CE-06) | Remote traffic source | Rule that mislabels or exempts traffic | Minimum support by distinct source, regression gate, quarantine period |
| T-02 | Evasion by drift, padding, split messages | Adversary who knows detectors are learned | Detector bypassed | Held-out mutation set; report evasion rate |
| T-03 | Synthesized rule collides with existing family (CE-03) | Benign | Silent relabelling | Exhaustive disjointness check |
| T-04 | Resource-exhausting synthesized rule (CE-10) | Adversary or accident | CPU/memory DoS in the data path | Hard budget check on adversarial inputs; cap on regex class |
| T-05 | Verifier shares assumptions with generator (F-13) | Process | False assurance | Split validation by source; independent held-out set |
| T-06 | Autonomous acceptance without human review | Process | Unreviewed code in data path | Module is a *proposal*; merge by humans only, in line with the repo's policy |
| T-07 | Privacy: learning on user traffic | Operator | Payload retention | Synthetic or consented traces only; learned artifacts must not embed raw payload literals beyond protocol constants |
| T-08 | LLM-in-the-loop synthesis injection (if used) | Content of traces | Prompt injection through payload text | Treat payload as data; no payload text in prompts without escaping; synthesis target is a restricted DSL |
| T-09 | Hidden test leakage to the engineer | Process | Inflated results | Held-out set kept out of reach; see INDEPENDENT_EVALUATION.md |

## Hard constraints proposed
1. Output is a restricted declarative form, not arbitrary code.
2. Every candidate must pass: byte-identical existing results on frozen corpora, disjointness proof, budget check.
3. Abstention is allowed and rewarded.
4. No auto-merge, no deployment.
