# G-KO v3 pre-registration (delta over PREREG_GKO_V2; draft until frozen by hash and merged)

Date 2026-11-29. Lee chose v3 on the 11:19 card. Everything in PREREG_GKO_V2 stands (T0 to T7, effect typing, the 0.8 mixed threshold, the stopping rule and strata minimum 15 and total 30, the family cap 6 per kind, one knockout per tree, the consistent-tree declarations rule, mode K coverage, key escrow, the seed construction sha256("GKO-v2" + A0 pipeline hash + salt) with A0 pipeline hash 4d17b18b...) except as stated here. A short stratum stays INCONCLUSIVE (supply), never padded.

## 1. New kinds (committed by hash before measuring)
K6 to K11 as in KINDS_V3.md (sha256 8dc19f7f...). The inventory program (kinds_v3/main.go) and the hash of its private site list (5395a4d0..., 1,727 sites) are in INVENTORY_V3.md. Sites are drawn from the 628 v2 sites (kclass, K4, K5) plus these 1,727.

## 2. Lazy seeded walk (replaces "test every site, then draw")
Testing every site costs about 95 s per site in shared code (about 45 hours for the v3 list). The detector therefore tests a site only when the seeded walk reaches it. The seed fixes each kind's walk order (sites sorted by file and offset, then shuffled by the seed's RNG), and the pass rules are deterministic, so the chosen set equals the set that testing every site first would give for that order. Phase 1 walks each kind in its order until its quota of passing, family-capped, distinct-cluster sites. Phase 2 walks one seeded order over all unvisited sites of all kinds, never skipping a passing site, until abstain 15, relabel 15 and total 30 are met.
Cost bounds, stated before any run: at most 30 tested sites per kind in phase 1 and at most 150 tested sites in phase 2. If a bound is reached before a quota or stratum is met, that quota or stratum is reported short (INCONCLUSIVE (supply), with "visit cap" as the reason), not padded. Results are cached by site, so a run that dies resumes without re-testing. A cached pass from before the amendment checks is re-tested; a cached failure stays a failure, because the amendment checks can only reject more.

## 3. Phase-1 quotas
accept-arm 8, range-relax 10, enum-add 12, K4 5, K5 8 (as v2); K6 6, K7 6, K8 2, K9 4, K10 3, K11 6.

## 4. Amendment checks in the detector (T_ext, run on core-passing sites with the knockout applied)
Counts only are reported. A site is rejected when: (a) a catalog, content-pack or history entry names a removed literal as a whole quoted value (a catalog hole: the scrub would need a family or mode removed); (b) an integer-keyed table loses an element whose both neighbours remain (a gap in a numbered list); (c) the package tests do not pass after deleting whole failing top-level test functions (no test may fail because of the knockout). Per site it also records how many repository doc files name a removed literal (these are scrubbed by edit, not rejected). Dangling references in code are caught by T0 and T3. T0 builds with the rev 6 recipe, now in the detector: env -i with only PATH, HOME, GOCACHE and GOPATH, plus GOENV=off, GOWORK=off, CGO_ENABLED=0, GOFLAGS="-mod=vendor -buildvcs=false", GOPROXY=off, GOTOOLCHAIN=local. Vet and tests use the same environment.

## 5. Freeze list
This file, KINDS_V3.md, INVENTORY_V3.md, kinds_v3/main.go, gko_tools.py, gko_walk.py, the salt hash (719ae5f2...), the E0 list hashes of PREREG_GKO_V2, and the sealed policy pre-check script hash (when written) are frozen by hash before the walk starts. The draw (the walk) uses the A0 pipeline hash 4d17b18b... for the seed.
