# Held-out commitment 2 (frame, draw rule, audit plan)

Commitment 1 (`HELDOUT_COMMITMENT.md`) is unchanged. This file adds a larger synthetic frame, the rule for the B-HUM draw, and the cross-dataset duplicate and leakage audit required by Lee's approvals (2026-11-28: loopback training data, public captures such as Wireshark samples).

The specs, generator and data stay in the falsifier's session workspace. Only hashes and rules are published.

## 1. Frame hash

SHA-256 over the bytes of `SPEC2_PRIVATE.md` followed by `gen2.py`:

```
497a38d47d12c6162fcf03c135a208a8481641bb0acadb22b0da2b2ff8090fb0
```

14 synthetic protocols with opaque ids `H01`..`H14`, assigned to strata by a fixed shuffle so id order carries no information. Eight are **in scope** and six **out of scope** for the signature landing format of the unchanged engine. Which id belongs to which stratum is private until the reveal. The self-check confirmed that each protocol's first byte falls in the stratum it was designed for, using the engine's first-byte table at `352b00c`; nothing was run through the engine itself.

Two independent generators exist (training/selection style and held-out style).

## 2. B-HUM draw rule (agent-authored baseline)

1. Groups: *in-scope* (8 ids) and *out-of-scope* (6 ids).
2. Seed: the git commit SHA of the commit that publishes this file. It is not known to me before the push, so I cannot choose it.
3. Within each group, sort ids by `SHA-256(seed || id)` ascending and take the first k: **k = 5 in-scope, k = 2 out-of-scope**.
4. The seven drawn ids are given to the coordinator; the group of each id is **not** disclosed to the baseline agent, so it must decide for itself when to answer `no proposal`.
5. A hash of the drawn ids, the seed and this frame hash is published in a follow-up commit (`HELDOUT_DRAW_BHUM.md`).

The baseline agent receives only a training pool per drawn id (messages from several sessions, from the training-style generator) and the signature documentation. It receives no learner code, no theory, no held-out data and no other baseline's output. Its rules are labelled **independently agent-authored, not human-authored**.

## 3. Cross-dataset duplicate and leakage audit

Applies to every dataset used in the project: engine fixtures, synthetic training pools, loopback captures, public sample captures, held-out sets.

**3.1 Registry.** Every item gets a record: dataset, protocol family, implementation (name and version where known), capture session, source endpoint identity, role (`train`, `selection`, `held-out`, `negative`), first-message bytes hash, and for public files the URL, licence, retrieval date, file SHA-256 and the parser used to extract it.

**3.2 Duplicate checks (cross-dataset, run before any item is assigned a role).**
- *Exact:* SHA-256 of the first message; and of its first 16 and first 32 bytes (prefix duplicates).
- *Near:* MinHash over byte 4-grams of the first 64 bytes, flagged at estimated Jaccard >= 0.8; for structured protocols also compare after masking length and identifier fields (sessions differ in those fields only).
- *Source:* same implementation, capture session, or endpoint pair counts as the same source even when bytes differ.
- A match between a held-out item and anything in training, selection, fixtures or another dataset **quarantines the held-out item**, and the match is logged; it is never silently dropped.

**3.3 Separation rules.**
- Split by protocol family, implementation and capture session, never by message. A family used for training in any dataset cannot supply held-out items under another name or file.
- Public sample libraries often contain several captures from one implementation or one contributor; those count as **one source**.
- Check whether the engine's own fixtures derive from public sample captures; if so, those captures are not usable as independent held-out data for the engine.
- A family's label from a public library comes from its filename or the dissector that decoded it, which is not independent of a dissector-based labeller. Record the labelling method per item.

**3.4 Leakage metrics reported with every result.** Leakage index (fraction of held-out first messages whose first 16 bytes appear in training), the number of distinct sources behind each family, n_eff, and the count of quarantined items.

**3.5 Public captures as untrusted input.** Parse with bounded, sandboxed tools; never execute anything from a capture; apply size, packet-count and time limits; reject malformed files rather than repairing them. Check the licence before use and keep only what it allows. Capture files can contain real addresses, credentials and personal data: retain only the first-message bytes needed, record the hash of the original before any redaction, and do not commit raw payloads to a repository unless the licence and a privacy review allow it.

**3.6 Roles are fixed before results.** Role assignment and the audit outcome are recorded before any system sees a held-out item; later changes are logged with the reason and cannot raise a result.

## 4. Gaps

- The 14-protocol frame is synthetic and written by one author. Real loopback and public-capture material are the counterweight and need their own commitment when they exist.
- No UDP protocol is in this frame; UDP cases come in a later commitment.
- The audit is a plan until a registry exists.
