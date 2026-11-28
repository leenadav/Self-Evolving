# taxonomy_v2.json: knockout-study extension (falsifier, for knockout rev 3)

| Item | Value |
|---|---|
| File | `research/contracts/falsification/taxonomy/taxonomy_v2.json` |
| sha256 | `620c15d96e051973fd45d0de227ded062b5acac1093bedadea2247fa3aaf44dd` |
| Relation to v1 | strict superset of `taxonomy.json` (`c47380ba...d04138`, which stays frozen and is what the cycle-2 and cycle-3 config hash-binds); 15 features become 44 |
| Added | `tag:kind=accept-arm` (a kind the knockout generators use that v1 lacks); `tag:fam_kind=<family>:<kind>` (K3 prefix) for 4 families (dns, http, stun-turn, tls) times 3 kinds (accept-arm, enum-add, range-relax); `tag:fam_field=<family>:<field>` (K2 prefix) for 4 families times 4 fields |
| Converter check | `k_to_prior.check_taxonomy` passes: every feature is under a K2 or K3 prefix and the prefixes do not overlap |

Decision: **acceptable**. The family is a tag value, not a new axis, and the names are public protocol names, not target data. Conditions:
1. **v2 is for the knockout study only.** The cycle-2 and cycle-3 spaces keep v1 and carry no `fam_*` tag.
2. The knockout space (to be frozen with the inventory) must assign these tags by its own template definition, and every tag it uses must be in this file.
3. The family list is fixed here. A family that fails the recall check simply leaves its tags unused.
4. Changing this file is a new version with a new record. Custody: `convention only`.
