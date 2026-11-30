# G-KO v3 inventory (hash only; the site list stays private)

Program: research/falsification/gko/kinds_v3/main.go sha256 9827f6060461b9e5496e37661cb02d149d63134f18b2db06af2877fe5a4fe32d. Input: unmodified D0 tree (352b00c), go/internal (K6, K7, K9, K10 only under go/internal/protocols). Output: private site list sha256 5395a4d0d0152b3b4fb7e0a479d9ab81dc2d7bd364403121c9317188b263ac1f.

Counts: K6 bound-tighten 446, K7 disjunct-drop 428, K8 dispatch-entry-drop 5, K9 refinement-skip 36, K10 reject-arm-drop 22, K11 table-value-drop 790; 1,727 sites. K8 and K10 are far below any phase-1 quota; they are reported short, not padded.
