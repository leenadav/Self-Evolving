# Approval record: gate operator rev 2

Custody: convention only (chat approval, no cryptographic signature). This is the same custody as mode K (AMENDMENT_V5_K_MODE_APPROVAL.md) and A6' (AMENDMENT_A6_PRIME.md section 7).
Lee Nadav has no Tier-0 public key set up, so no signature could be verified.

- Approved text: `GATE_OPERATOR_V2_REVIEW.md` and the files listed in `GATE_OPERATOR_V2.sha256` (including `verifier/gate_submit.py`).
- Sidecar sha256: `2fdaef3ba7d87e638c6d1861e551566ebd70b64a0f31bae8ed473099d52524e5` (main 13a6798, gate frozen at 13a6798).
- Approval: Lee Nadav, "מאשר" ("I approve"), on the card "לאשר את מפעיל השער גרסה 2 לניסויי M2?" (message id `cmsg_01HZERQioAbRPPw53sBZVkWJ6uZj5EtpJG2MBvDHqV6T3z`, posted 09:43:30 UTC). Tap time 10:26:48 UTC 2026-11-29, as relayed by the PI thread; the card text was read directly.
- Scope: authorizes the rev 2 gate operator for M2 experiments only. It authorizes no merge, deployment, permission change or change to an acceptance criterion.
- Effect: rev 2 is in force from the merge of this file. Rev 1 (`gate_bit.py`, `GATE_OPERATOR_V1.sha256`, `GATE_DEFENCES_M05.md`) is superseded and no longer in force. Any change to a listed file is a new revision with a new hash and a new approval.
- Mode K (#138): already approved separately, 2026-11-29 06:59:39 UTC (AMENDMENT_V5_K_MODE_APPROVAL.md). Not affected by this record.
- Still open before the first decisive M2 run: the key holder's pre-check script sha, and the companion manifest and seeds (hashes only).
