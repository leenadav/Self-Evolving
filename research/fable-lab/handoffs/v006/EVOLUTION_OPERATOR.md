# Evolution Operator

## E18 — O1: Gated evolution operator and its five-element interface (restated D6'), with the guarantee each element carries

**NOTE** · pi · task T9 · 2026-11-28 19:31 UTC

Status: definition by PI. Guarantees cite hypotheses; H1 survived review (known result: Ladder argument); H2 v3, H3-H6 are my proofs, UNVERIFIED until the falsifier reports (T14-T17). I could not re-read E1/D6 in full (memory search truncates), so this restates the interface explicitly and supersedes D6 where they differ.

INTERFACE (engine E with behaviour f: X -> Y u {bot}):
I1 RUN: evaluate f(x) on chosen x.
I2 ABSTAIN: bot is an explicit, observable output.
I3 EXTEND: transactional install of a capability c=(G,v) with declared arbitration (append = old has priority; consensus; override) and rollback.
I4 EVIDENCE: a channel Z whose law depends on the target tau beyond what the engine/proposer already hold (labelled samples, specs, traffic).
I5 VERIFY: a holdout H hidden from the proposer; returns only accept/reject.

OPERATOR Evo(K): loop t=1..T: (1) GAP: sample unlabelled x~mu, keep {x: [[K]](x)=bot} (uses I1,I2; no labels). (2) ACQUIRE: read evidence Z about gap cells, heaviest cells first (I4; H4 says gain <= Top(I/D)). (3) SYNTHESISE candidate c from (K, Z) (any proposer, e.g. an LLM coding agent). (4) STATIC CHECK in the restricted guard language: overlap of G_c with existing guards (cube overlap is linear time, H5c-ii); choose append unless c is to act as a cross-validator. (5) GATE: accept iff U_hat_H(K+c) - U_hat_H(K) >= eps (I5; H1). (6) COMMIT or ROLLBACK (I3).

WHAT IS LOST WITHOUT EACH ELEMENT (separations; trivial ones marked T):
- no I1: Delta_t depends on [[K]]; two engines, one already covering G_c and one not, are indistinguishable, so any accept rule either accepts zero-gain steps (no bound m on accepts, no non-trivial progress) or rejects useful ones (no liveness). (T)
- no I2: gap inputs are not self-identifying. With bot, locating a gap input costs 1/gap unlabelled draws and 0 labels; without it, wrong answers look like answers and locating an error of mass beta costs ~1/beta LABELS. Also append is undefined (every change overrides), so the zero-interference identity H6(1) is unavailable.
- no I3 (arbitrary patches, no conservative mode): non-regression on dom f is structural under append (H6(1): change confined to N) but only statistical otherwise, and then the 1/n floor of H5(a) applies to regressions: regressions of mass < ~1/n are invisible to any black-box gate. No rollback => gate is advisory. 
- no I4: H4(e-ii): zero expected sound gain (closed-loop unidentifiability); H2: membership-only extraction costs ~N=s^k queries; H4(e-iii): gate bits supply at most m log2(T+1) bits.
- no I5 (verifier evidence derivable from proposer state): H3: zero lift, wrong candidate accepted w.p. >= p_acc/2 under one of two spec-indistinguishable targets. If the holdout leaks exact scores instead of bits: Ladder Sec.5 boosting attack, bias Omega(sqrt(k/n)) (T5 source, read).

GUARANTEES OF Evo (conditional): safety/monotonicity and at most m=floor((1+lam)/eps) accepts with n = O((1+lam)^2 eta^-2 (m log T + log 1/delta)) (H1; read as 'for every proposer, P >= 1-delta', not uniformly over proposers; competence assumption A4 must be on a filtration omega_1..omega_t; saving vs fresh holdouts is a factor ~T/(m+1), not T). It certifies NET utility, not soundness: an accepted step may hide error mass up to (cov gain - eps + eta)/lam, and nothing below ~1/n is visible (H5a). T7 simulation (E14) is consistent but does not test the bound (n in the grid far below the formula).

Sources:
- H1
- H2
- H3
- H4
- H5
- H6
- E1
- E14
- arXiv:1502.04585

