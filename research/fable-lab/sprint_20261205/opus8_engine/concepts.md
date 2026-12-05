| curriculum | concept | body (inlined) | source tasks | created@ | later reuse (tasks) | reuse in test-correct sols | sum(noabs_spent - learn_spent) over reuse tasks (lower bound; noabs failures counted at cap 6000) |
|---|---|---|---|---|---|---|---|
| arith/shared_easyfirst | L1 | `('add', ('one',), ('mul', ('#0',), ('#0',)))` | [0, 1] | 1 | 18 [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 20, 21, 22, 23] | 18 | 4663 |
| arith/shared_easyfirst | L2 | `('mul', ('x',), ('add', ('one',), ('mul', ('#0',), ('#0',))))` | [3, 4] | 4 | 2 [8, 14] | 2 | 4 |
| arith/shared_easyfirst | L3 | `('sub', ('add', ('one',), ('mul', ('#0',), ('#0',))), ('add', ('one',), ('mul', ('#1',), ('#1',))))` | [5, 6] | 6 | 5 [11, 15, 19, 22, 23] | 5 | 23 |
| arith/shared_easyfirst | L4 | `('add', ('one',), ('mul', ('add', ('x',), ('#0',)), ('add', ('x',), ('#0',))))` | [9, 10] | 10 | 1 [17] | 1 | 3 |
| arith/shared_easyfirst | L7 | `('sub', ('add', ('one',), ('mul', ('x',), ('x',))), ('add', ('one',), ('mul', ('y',), ('y',))))` | [5, 11, 23] | 23 | 0 [] | 0 | 0 |
| arith/shared_easyfirst | evicted | [['L5', 19], ['L6', 23]] | | | | | |
| arith/shared_shuffle1 | L1 | `('add', ('one',), ('mul', ('#0',), ('#0',)))` | [0, 2] | 2 | 17 [3, 4, 5, 6, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23] | 17 | 8988 |
| arith/shared_shuffle1 | L2 | `('sub', ('add', ('one',), ('mul', ('#0',), ('#0',))), ('add', ('one',), ('mul', ('#1',), ('#1',))))` | [5, 6] | 6 | 6 [7, 9, 10, 20, 21, 23] | 6 | 1726 |
| arith/shared_shuffle1 | L7 | `('add', ('#0',), ('add', ('one',), ('mul', ('y',), ('y',))))` | [12, 18] | 18 | 0 [] | 0 | 0 |
| arith/shared_shuffle1 | L8 | `('sub', ('add', ('one',), ('mul', ('x',), ('x',))), ('add', ('one',), ('mul', ('y',), ('y',))))` | [6, 9, 20] | 20 | 0 [] | 0 | 0 |
| arith/shared_shuffle1 | evicted | [['L3', 15], ['L4', 16], ['L5', 17], ['L6', 22]] | | | | | |
| arith/shared_hardfirst | L1 | `('add', ('one',), ('mul', ('#0',), ('#0',)))` | [2, 10] | 10 | 13 [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23] | 13 | 7534 |
| arith/shared_hardfirst | L3 | `('sub', ('add', ('one',), ('mul', ('x',), ('x',))), ('#0',))` | [12, 16] | 16 | 1 [18] | 1 | 1404 |
| arith/shared_hardfirst | L4 | `('mul', ('x',), ('add', ('one',), ('mul', ('#0',), ('#0',))))` | [19, 20] | 20 | 0 [] | 0 | 0 |
| arith/shared_hardfirst | evicted | [['L2', 22]] | | | | | |
| str/shared_easyfirst | L1 | `('cat', ('dash',), ('cat', ('#0',), ('dash',)))` | [0, 1] | 1 | 4 [2, 3, 4, 9] | 4 | 18009 |
| str/shared_easyfirst | evicted | [] | | | | | |
| arith/control | L4 | `('add', ('x',), ('add', ('y',), ('y',)))` | [8, 18] | 18 | 0 [] | 0 | 0 |
| arith/control | L5 | `('mul', ('x',), ('y',))` | [5, 19] | 19 | 0 [] | 0 | 0 |
| arith/control | L6 | `('add', ('x',), ('x',))` | [1, 21] | 21 | 0 [] | 0 | 0 |
| arith/control | evicted | [['L1', 13], ['L2', 18], ['L3', 23]] | | | | | |
