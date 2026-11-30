# M14. How many labelled probes a host-typed refit needs (math lane, 30 Nov 2026)

Status: [T] derivations with known tools (union bound, coupon collector, Good–Turing), and one demo test whose
prereg is `rnd/two_edit/PREREG_HOST_REFIT_EXT.md`. Prior art: every tool here is textbook; the contribution is only
the mapping from refit types to identification requirements. Literature cited from memory: Good (1953) for unseen
mass; the coupon collector; Valiant-style union bounds over a finite hypothesis class.

## 1. Setting

A stage changes a rule so that its positives (training probes labelled L) fail one **blocking atom** of the host's
rule for L. A *host-typed refit* keeps the atom's form and fits one parameter θ from the n labelled positives.
It is accepted only if it is **unique** (abstention otherwise) and **clean** (no new training error). Two errors
matter:

- **Spurious identification (E1):** a wrong θ that agrees with all n positives by chance. The holdout then fails on
  the true distribution.
- **Under-coverage (E2):** a θ that fits the training positives but not unseen positives (too narrow).

Let m be the number of candidate θ the refit scans. By the union bound, P(E1) ≤ m · p₁ⁿ, where p₁ is the chance that a
wrong θ agrees with one random positive. So n ≥ log(m/δ) / log(1/p₁) suffices for P(E1) ≤ δ. That is the
Occam/union bound for a finite class.

## 2. The four refit types

| Refit (host form kept) | θ | m | p₁ (wrong θ fits one probe) | n for P(E1) ≤ δ | Main risk |
|---|---|---|---|---|---|
| Constant (`A == v`, `A in V`, \|V\| ≤ 3) | v or V | 1 (read off) | — | 1 (E1 impossible) | E2: unseen values; needs E2 bound below |
| **Mask** (`D & (2^k−1) == r`) | k, r | ≤ 16 widths | 2^(−k) per probe beyond the first | 1 + log₂(16/δ)/k; k ≥ 4, δ = 0.01: **n ≥ 4** | E2 if k is overestimated: P ≈ (1−q)ⁿ, q = share of positives with the lowest flag bit set |
| **Offset shift** (`_uX(m, o') == c`) | o' | 31 | P(field at o' equals c) ≈ 2^(−H), H = entropy of the byte at o' | log₂(31/δ)/H; H = 8: **n ≥ 2**; H = 2: n ≥ 6 | E1 at low-entropy offsets (padding, flags) |
| **Enum extension** (`A in S`) | S | 1 (read off) | — | coupon collector: to see all e values with prob ≥ 1−δ, n ≈ e·ln(e/δ); e = 8, δ = 0.05: **n ≈ 41** | E2: unseen mass, estimated by Good–Turing N₁/n |

Two consequences:

1. **Masks and offset shifts identify quickly; enum extensions do not.** A mask carries k bits per probe and an offset
   shift up to 8; both need a handful of positives. An enum extension carries no per-probe evidence against a
   wrong S. Its only risk is missing values, and that needs tens of probes per label. On the demo a label has about 10
   to 25 positives, so enum extension should usually abstain under a Good–Turing guard.
2. **The mask's own risk is in the other direction.** A wrong, too-wide k is not ruled out by agreement. It is ruled
   out only when some positive has the lowest flag bit set. With flag patterns of b bits, uniformly used, q = 1/2 and
   P(k too wide) ≈ 2^(−n_f), where n_f is the number of positives with a nonzero flag. n_f ≥ 7 gives ≤ 0.01.

## 3. Predictions tested on the demo pool (prereg PREREG_HOST_REFIT_EXT.md)

- Offset shift: wherever it is accepted (unique o'), it generalises. A shift to a high-entropy offset needs only 2
  positives, so unique-and-wrong should be rare.
- Enum extension: the Good–Turing guard (N₁/n ≤ 0.05) should block it on most demo labels, since n ≈ 10 to 25 and
  e ≥ 4.
- Mask: the 4 demo mask covers have k of 12 to 14 and 15 to 23 positives per label, far above the n ≥ 4 bound. That is consistent with their holdout 4/4.

## 4. What it would mean for M2

A space constructor can rank host-typed refits by **bits of evidence per probe** (log₂(1/p₁)) and refuse a refit
whose label has fewer positives than its row requires. That is a principled abstention rule, not a tuned threshold.
It explains why the equality and mask refits generalise and the tightest ranges do not (H-M-20). A range has
p₁ close to 1 near its edges, so it carries almost no evidence per probe.

## 5. Correction after the demo test (RESULTS_HOST_REFIT_EXT.md)

P3 and P4 missed. The one offset shift the refit accepted (`_u8(m, 15) & 15 == 10`, 17 of 17 positives) fails the
holdout. The nibble is a near-constant of the protocol's framing: it holds on 20 of 36 other-label messages too.
§1 assumed that a wrong θ agrees with each positive independently, with probability p₁ set by the field's width.
For framing constants that is false: agreement is shared across the whole protocol. **p₁ must be estimated
contrastively**, as the rate at which the refit atom holds on same-protocol messages *not* labelled L, and a refit
is admissible only when that rate is small. Under this estimate the failed shift has p₁ ≈ 0.56 and the union bound
asks for n ≥ log₂(31/δ)/0.84 ≈ 14 positives *and* a low contrastive rate, which it does not have. The mask refits
pass this test (a length-field mask is never satisfied by chance on other labels' lengths at k ≥ 12). The enum and
constant rows are unchanged. **The general rule:** a host-typed refit is evidence only to the extent that it
excludes. Agreement with positives alone is not enough, whatever the parameter count.

## 6. The contrast set, measured (RESULTS_HOST_REFIT_GUARD.md)

Take the near-miss set C: the training probes of other labels that pass every other atom of the rule. Every one of
the 11 correct demo refits was tested against 4 to 16 near-misses and accepted none of them. The wrong offset shift
had |C| = 0: nothing to exclude, so no evidence. The admissibility rule that follows is **|C| ≥ c₀ and an
acceptance rate on C of at most ε**. Under it, the union bound of §1 holds with p₁ ≤ ε for the near-miss
distribution. It is stated here as a hypothesis for a fresh pool, with c₀ = 4 and ε = 1/16. Those are post hoc on
the demo, and the prereg of the guard run used |C| = 0 as admissible, which was wrong.
