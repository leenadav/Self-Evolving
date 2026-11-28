# taxonomy.json: frozen feature tag names for the cycle-2/3 candidate space (falsifier)

| Item | Value |
|---|---|
| File | `research/contracts/falsification/taxonomy/taxonomy.json` |
| sha256 | `c47380ba6149931961089fd01eeb0662d8c21e7ffbccedab4a207cd637d04138` |
| K2 prefixes | `tag:site=`, `tag:reason=`, `tag:field=` |
| K3 prefix | `tag:kind=` |
| Frozen | 2026-11-28, before any cycle-2 or cycle-3 target data was read by the falsifier for this purpose |

Source: the names are exactly those of the theorist's proposal (`CYCLE23_PROGRAMMATIC_PROPOSER_K_BUNDLE.md` section 2): kind (no-data,
fixed-length, bounded-opaque, list, range-relax, enum-add, length-closure), site (early, late), reason (Unsupported, Malformed), field
(enum, length, pointer, flag). They are domain-neutral and were not chosen from any localisation. Rules:
1. Every tag a value carries in the falsifier's `proposer-space/1` must be in this file; the space records this file's hash. A
   space tag outside it is a freeze failure, so the space cannot grow a target-specific tag.
2. Tags are assigned to a candidate by the space's own template and slot definition (a mechanical function of the candidate), never by hand
   per observation. The converter's `verify` must also recompute each observation's `features` from the candidate through that
   function and require equality; a candidate outside the space carries no features and contributes nothing.
3. Every taxonomy feature lies under a K2 or K3 prefix, so none is silently left unexported.
4. Changing this file is a new version with a new freeze record and invalidates any K bundle built on it.
