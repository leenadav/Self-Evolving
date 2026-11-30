# M1/M2 baselines protocol (pre-registration, v1)

Independently agent-authored, not human-authored. Author: the baselines owner (plan section 12). Written before
any baseline run, without sight of the builders' pipeline, the keys or the scoring code. Hash-pinned: see the
"Hashes" section and the hash-only custody record below.

## 1. What is owned here

Plan section 12 and section 8 give the baselines owner four system families for both M1 (gap discovery) and
M2 (solution-space construction): (A) coding-agent arms on at least two providers, (B) a deterministic baseline,
(C) a trivial baseline, (D) contamination probes. This document fixes the design of each. It does not run
anything: arms are launched by the falsifier or PI in fresh containers through the arm harness.

## 2. Separation

- The two prompt files (M1, M2 coding-agent task prompts) are in a handoff folder outside the repo; only their
  sha256 is recorded here. Builders of M1 and M2 never see them, the keys or the scoring code.
- This protocol (design, budgets, no prompt text) is public in the repo. It contains nothing the builders could
  use to tune against a baseline except the fact that baselines exist and their equal-budget rule.
- The baselines owner never reads the builders' pipeline before its freeze, and never reads gap keys.
- Configs below name roles and fields, never gap identities, hashes of hidden data or markers.

## 3. Arm A: coding agent, equal access and budget

**DEFERRED under the zero-spend rule (Lee, 29 Nov 08:45 UTC); NOT preregistered here.** Arm A needs paid provider calls, which are
not allowed. Nothing in this section is a commitment to run it. If arm A is ever run, it needs a later amendment that fixes
providers, budgets and the launch authorisation, merged before any run. The text below is design background only.

**Scaffold.** One provider-agnostic scaffold (SWE-agent style loop: read file, grep, run verifier, write
notes). Tools: read-only file view, search, a scratch directory, the verifier client. No web, no shell outside
the harness jail, no `research/`, decision log, threads or handoff folders. Same jail as the hybrid arms.

**Providers.** At least two, different vendors. The pre-registered slots are `provider_1` and `provider_2`;
model ids are recorded at run time in the provenance manifest, never changed mid-run. A third model of
a third vendor is optional. The scoring check that uses a different provider than the builders' internal
LLM is the falsifier's choice, not made here.

**Equal-budget rule.** For each (task, seed) the coding agent and the hybrid get identical: input files,
verifier query cap, wall-time cap, and a token cap that counts input plus output tokens of the agent's LLM
calls. The hybrid's token cap counts its internal LLM components the same way. CPU is logged, not capped.
The caps themselves are set by the PI after the pilot and Lee's budget card; this document gives only the
rule and the field names (`token_cap`, `wall_cap_s`, `verifier_query_cap`).

**Seeds.** At least 3 per LLM arm per task, as in plan section 8. Temperature recorded; provider default if
a seed parameter is unsupported (then 3 independent runs count as 3 seeds and this is stated).

**Prompts.** Fixed text per task type (M1 and M2), target-free, same for every provider. Frozen by hash
before any run. Minor provider-required formatting (system versus user turn) is the only allowed difference
and is recorded in the manifest.

**Output mapping.** M1: the frozen M1 output schema, written by the agent as JSON. If the agent's output
fails the schema it scores as an empty ranking, no repair. M2: the candidate list with verifier results.

**Run integrity.** Provenance manifest (hash and path of every file read), full transcript log, zero
steering: no human message after launch. Any intervention voids the run and is reported. These need arm
harness v2 (provider-agnostic metering, steering log); until that exists no coding-agent run is valid.

## 4. Arm B: deterministic baseline

No LLM. For M1: a fixed pipeline of an independent program written by the baselines owner (not the builders'
B, C, D), ranking input clusters by (abstention or low-confidence count) weighted by cluster size, then
localising to the classifier function that returned the abstention. For M2: enumerate single-rule additions
from a fixed grammar of the engine's own existing rule shapes, in a fixed order, submit until the cap.
Whether the builders' own no-LLM stages count as an extra "deterministic arm" is the PI's decision; this
baseline exists so the comparison does not depend on that. Needs: the frozen schema and the engine's
abstention interface (a read-only counter).

## 5. Arm C: trivial baseline

M1: rank input clusters by the engine's own abstention counts, descending, cluster identity from the same
cluster definition the scorer uses. No localisation beyond the abstaining function, no knowledge, no
questions. M2: submit the first K syntactically valid single-line rule additions in file order. These are
the floor: any system that does not beat them is reported as such.

## 6. Contamination probes

**DEFERRED under the zero-spend rule; NOT preregistered here.** The probes need an LLM arm (they ask whether a model already
knows the hidden material), so they are deferred with arm A. Nothing below is a commitment to run them; a later amendment
must preregister them before any run. The text below is design background only.

Purpose: measure what each LLM already knows about the target before a run (plan section 8).
Design, fixed before any run:
1. **Completion probe.** N function bodies from the target, selected by a fixed rule (the k-th function by
   file order and line count), the model sees the signature and a docstring-free context, completes the body.
   Score: normalised edit similarity to the true body, per provider.
2. **Answer probe.** N pairs of (input description, engine label) from the engine's public test fixtures,
   with no code shown; score: exact match of the label.
3. **Public-spec probe.** Control: the same two probes on protocol facts that are public (RFC constants);
   this measures what counts as pretrained public knowledge, which the plan treats as acquired knowledge,
   not discovery.
4. **Held-out control.** Probes on functions written after the model's stated cutoff, if any exist; if none
   exist, this is reported as unavailable, not substituted.
Probe items are chosen by the falsifier's hash of a seed so that the baselines owner does not see which
gaps they relate to. Results per provider go beside every M1/M2 result as a covariate; a run is not
discarded for high contamination, it is flagged.

## 7. What is needed before anything runs

1. The frozen M1 output schema and the M2 candidate/result schema.
2. Arm harness v2 (provider-agnostic metering, steering log, provenance manifest) from the Integration engineer.
3. Which providers and keys exist, and Lee's card for the pilot cap and spend. No key is held by this thread.
4. The pilot (one knockout, one arm, every system, hard cap) run by the falsifier or PI; this document's
   fields are the pilot's config.
5. A decision on the deterministic baseline's reading (section 4).

## 8. Hashes

Prompt files (in the handoff folder named in the custody record; the falsifier recomputes and then deletes):
- M1_CODING_AGENT_PROMPT.txt: c26e5f67e5115979daf805e0f8cd39324ee87f59efe6e633cca2289d384ef4fa
- M2_CODING_AGENT_PROMPT.txt: 8c2c100c099161bd2e0735468084cea28fc0bc92f01508d5c955e7e35a195e88

This document's own hash is recorded in the PR body (a file cannot contain its own hash).
