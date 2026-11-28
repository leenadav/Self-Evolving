# F-10: Falsifier ruling on learner variants v4a, v4b, v4c (VARIANTS_CONST_VAR.md)

Date: 2026-11-28. Status: ACCEPTED WITH CONDITIONS (list, selection rule, v4b class change). Nothing is built or run; this is a design ruling.

## Ruling
1. **List (v4a, v4b, v4c = v4a+v4b): accepted.** It satisfies F-3 (a)-(f): training-only function, same code path for every KB including A0, selection on A0 alone, at most 3, v2c stays the registered primary.
2. **Selection rule: accepted with conditions C1-C3.**
3. **v4b as a template-class amendment (new RANGE segment): accepted for PI approval subject to conditions C4-C7.** It must not be run before C4 passes.

## Conditions on selection
- **C1. Noise.** 20 resamples is too few to read a 0.02 gap blindly. Report per-variant mean AULC with the paired standard error across resamples and families; the 0.02 threshold stands only if the best variant also beats v2c by more than 2 paired standard errors. Otherwise "no variant selected".
- **C2. Split composition.** The abstention-dominated families (postgresql, socks5) are in the reporting half; only ldap is abstention-heavy in the tuning half. So selection is made largely on constants-missed families, where Stage 0 shows no abstention to fix. Do NOT re-split to fix this (that would tune on the reporting half). State it as a limit: a variant neutral on tuning is not evidence against it on the reporting half, and a tuning gain is not evidence it will help abstention families. The reporting half is touched once, as registered.
- **C3. Specificity veto, not a selection term.** Selection stays A0 recall only, but each variant also reports dev false-positive rate on the dev look-alike negatives (dev-only set, never the sealed negatives of F-5). A variant whose dev FP upper bound exceeds the v2c bound is vetoed and logged. RANGE raises FP risk on look-alike traffic that the uniform-null certificate does not model, so the certificate alone is not a specificity guarantee.

## Conditions on v4b
- **C4. Brute-force certificate check (mine, before any run).** The engineer supplies the matcher and the RANGE contribution (8 - log2(hi-lo+1) bits). I verify by exhaustive enumeration on small windows and by Monte Carlo with at least 1e7 uniform-null messages that the match probability equals 2^-bits within sampling error, including clipping at 0 and 255 and adjacent RANGE and CONST segments. Failure blocks v4b and v4c.
- **C5. Margin check.** At n=2, m = spread, so a spread-64 range becomes width up to 193 and contributes about 0.4 bits. State that RANGE is expected to be chosen mainly at n>=4, and report the share of RANGE segments chosen per n, so a reader sees where v4b acts.
- **C6. A2 mapping stays frozen.** A2_MAPPING_TABLE.md (8 of 25 under v2c) is not recomputed under v4b. If RANGE would let more codebook items map, that is a new amendment filed before any result is seen. PC2 (structure kept, constants randomised) must define what happens to RANGE bounds: randomise lo and keep width.
- **C7. Headroom.** A higher A0 AULC lowers the rho denominator max(1-AULC_A0, 0.10) and can push families past the 0.90 ceiling exclusion. Report the number of excluded families under each variant; a variant that excludes extra families reduces confirmatory power (needs >=6 clusters) and that cost is noted in the decision.

## Unchanged
Certificate (19.93 bits), grid {2,3,4,6}, rho, exclusions, Holm over 2 contrasts, F-5 negatives, F-8 positive control (rerun on the chosen learner; the learner is not judged by whether rho turns positive). A variant is never chosen because the KB arm improves.

## Note on T-3 (KB-supplied variability priors)
Not reviewed here. It is a new arm family and needs its own registration, positive control, and a statement of why it is not a learner fix under F-3(a). I will review it when it is drafted.
