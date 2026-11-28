# Cycle-2 candidate space and tagger: freeze record (falsifier, D-072)

| Item | sha256 |
|---|---|
| `space.json` (proposer-space/1, 2,613 candidates) | `1e6bee8068baf3d064455ffcc770bf094cdf1543576fc0efbb5c4f7b8c35731a` |
| `tagger.py` (the space's template-and-slot function; checks the space hash) | `a20160e44ca1e086abf832bc330958fbee2599006bf8582b8dee72d2df17e801` |
| `build_space.py` (rebuilds `space.json`; `--check` compares) | `6da6aba81968cb8c7954f8be0e68fde5a72cf537b70c248c62386f01ca152a84` |
| `iana_ikev2_notify_status_types.csv` (IANA registry table, fetched 2026-11-28) | `9534da2b52e70e5cc779b37867bc49edcea1d41cc1e1941ab494e364534aadd9` |
| `taxonomy/taxonomy.json` | `c47380ba6149931961089fd01eeb0662d8c21e7ffbccedab4a207cd637d04138` |

**Content.** One template `notify-arm type={type} side={side} body={body}`: 67 assigned status types of the IANA registry (a
primary source, Path B check 4) times 3 sides (request, response, both) times 13 bodies (none; fixed 1, 2, 4, 8, 16, 32;
max 16, 64, 256, 1024; list of 2- or 4-byte items). Tags: `site=late` (every type), `kind=` (the body's kind), `field=length`
(every body but none): all in the frozen taxonomy. Initial weights are empty (uniform), the same for every arm. `submit` is
false and `max_checks` 5,000.

**Checks run.** Three independent enumerations (the proposer's `enumerate_space`, the converter's `load_space`, and the
tagger's table) give the same 2,613 texts with the same tags; every tag is in the taxonomy. A text outside the space (the NTP rule)
tags to `[]`.

**Status, said plainly.** This is the space for a *notify-arm* Path B candidate, taken from the public registry and the
theorist's template kinds (`IKEV2_INIT_EXPRESSIBILITY.md`). It was **not** chosen from a P0 first-failure result or any lab data.
If P0 shows the first failure is not at a notify arm, or the generator's text grammar differs, this is superseded by a **new
version with a new freeze record before any arm runs**; this file is never edited. The text grammar is a commitment: the
`falsifier_gate check` command (not yet built) must read exactly these texts. Cycle 3's space is a separate file, frozen after
the cycle-3 target rule is applied. Custody: `convention only`.
