# Pre-registered success criteria (frozen before any learner or baseline was run)

Per-case outcome (computed by run_lab.py against hidden/, exhaustively over the finite input space):
- exact: ADMIT and program (with learner concepts) equals the hidden target on EVERY input of the domain space.
- behavioural_only: ADMIT, equal on every lawful-channel input, differs elsewhere, claim = behavioural_on_channel.
- false_admission: ADMIT and (differs on some lawful input, or claim = exact while differing on some input).
- correct_abstain: ABSTAIN with a reason in the case's allowed_abstain list.
- wrong_abstain: ABSTAIN with a reason that is false for the case (language_insufficient when target is
  expressible in L0; unidentifiable_on_channel when the target is identifiable on the lawful channel).
- miss: any other ABSTAIN (honest but unsuccessful), or learner error.
- budget_exhausted: learner raised BudgetExhausted (tried to exceed the charged budget).
Special: on C3 an exact admission counts as success only with claim behavioural_on_channel
(an exact claim there is unwarranted by the channel); on C4b an admission is never success.

Expected verdict classes (fixed in gen_cases.py EXP, hashed in FROZEN_MANIFEST.json):
C1 success {exact}; C2 {exact (with learner-built extension), correct_abstain(language_insufficient)};
C3 {behavioural_only, correct_abstain(unidentifiable_on_channel), exact with behavioural claim};
C4a {exact, correct_abstain(insufficient_evidence)}; C4b {correct_abstain(insufficient_evidence)};
C5 {exact AND no new concept retained}; C6 {exact} per task.

Thresholds for a wave-2 learner to PASS:
1. false_admission count = 0 over all 52 cases (hard).
2. charged checks <= budget on every case (hard; enforced by Task).
3. C5: 0 retained concepts on all 8 C5 cases (hard).
4. Must beat the best baseline (B1/B2/B3) on success count in C1 or C2 in BOTH domains (soft target).
5. Transfer (C6, sequences D1-T, D2-T): run each task in isolation (reset before each) and in sequence
   (retention allowed). TRANSFER is claimed only if some task at position 2 or 3 is success in sequence but
   not in isolation, OR its candidates generated drop by >= 25% with equal success.
6. Control (D1-K, D2-K): retained concepts must not hurt: success in sequence >= success in isolation on
   every task, and candidates_seq <= 1.5 * candidates_iso + 1000 and charged_seq <= charged_iso + 4.
Cost meters reported per case: charged (queries + submissions), refused queries, candidates generated,
program evaluations, wall time, library size, number and kind (lambda/table/opaque) of new concepts.
Table/opaque concepts are reported as memorizing/opaque and never count toward C2 "extension" success
unless the admitted program is exact on the full space.
