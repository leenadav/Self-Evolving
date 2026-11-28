# Pre-registration: C window sweep (exploratory arm)

Status: registered before any variant run, approved by the PI (2026-11-28). Runs only together with the other variants and only
after the falsifier's third held-out commitment is published. Exploratory: carries no verdict weight and cannot be used to
change a frozen gate.

## Arms
`C-W64`, `C-W128`, `C-W320`, `C-W1000`: variant C with the rule-extent cap `P` (longest offset plus length, and the captured window `W = P`)
set to 64, 128, 320 or 1000 bytes. `C-W320` is the primary variant C of VARIANT_DESIGN.md. Nothing else differs between arms.

## Fixed (not tuned per arm)
- The C gate as frozen at the manifest hash in `clone_patches/C_GATE_FREEZE.sha256` (nulls, theta recomputed per loaded set, the empirical gate on V, partition salt `cgate-v1`).
- The same miner, training and evaluation data, labels, relations table (`relations.json`, sha256 `8cf03b4b…daf0`) and the same held-out commitment for all four arms.
- Windowed literals span at most 256 positions at every W.

## Cost bounds that must hold at every W
Per direction `H_max = 64` prefilter hits, `C_max = 256` confirmations, `X_max = 2^20` primitive evaluations; for D per flow `X_flow = 2^16`;
at most 64 primitives per rule and 4096 rules. Shadow memory per tapped direction is at most `W` bytes on `expmeter`. At each W the adversarial
set is run (zero-run input, a window full of one literal, 4096 rules with 64 primitives each) and the observed work units and retained bytes are reported
against these caps, naming the cap that bound each worst case. A cap that binds is reported as an abstain rate, not hidden. Work units only; no wall-clock gate.

## Measured at each W
Per-protocol held-out coverage with the number of independent captures (single-capture results labelled same-capture generalisation), the unlabelled count
next to the headline, the exact one-sided false-positive upper bound at the achieved unit count, and the worst-case FP treating every unlabelled flow as a
conflict. Collision evidence for rules with atoms beyond byte 24 is labelled empirical only (VARIANT_DESIGN.md section 13, item 3).

## Hypothesis and reading
H-W: held-out coverage is non-decreasing in W, and the extra coverage from W=320 to 1000 is small. Reported all four, never the best W alone. A decrease with W
is itself reported (more atoms to qualify, more nulls beyond position 63 where the pooled model is conservative). No arm is promoted, no W is chosen from the
results, and the sweep does not change a gate. Open items that may change the reading and are with other reviewers: the pooled null beyond position 63 (theorist)
and the router-disjointness check beyond byte 24 (falsifier); no gate change before they rule.
