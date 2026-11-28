# Learner fix variants (listed before any run; falsifier rules F-3)

Tags: **v1** = the first learner (SET whenever 2 <= r <= 16). **v2** = the fixed learner, chosen from the variants below.
Every variant is a function of (r, n) only, with the same code path for every KB (it never reads the KB).

| Variant | SET allowed when |
|---|---|
| v2a | r <= n/2 (the pre-registered step 0 rule) |
| v2b | r <= n/3 |
| v2c | never (positions are CONST or VAR) |

**Selection criterion (A0 alone, fixed before the selection run):** the fraction of (dev family, consecutive grid pair 2-3, 3-4, 4-6) in which A0 recall falls as n rises; lowest wins; ties broken by higher A0 AULC. A1 and rho are never used.

**Disclosure.** v2a was applied and a full C1 run was made with it *before* these rules reached me, and after I had seen the v1 A1-vs-A0 result. That run is logged (`results/c1_result.json` history, commit 22fe7e4 is v1; the next commit holds the v2a numbers), but it does not count as a clean selection: v2a is re-evaluated here on A0 alone together with v2b and v2c, and I state that I had seen its A1 effect. All variant results are logged in `results/variant_selection.json`, chosen or not.
