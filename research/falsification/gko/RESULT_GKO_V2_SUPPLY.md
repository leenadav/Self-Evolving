# G-KO v2: detector supply result (counts only)

Status: **INCONCLUSIVE (supply)**. Nothing is drawn and nothing is keyed. No test, threshold or quota was changed after measuring (PREREG_GKO_V2: a total below 30 is INCONCLUSIVE (supply)).

Setup: kclass v1 (303 sites) plus K4 (26) and K5 (299): 628 sites; engine D0 352b00c; interface list 10cf81ce... (12,667 inputs); D0 answers 97df05d6...; detector `gko_tools.py detect2`.

## Pool per kind (sites passing T0, T1, T2, T3, T7 and scrub-feasible; T5 is reported only)
| kind | sites | pass |
|---|---|---|
| accept-arm | 13 | 2 |
| enum-add | 257 | 13 |
| range-relax | 33 | 4 |
| K4 arm removal | 26 | 0 |
| K5 label swap | 299 | 15 |
| total | 628 | 34 (29 distinct flip clusters, T6) |

## Sites failing each test (a site can fail several)
| kind | T1 observable | T2 comment leftover | T5 literal sibling | T0 build | T0 replay | scrub-infeasible |
|---|---|---|---|---|---|---|
| accept-arm | 10 | 10 | 2 | 1 | 2 | 1 |
| enum-add | 244 | 89 | 153 | 0 | 0 | 1 |
| range-relax | 28 | 0 | 0 | 0 | 0 | 1 |
| K4 | 25 | 24 | 6 | 1 | 1 | 0 |
| K5 | 113 | 151 | 298 | 171 | 0 | 0 |

## Effect typing of the 34 passing sites (frozen outcome table; mixed below 0.8 majority share)
abstain 12 (accept-arm 2, enum-add 9, range-relax 1); relabel 0; mixed 2 (enum-add 1, range-relax 1); no identified-frame effect 20 (K5 15, enum-add 3, range-relax 2).

## Strata
abstain 12 (< 15); relabel 0 (< 15); typed total 14; distinct clusters 29 (< 30). The decisive G-KO v2 set is not formed. With the relabel stratum empty, H-M1-ref relabel is untested (rev 3). No draw, no key and no salted hash exist. The 34 passing sites are not used up.
