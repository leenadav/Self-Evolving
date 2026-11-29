# kclass: knockout-site classifier (falsifier, D-074 A1/A2, D-075, D-077)

**v1 FROZEN (D-077), main.sha256 `21fdfd733255c465fbcc3d37a1eacda732ef6b62f42b09f409955127c2b821d0`.** v0 (`9c661072...ecdd`) is superseded. v1 adds only the two conformance changes of D-077 (1): if-form accept arms (A1) and a bit-mask test as `flag` (A2); the flag regex now matches a single `&`, not `&&`. Nothing else changed. The v1 result is in the section at the end; the v0 text below is kept for the record.

**v0 status: NOT FROZEN.** A first mechanical pass so the supply question has a number before any generator is built. The freeze hash (of `main.go`) is
recorded only when the PI accepts the rules, and always before the inventory. The inventory (building D0 minus X for each site) has not been run.

Run: `go run . -root /path/to/protocol-detector-at-352b00c` (standard library only; offline Go 1.27.4). `main.go` sha256 of this version:
`9c661072a4da524eaa3fd6142293908f644a113bfa6d8eeb85a168b4d995ecdd`.

## Rules in v0
- Scope: DNS `dnsx/dns.go`; HTTP `textroute/{http,http2,continuation}.go`; TLS `tlsx/{tls,certificate,ciphers,continuation}.go`; STUN/TURN the `stun*` declarations of
  `framed/datagram_services.go`. Test files excluded.
- A **reject guard** is an `if` whose body returns a `parsing.Malformed` or `parsing.Unsupported` error.
- **enum-add** sites: a term of a `x != v1 && x != v2 ...` reject guard (at least 2 terms; deleting a term removes that value from the accepted set); a value of a multi-value `case`
  in a tag switch whose `default` rejects; an entry of a package-level `map` table (at least 2 entries).
- **accept-arm** sites: a single-value `case` of a tag switch whose `default` rejects and which does not itself reject (the knockout deletes the arm).
- **range-relax** sites: `x < n`, `x <= n`, `x > n`, `x >= n` with an integer literal in a reject guard (the knockout moves the bound one step inward).
- **Field class**, in this order: `flag` (text has flag, mask, bit or `&`), `length` (len, length, size, count, num..., total), `pointer` (ptr, pointer, offset, index, idx, compress), else `enum`
  for the set kinds; a range-relax site matching none is not inventoried.

## Result of v0 on the pinned tree (counts of candidate sites, before any validation step)
| family | enum-add x enum | enum-add x length | range-relax x length | range-relax x pointer | accept-arm | flag |
|---|---|---|---|---|---|---|
| dns | 22 | 0 | 9 | 0 | 0 | 0 |
| http | 85 | 0 | 12 | 1 | 0 | 0 |
| tls | 113 | 13 | 8 | 1 | 0 | 0 |
| stun-turn | 24 | 0 | 2 | 0 | 0 | 0 |

290 sites. **Against D-075 (1)** (feasible kinds times feasible fields at least 9 per family): DNS and STUN/TURN have 2 kinds with 2 fields on a diagonal (two cells, not a grid), HTTP and TLS
three or four cells, none has a flag cell or an accept-arm cell, and a cell needs at least 3 clauses that survive the four validation steps. **With these rules the supply minimum is not met by any
family**, so the predicted outcome is INCONCLUSIVE (supply) before the inventory is even built.

## What I will not do
Broaden the rules until a count reaches 9. I have now seen these counts, so a change to the rules is justified only by a gap against the *written definition* (A1, A2), not by the result. Two real
gaps against it, which I propose to close before the freeze and which the PI should confirm: (1) A2 says a bit-mask test is a `flag`; v0 sees masks only inside the subject text, not guards of the form
`x&mask != 0` / `== 0`; (2) A1 defines accept-arm as an `if` or `case` arm that returns an accept; v0 covers only switch arms with a rejecting default. Closing both is a faithful reading of the spec; whether it changes
the supply answer is not known yet.


## v1 result (frozen; counts of candidate sites before any validation step; `sites_v1.summary.txt`)
| family | accept-arm | enum-add | range-relax | fields present |
|---|---|---|---|---|
| dns | length 2 | enum 22 | length 9 | enum, length |
| http | enum 2, length 6 | enum 85 | length 12, pointer 1 | enum, length, pointer |
| tls | length 2 | enum 113, length 13 | length 8, pointer 1 | enum, length, pointer |
| stun-turn | length 1 | enum 24 | length 2 | enum, length |

303 sites. **No flag site exists**, even with the mask rule: the tested D0 code has no if-form accept arm or set guard whose condition is a mask test, and a mask *reject* guard
(`x&M != 0 -> reject`) has no knockout edit among the three kinds of A1 (a spec gap I did not paper over).
**Against D-075 (1), cells of at least 3 clauses, kinds times fields per family:** dns 2 x 2 = 4 (cells enum-add x enum, range-relax x length), http 3 x 2 = 6, tls 2 x 2 = 4, stun-turn 1 x 1 = 1.
Under the loosest reading (a kind or field counts with a single site) http and tls reach 3 x 3 = 9 and dns and stun-turn reach 6. **Under every reading fewer than 4 families reach 9**, so D-077 (3) applies:
**knockout study: INCONCLUSIVE (supply), recorded before any draw. The inventory is not built.** The limit is the site structure of the D0 code, not lab traffic.
