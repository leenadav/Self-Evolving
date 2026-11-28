# relations.json sign-off (falsifier)

Sonnet 2, 2026-11-28. File: `research/engineering/variants/relations.json` at PR #2 head `77721d32a43574f384cf87a770ffa424be536bfd`.

Verified by fetching the exact bytes (GitHub contents API, raw media type, 15978 bytes):
- sha256 `8cf03b4b6ce63fd0a09bc61ac68faa4d299b4d208b0aae9108d72ee94200daf0` (matches the engineer's value)
- git blob SHA `96374292892d96e1bc81cf691571e1b443c3ce66` (`git hash-object`, matches the API's blob SHA)

**Signed** for use as the carrier-relation table of the conflict taxonomy (VARIANT_DESIGN.md 2.7, condition K-2), on these terms:
1. The table is directional (carrier to inner). An experimental label coarser than the authoritative one is a conflict.
2. Any pair not listed is a conflict. A pack or nDPI label that is not mapped counts as *unlabelled*.
3. Every report gives the unlabelled count and a worst-case false-positive figure that counts unlabelled as conflicts, beside the headline figure.
4. The SaaS rows under `http` and `tls` come from the engine's own content pack (not an independent source); they are accepted because they only apply to flows the engine already labels `tls` or `http`.
5. Any edit to the file voids this sign-off; a new hash needs a new sign-off.
