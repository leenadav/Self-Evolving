# Tier S in the M3 generator: build plan (Engineer, 30 Nov; PROPOSAL, nothing frozen)

Scope (PI go 18:37Z, CF: inside rev 6.1, no card): two new shape keys, gated so the legacy path stays byte-identical (`legacy_hash_check.py` must pass against the pre-change tree).

## Keys and the guard
- Key 13 = parity over k = 2 fields, key 14 = parity over k = 3 fields. The key denotes ONLY k (no atom label, family name or task width). Guard: `{"key": 13|14, "fields": [..], "c": 0|1}`, rendered `((a ^ b [^ c]) & 1) == c` over bit 0 of the named parsed fields (candidates: v, f, n, body[0]).
- The shown engine carries the flipped c (it rejects inputs the true engine accepts), so the symptom exists; Y = the true engine's accept (the task's label).
- Exact flatness: for the parity kind, D draws bit 0 of each parity field uniform and independent BY CONSTRUCTION (the sampler sets those bits itself after the other constraints), tests check the marginals and pair frequencies exactly on the enumerated sampler states, and a tier S kind carries no key 4, 7 or 10 guard on a parity field.

## Candidate space
- Templates `s13.add-parity-clause` / `s14.add-parity-clause`: slots site, vrule (the value rule that proposes c), off. `off` selects the field combination from a declared list (k = 2: 6 pairs of {v, f, n, b0}; k = 3: 4 triples); the true combination sits at a per-task random index of that list, not at offset 0, so the fields are part of what is searched.
- Value rules for the binary c: the planted recipe's rule proposes the true c, the other five propose 1 - c, so the degeneracy check holds by construction.
- The new kind is applied by `apply_edit` in the same way for every arm (CF condition a); chains A/B stay on 4eca6f2a, the harness change is a new commit.

## Reported before the freeze (CF conditions b, c, d)
1. Number of distinct shape keys (2) and the SHUFFLED_S degeneracy check on the public dev run (joints equal in more than 25% of cycles = ineligible).
2. I(key; (vrule, off)) computed exactly by script, reported with the dev run.
3. A registered traffic-leak check for the parity gap kind with a planted-leak control (B-V11T cannot read a parity clause): the baseline reads only traffic, scores each parity combination by how often the XOR of its fields is 0 vs 1 on the ordinary traffic, and must not rank the true combination above chance; the control plants a bit-0 bias in the true fields.
4. Exact Δ_struct (delta_struct.py, independent recompute) on the generator's task spec; P0 placebo = same generator with a single-field guard.

Open until the Theorist confirms in one line that Y = the task's (oracle) label and names the generator.
