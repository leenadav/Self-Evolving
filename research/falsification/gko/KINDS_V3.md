# G-KO v3: new generic edit kinds (committed by hash before any supply is measured)

Date 2026-11-29. Kinds are chosen for what they remove from the engine, never aimed at a stratum; the effect type of each site is measured by the frozen outcome table, not designed. Each kind is an inventory program over Go source in `go/internal` (non-test, non-vendor), naming no family, port, constant or site. A kind that yields fewer sites than its phase-1 quota is reported as such and not padded. Tests, thresholds, T0-T7, the stopping rule and the seed construction are unchanged. The 34 sites that passed in v2 carry over unchanged.

| id | kind | edit |
|---|---|---|
| K6 | bound-tighten | in a comparison of a value against an integer constant inside an accepting condition, move the constant one step so that a limit becomes stricter (the mirror of range-relax) |
| K7 | disjunct-drop | drop one alternative from an `||` chain in an accepting condition, or one value from a multi-value `case` list |
| K8 | dispatch-entry-drop | remove one element from a package-level slice or map of registered handlers or probes (a composite literal whose elements are function references or struct values holding one) |
| K9 | refinement-skip | remove one statement-level call to a secondary parse step whose results are not used by the following statements, so the main parse remains |
| K10 | reject-arm-drop | remove one arm of a `switch` that rejects or errors by default (extends K4, which covered non-rejecting switches only) |
| K11 | table-value-drop | remove one entry from a package-level string table (a map or slice of string values), not swap two (K5) |

Sites are listed by file and line in a private inventory (hash only is committed after the inventory is built). Quotas per kind in phase 1 follow the v2 rule (family cap 6 per kind). Each kind's effect and supply are reported by counts only.
