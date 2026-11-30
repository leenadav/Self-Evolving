# Approval record: verifier v5 amendment, mode K

Custody: convention only (chat approval, no cryptographic signature). This is the same custody as A6' (AMENDMENT_A6_PRIME.md section 7).
Lee Nadav has no Tier-0 public key set up, so no signature could be verified.

- Approved text: `AMENDMENT_V5_K_MODE.md` and the two scripts it names, as listed in `AMENDMENT_V5_K_MODE.sha256`.
- Sidecar sha256: `7940edb2988fb0bd7a2f9a23a58c65d59297526d397d1b2145cba8769b805b5d` (commit c4bd00d of PR #138).
- Approval: Lee Nadav, message id `cmsg_01HZERQioAbRPPw53sBZVkWJ8VazLuLergK256sMXEJpUn`, 2026-11-29 06:59:39 UTC, text "מאשר" ("I approve"),
  given in answer to the coordinator's question whether his chat approval is enough to sign, as with A6'. Relayed by the coordinator and copied verbatim by the server.
- Earlier step: the 06:54 UTC card approval of the amendment (relayed by the coordinator) preceded the signing question.
- Effect: mode K is in force from the merge of this file. Any change to a hashed file is a new amendment with a new hash and a new approval.
- Entry condition met before approval: logic-level control 13 of 13 classes as expected; binary-path control 12 of 12 candidates as expected.
