
## Menu: conservative (engines: gt-plain, bucket-plain; late engines: own-plain)

### Headline

| operating point | inner budget ('!' FP / other FP) | TP / n (groups) | recall | '!' FP / '!' row evaluations | other FP / evaluations | families at recall >= 0.90 with 0 FP | predicted TP / '!' FP / other FP |
|---|---|---|---|---|---|---|---|
| tight | 2 / 1 | 41 / 266 (198) | 0.154 | 2 / 9922 | 0 / 7390 | 0 of 22 | 41.5 / 2.0 / 0.0 |
| strict | 4 / 1 | 56 / 266 (198) | 0.211 | 3 / 9922 | 0 / 7390 | 0 of 22 | 56.5 / 3.1 / 0.0 |
| mid | 9 / 1 | 71 / 266 (198) | 0.267 | 7 / 9922 | 0 / 7390 | 0 of 22 | 71.5 / 7.1 / 0.0 |
| wide | 15 / 1 | 99 / 266 (198) | 0.372 | 16 / 9922 | 0 / 7390 | 0 of 22 | 99.5 / 16.1 / 0.0 |
| balanced | 21 / 1 | 120 / 266 (198) | 0.451 | 20 / 9922 | 1 / 7390 | 0 of 22 | 120.1 / 19.5 / 0.9 |
| loose | 40 / 1 | 136 / 266 (198) | 0.511 | 41 / 9922 | 3 / 7390 | 0 of 22 | 135.5 / 40.0 / 2.8 |
| tight* | 2 / 1 | 24 / 266 (198) | 0.090 | 5 / 9922 | 0 / 7390 | 0 of 22 | 24.1 / 4.9 / 0.0 |
| strict* | 4 / 1 | 52 / 266 (198) | 0.195 | 10 / 9922 | 0 / 7390 | 0 of 22 | 51.7 / 10.1 / 0.0 |
| mid* | 9 / 1 | 70 / 266 (198) | 0.263 | 11 / 9922 | 1 / 7390 | 0 of 22 | 70.6 / 11.3 / 0.8 |
| wide* | 15 / 1 | 79 / 266 (198) | 0.297 | 19 / 9922 | 1 / 7390 | 0 of 22 | 78.3 / 17.5 / 0.9 |
| balanced* | 21 / 1 | 111 / 266 (198) | 0.417 | 26 / 9922 | 0 / 7390 | 0 of 22 | 109.4 / 25.6 / 0.3 |
| loose* | 40 / 1 | 124 / 266 (198) | 0.466 | 41 / 9922 | 1 / 7390 | 0 of 22 | 123.4 / 41.5 / 1.1 |
| COVERAGE-1 stack C (earlier result, as published) | | 171 / 266 | 0.643 | 163 | 46 | | |
| ASTRA-Q1 (earlier result, as published) | | 60 / 266 | 0.226 | 23 | 1 | | |
| control: memorise-exact (zero by construction: identical payloads share a group) | | 0 / 266 (198) | 0.000 | 0 / 9922 | 0 / 7390 | 0 of 22 | |
| control: shuffled labels, tight | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, strict | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, mid | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, wide | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, balanced | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, loose | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, tight* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, strict* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, mid* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, wide* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, balanced* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, loose* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |

### Picked configurations (22 outer splits)

| operating point | configurations |
|---|---|
| tight | own-plain, cover 2, tau 0.05, gate 12 (x19); own-plain, cover 2, tau 0.03, gate 12 (x1); own-plain, cover 2, tau 0.05, gate 10 (x1); ... |
| strict | own-plain, cover 2, tau 0.05, gate 10 (x20); own-plain, cover 2, tau 0.03, gate 10 (x1); own-plain, cover 2, tau 0.05, gate 8 (x1) |
| mid | own-plain, cover 2, tau 0.05, gate 8 (x19); own-plain, cover 2, tau 0.05, gate 6 (x2); own-plain, cover 2, tau 0.03, gate 8 (x1) |
| wide | own-plain, cover 2, tau 0.05, gate 5 (x14); own-plain, cover 2, tau 0.05, gate 3 (x7); own-plain, cover 2, tau 0.03, gate 5 (x1) |
| balanced | own-plain, cover 2, tau 0.05, gate 0 (x21); own-plain, cover 2, tau 0.03, gate 0 (x1) |
| loose | own-plain, cover 2, tau 0.01, gate 0 (x16); own-plain, cover 2, tau 0.005, gate 0 (x3); gt-plain, cover 2, tau 0.02, gate 0 (x1); ... |
| tight* | gt-plain, cover 0, tau 0.7, gate 0 (x19); bucket-plain, cover 1, tau 0.3, gate 0 (x1); bucket-plain, cover 1, tau 0.5, gate 0 (x1); ... |
| strict* | gt-plain, cover 2, tau 0.3, gate 0 (x15); gt-plain, cover 1, tau 0.3, gate 0 (x3); bucket-plain, cover 1, tau 0.25, gate 0 (x2); ... |
| mid* | bucket-plain, cover 1, tau 0.2, gate 0 (x13); bucket-plain, cover 1, tau 0.175, gate 0 (x3); bucket-plain, cover 1, tau 0.25, gate 0 (x3); ... |
| wide* | gt-plain, cover 2, tau 0.15, gate 0 (x7); gt-plain, cover 2, tau 0.175, gate 0 (x6); gt-plain, cover 1, tau 0.2, gate 0 (x3); ... |
| balanced* | gt-plain, cover 2, tau 0.1, gate 0 (x10); gt-plain, cover 2, tau 0.075, gate 0 (x6); gt-plain, cover 1, tau 0.1, gate 0 (x4); ... |
| loose* | gt-plain, cover 2, tau 0.02, gate 0 (x14); gt-plain, cover 1, tau 0.05, gate 0 (x3); gt-plain, cover 2, tau 0.05, gate 0 (x2); ... |

### Per family: outer TP / '!' FP / other FP

| token | n | groups | tight | strict | mid | wide | balanced | loose |
|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 37 / 1 / 2 |
| 0fb4af4a | 27 | 25 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |
| 14df4932 | 27 | 11 | 0 / 0 / 0 | 1 / 1 / 0 | 4 / 2 / 0 | 17 / 3 / 0 | 17 / 3 / 0 | 22 / 6 / 0 |
| 1f744acf | 4 | 4 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 |
| 27db8e2f | 18 | 13 | 4 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 3 / 0 |
| 30bc3e44 | 6 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 0 | 1 / 1 / 0 | 1 / 1 / 0 |
| 31e14d41 | 12 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 6 / 2 / 0 | 9 / 2 / 0 | 9 / 2 / 0 | 9 / 9 / 0 |
| 5804d612 | 21 | 17 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 2 / 0 |
| 5a7b3d41 | 5 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 0 / 0 | 2 / 1 / 0 |
| 6609654b | 8 | 6 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4 / 3 / 0 | 4 / 3 / 0 | 4 / 3 / 0 |
| 878b041a | 4 | 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| 9a881b9b | 10 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 4 / 2 / 0 | 4 / 2 / 0 | 7 / 4 / 0 |
| a0680e7d | 8 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 0 / 1 / 0 |
| a478b456 | 9 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 2 / 0 | 0 / 2 / 0 | 0 / 2 / 0 |
| ba7bfb15 | 8 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4 / 0 / 0 | 4 / 0 / 0 |
| cbe2275d | 5 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 |
| d3793acf | 6 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| d6f84577 | 21 | 13 | 1 / 0 / 0 | 9 / 0 / 0 | 15 / 0 / 0 | 15 / 0 / 0 | 15 / 0 / 0 | 15 / 1 / 0 |
| dcc94faf | 4 | 4 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| f07ca109 | 6 | 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 3 / 0 | 2 / 3 / 0 |
| f718933d | 13 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3 / 1 / 0 | 3 / 1 / 0 | 3 / 2 / 0 |
| fa10610a | 7 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5 / 0 / 0 | 7 / 2 / 0 |
| pooled | 266 | | 41 / 2 / 0 | 56 / 3 / 0 | 71 / 7 / 0 | 99 / 16 / 0 | 120 / 20 / 1 | 136 / 41 / 3 |

### Sensitivity: the same picked configurations with the cross-family prior fitted on the training folds only (fold-clean)

| operating point | registered: TP / n (groups) ; '!' FP ; other FP | fold-clean prior: TP / n (groups) ; '!' FP ; other FP | families at recall >= 0.90 with 0 FP (registered ; fold-clean) |
|---|---|---|---|
| tight | 41 / 266 (198) ; 2 ; 0 | 41 / 266 (198) ; 2 ; 0 | 0 ; 0 |
| strict | 56 / 266 (198) ; 3 ; 0 | 56 / 266 (198) ; 3 ; 0 | 0 ; 0 |
| mid | 71 / 266 (198) ; 7 ; 0 | 71 / 266 (198) ; 5 ; 0 | 0 ; 0 |
| wide | 99 / 266 (198) ; 16 ; 0 | 99 / 266 (198) ; 14 ; 0 | 0 ; 0 |
| balanced | 120 / 266 (198) ; 20 ; 1 | 119 / 266 (198) ; 22 ; 1 | 0 ; 0 |
| loose | 136 / 266 (198) ; 41 ; 3 | 132 / 266 (198) ; 42 ; 2 | 0 ; 1 |
| tight* | 24 / 266 (198) ; 5 ; 0 | 24 / 266 (198) ; 4 ; 0 | 0 ; 0 |
| strict* | 52 / 266 (198) ; 10 ; 0 | 55 / 266 (198) ; 10 ; 0 | 0 ; 0 |
| mid* | 70 / 266 (198) ; 11 ; 1 | 77 / 266 (198) ; 12 ; 0 | 0 ; 0 |
| wide* | 79 / 266 (198) ; 19 ; 1 | 82 / 266 (198) ; 21 ; 1 | 0 ; 0 |
| balanced* | 111 / 266 (198) ; 26 ; 0 | 107 / 266 (198) ; 33 ; 1 | 0 ; 0 |
| loose* | 124 / 266 (198) ; 41 ; 1 | 127 / 266 (198) ; 48 ; 3 | 0 ; 0 |

### Data-efficiency curve: TP / n (groups of the family in the data) ; '!' FP ; other FP, with the training groups per family capped

| operating point | 1 groups | 2 groups | 3 groups | 5 groups | all groups |
|---|---|---|---|---|---|
| tight | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 41 / 266 (198) ; 2 ; 0 |
| strict | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 56 / 266 (198) ; 3 ; 0 |
| mid | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 71 / 266 (198) ; 7 ; 0 |
| wide | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 19 / 266 (198) ; 15 ; 0 | 71 / 266 (198) ; 25 ; 0 | 99 / 266 (198) ; 16 ; 0 |
| balanced | 32 / 266 (198) ; 17 ; 4 | 60 / 266 (198) ; 21 ; 1 | 80 / 266 (198) ; 31 ; 3 | 92 / 266 (198) ; 29 ; 1 | 120 / 266 (198) ; 20 ; 1 |
| loose | 32 / 266 (198) ; 17 ; 4 | 60 / 266 (198) ; 21 ; 1 | 84 / 266 (198) ; 34 ; 3 | 103 / 266 (198) ; 41 ; 3 | 136 / 266 (198) ; 41 ; 3 |
| tight* | 12 / 266 (198) ; 1 ; 0 | 18 / 266 (198) ; 1 ; 0 | 24 / 266 (198) ; 3 ; 0 | 20 / 266 (198) ; 3 ; 0 | 24 / 266 (198) ; 5 ; 0 |
| strict* | 24 / 266 (198) ; 13 ; 2 | 26 / 266 (198) ; 5 ; 0 | 27 / 266 (198) ; 9 ; 0 | 28 / 266 (198) ; 7 ; 0 | 52 / 266 (198) ; 10 ; 0 |
| mid* | 41 / 266 (198) ; 25 ; 5 | 41 / 266 (198) ; 14 ; 0 | 49 / 266 (198) ; 19 ; 1 | 44 / 266 (198) ; 13 ; 1 | 70 / 266 (198) ; 11 ; 1 |
| wide* | 32 / 266 (198) ; 19 ; 4 | 45 / 266 (198) ; 18 ; 1 | 70 / 266 (198) ; 29 ; 1 | 60 / 266 (198) ; 21 ; 1 | 79 / 266 (198) ; 19 ; 1 |
| balanced* | 36 / 266 (198) ; 21 ; 4 | 53 / 266 (198) ; 25 ; 2 | 71 / 266 (198) ; 36 ; 2 | 90 / 266 (198) ; 30 ; 0 | 111 / 266 (198) ; 26 ; 0 |
| loose* | 36 / 266 (198) ; 22 ; 4 | 56 / 266 (198) ; 25 ; 2 | 79 / 266 (198) ; 40 ; 3 | 97 / 266 (198) ; 43 ; 3 | 124 / 266 (198) ; 41 ; 1 |

## Menu: extended (engines: gt-all, bucket-all; late engines: own-all)

### Headline

| operating point | inner budget ('!' FP / other FP) | TP / n (groups) | recall | '!' FP / '!' row evaluations | other FP / evaluations | families at recall >= 0.90 with 0 FP | predicted TP / '!' FP / other FP |
|---|---|---|---|---|---|---|---|
| tight | 2 / 1 | 45 / 266 (198) | 0.169 | 4 / 9922 | 0 / 7390 | 0 of 22 | 45.5 / 4.0 / 0.0 |
| strict | 4 / 1 | 54 / 266 (198) | 0.203 | 5 / 9922 | 0 / 7390 | 0 of 22 | 54.4 / 5.0 / 0.0 |
| mid | 9 / 1 | 71 / 266 (198) | 0.267 | 7 / 9922 | 0 / 7390 | 0 of 22 | 71.4 / 7.0 / 0.0 |
| wide | 15 / 1 | 109 / 266 (198) | 0.410 | 14 / 9922 | 0 / 7390 | 0 of 22 | 109.6 / 14.1 / 0.0 |
| balanced | 21 / 1 | 122 / 266 (198) | 0.459 | 22 / 9922 | 1 / 7390 | 0 of 22 | 122.7 / 21.4 / 0.9 |
| loose | 40 / 1 | 151 / 266 (198) | 0.568 | 40 / 9922 | 1 / 7390 | 1 of 22 | 151.1 / 39.3 / 1.1 |
| tight* | 2 / 1 | 24 / 266 (198) | 0.090 | 4 / 9922 | 0 / 7390 | 0 of 22 | 24.0 / 4.0 / 0.0 |
| strict* | 4 / 1 | 54 / 266 (198) | 0.203 | 8 / 9922 | 0 / 7390 | 0 of 22 | 54.0 / 8.5 / 0.6 |
| mid* | 9 / 1 | 71 / 266 (198) | 0.267 | 10 / 9922 | 0 / 7390 | 0 of 22 | 71.4 / 10.6 / 0.0 |
| wide* | 15 / 1 | 82 / 266 (198) | 0.308 | 14 / 9922 | 1 / 7390 | 0 of 22 | 81.5 / 13.6 / 0.8 |
| balanced* | 21 / 1 | 105 / 266 (198) | 0.395 | 24 / 9922 | 1 / 7390 | 0 of 22 | 105.1 / 22.9 / 0.8 |
| loose* | 40 / 1 | 131 / 266 (198) | 0.492 | 41 / 9922 | 3 / 7390 | 0 of 22 | 132.2 / 40.6 / 2.7 |
| COVERAGE-1 stack C (earlier result, as published) | | 171 / 266 | 0.643 | 163 | 46 | | |
| ASTRA-Q1 (earlier result, as published) | | 60 / 266 | 0.226 | 23 | 1 | | |
| control: memorise-exact (zero by construction: identical payloads share a group) | | 0 / 266 (198) | 0.000 | 0 / 9922 | 0 / 7390 | 0 of 22 | |
| control: shuffled labels, tight | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, strict | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, mid | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, wide | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, balanced | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, loose | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, tight* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, strict* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, mid* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, wide* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, balanced* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |
| control: shuffled labels, loose* | | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | 0 of 22 | |

### Picked configurations (22 outer splits)

| operating point | configurations |
|---|---|
| tight | own-all, cover 2, tau 0.05, gate 16 (x13); own-all, cover 2, tau 0.075, gate 16 (x7); own-all, cover 2, tau 0.05, gate 12 (x2) |
| strict | own-all, cover 2, tau 0.05, gate 12 (x12); own-all, cover 2, tau 0.075, gate 12 (x7); own-all, cover 2, tau 0.05, gate 10 (x3) |
| mid | own-all, cover 2, tau 0.05, gate 8 (x15); own-all, cover 2, tau 0.075, gate 8 (x7) |
| wide | own-all, cover 2, tau 0.05, gate 5 (x14); own-all, cover 2, tau 0.075, gate 3 (x6); own-all, cover 2, tau 0.05, gate 3 (x1); ... |
| balanced | own-all, cover 2, tau 0.05, gate 0 (x15); own-all, cover 2, tau 0.075, gate 0 (x7) |
| loose | own-all, cover 2, tau 0.01, gate 0 (x18); own-all, cover 2, tau 0.005, gate 0 (x2); gt-all, cover 2, tau 0.02, gate 0 (x1); ... |
| tight* | gt-all, cover 0, tau 0.7, gate 0 (x18); bucket-all, cover 0, tau 0.5, gate 0 (x2); gt-all, cover 0, tau 0.4, gate 0 (x1); ... |
| strict* | gt-all, cover 1, tau 0.3, gate 0 (x19); bucket-all, cover 0, tau 0.4, gate 0 (x1); bucket-all, cover 2, tau 0.25, gate 0 (x1); ... |
| mid* | bucket-all, cover 2, tau 0.2, gate 0 (x11); bucket-all, cover 2, tau 0.175, gate 0 (x4); bucket-all, cover 1, tau 0.2, gate 0 (x3); ... |
| wide* | gt-all, cover 2, tau 0.2, gate 0 (x11); gt-all, cover 2, tau 0.175, gate 0 (x5); gt-all, cover 2, tau 0.15, gate 0 (x3); ... |
| balanced* | gt-all, cover 2, tau 0.1, gate 0 (x12); gt-all, cover 2, tau 0.125, gate 0 (x5); gt-all, cover 2, tau 0.075, gate 0 (x4); ... |
| loose* | gt-all, cover 2, tau 0.02, gate 0 (x15); gt-all, cover 2, tau 0.01, gate 0 (x3); gt-all, cover 1, tau 0.05, gate 0 (x1); ... |

### Per family: outer TP / '!' FP / other FP

| token | n | groups | tight | strict | mid | wide | balanced | loose |
|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 36 / 0 / 0 |
| 0fb4af4a | 27 | 25 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 15 / 2 / 0 |
| 14df4932 | 27 | 11 | 0 / 0 / 0 | 1 / 1 / 0 | 4 / 2 / 0 | 17 / 3 / 0 | 17 / 3 / 0 | 22 / 6 / 0 |
| 1f744acf | 4 | 4 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 |
| 27db8e2f | 18 | 13 | 1 / 2 / 0 | 4 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 3 / 0 |
| 30bc3e44 | 6 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 0 | 1 / 1 / 0 |
| 31e14d41 | 12 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6 / 2 / 0 | 9 / 2 / 0 | 9 / 9 / 0 |
| 5804d612 | 21 | 17 | 0 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 |
| 5a7b3d41 | 5 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 0 / 0 | 2 / 1 / 0 |
| 6609654b | 8 | 6 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 1 / 0 | 4 / 3 / 0 | 4 / 3 / 0 |
| 878b041a | 4 | 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| 9a881b9b | 10 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 4 / 2 / 0 | 4 / 2 / 0 | 7 / 4 / 0 |
| a0680e7d | 8 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 0 / 1 / 0 |
| a478b456 | 9 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 1 / 0 | 0 / 2 / 0 | 0 / 2 / 0 |
| ba7bfb15 | 8 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 4 / 0 / 0 | 4 / 0 / 0 | 4 / 0 / 0 |
| cbe2275d | 5 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 |
| d3793acf | 6 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| d6f84577 | 21 | 13 | 0 / 0 / 0 | 0 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 | 15 / 1 / 0 |
| dcc94faf | 4 | 4 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| f07ca109 | 6 | 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 3 / 0 | 2 / 3 / 0 |
| f718933d | 13 | 8 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 3 / 1 / 0 | 3 / 1 / 0 | 3 / 2 / 0 |
| fa10610a | 7 | 5 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 7 / 2 / 0 |
| pooled | 266 | | 45 / 4 / 0 | 54 / 5 / 0 | 71 / 7 / 0 | 109 / 14 / 0 | 122 / 22 / 1 | 151 / 40 / 1 |

### Sensitivity: the same picked configurations with the cross-family prior fitted on the training folds only (fold-clean)

| operating point | registered: TP / n (groups) ; '!' FP ; other FP | fold-clean prior: TP / n (groups) ; '!' FP ; other FP | families at recall >= 0.90 with 0 FP (registered ; fold-clean) |
|---|---|---|---|
| tight | 45 / 266 (198) ; 4 ; 0 | 47 / 266 (198) ; 4 ; 0 | 0 ; 0 |
| strict | 54 / 266 (198) ; 5 ; 0 | 56 / 266 (198) ; 5 ; 0 | 0 ; 0 |
| mid | 71 / 266 (198) ; 7 ; 0 | 73 / 266 (198) ; 7 ; 0 | 0 ; 0 |
| wide | 109 / 266 (198) ; 14 ; 0 | 112 / 266 (198) ; 12 ; 0 | 0 ; 0 |
| balanced | 122 / 266 (198) ; 22 ; 1 | 125 / 266 (198) ; 24 ; 0 | 0 ; 0 |
| loose | 151 / 266 (198) ; 40 ; 1 | 151 / 266 (198) ; 42 ; 2 | 1 ; 1 |
| tight* | 24 / 266 (198) ; 4 ; 0 | 24 / 266 (198) ; 3 ; 0 | 0 ; 0 |
| strict* | 54 / 266 (198) ; 8 ; 0 | 54 / 266 (198) ; 7 ; 0 | 0 ; 0 |
| mid* | 71 / 266 (198) ; 10 ; 0 | 76 / 266 (198) ; 11 ; 0 | 0 ; 0 |
| wide* | 82 / 266 (198) ; 14 ; 1 | 85 / 266 (198) ; 20 ; 1 | 0 ; 0 |
| balanced* | 105 / 266 (198) ; 24 ; 1 | 107 / 266 (198) ; 28 ; 2 | 0 ; 0 |
| loose* | 131 / 266 (198) ; 41 ; 3 | 138 / 266 (198) ; 48 ; 4 | 0 ; 0 |

### Data-efficiency curve: TP / n (groups of the family in the data) ; '!' FP ; other FP, with the training groups per family capped

| operating point | 1 groups | 2 groups | 3 groups | 5 groups | all groups |
|---|---|---|---|---|---|
| tight | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 45 / 266 (198) ; 4 ; 0 |
| strict | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 54 / 266 (198) ; 5 ; 0 |
| mid | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 71 / 266 (198) ; 7 ; 0 |
| wide | 0 / 266 (198) ; 0 ; 0 | 0 / 266 (198) ; 0 ; 0 | 29 / 266 (198) ; 6 ; 0 | 76 / 266 (198) ; 21 ; 0 | 109 / 266 (198) ; 14 ; 0 |
| balanced | 31 / 266 (198) ; 18 ; 4 | 58 / 266 (198) ; 22 ; 1 | 82 / 266 (198) ; 37 ; 6 | 89 / 266 (198) ; 29 ; 1 | 122 / 266 (198) ; 22 ; 1 |
| loose | 31 / 266 (198) ; 18 ; 4 | 58 / 266 (198) ; 24 ; 1 | 92 / 266 (198) ; 41 ; 6 | 107 / 266 (198) ; 41 ; 5 | 151 / 266 (198) ; 40 ; 1 |
| tight* | 12 / 266 (198) ; 13 ; 13 | 18 / 266 (198) ; 1 ; 0 | 24 / 266 (198) ; 3 ; 0 | 20 / 266 (198) ; 3 ; 0 | 24 / 266 (198) ; 4 ; 0 |
| strict* | 29 / 266 (198) ; 21 ; 5 | 22 / 266 (198) ; 1 ; 0 | 29 / 266 (198) ; 11 ; 0 | 30 / 266 (198) ; 9 ; 0 | 54 / 266 (198) ; 8 ; 0 |
| mid* | 30 / 266 (198) ; 16 ; 4 | 42 / 266 (198) ; 13 ; 1 | 50 / 266 (198) ; 18 ; 0 | 38 / 266 (198) ; 14 ; 0 | 71 / 266 (198) ; 10 ; 0 |
| wide* | 31 / 266 (198) ; 18 ; 4 | 51 / 266 (198) ; 13 ; 0 | 59 / 266 (198) ; 19 ; 1 | 50 / 266 (198) ; 18 ; 1 | 82 / 266 (198) ; 14 ; 1 |
| balanced* | 34 / 266 (198) ; 18 ; 4 | 53 / 266 (198) ; 21 ; 2 | 78 / 266 (198) ; 32 ; 4 | 84 / 266 (198) ; 29 ; 3 | 105 / 266 (198) ; 24 ; 1 |
| loose* | 34 / 266 (198) ; 18 ; 4 | 56 / 266 (198) ; 28 ; 2 | 87 / 266 (198) ; 38 ; 4 | 102 / 266 (198) ; 43 ; 5 | 131 / 266 (198) ; 41 ; 3 |
