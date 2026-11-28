# Approvals record (Falsifier)

This file records approvals by Lee for the contract-governed evolution track. It signs nothing by itself; the approval is Lee's chat message quoted below.

## Approval 1: acceptance criteria v1.1 and anchor D0

- **Approved by:** Lee Nadav, via chat, 2026-11-28 20:03 Asia/Jerusalem (18:03:43Z).
- **Message (verbatim, Hebrew):** "מאשר הכל" ("I approve everything"), message id cmsg_01HZERQioAbRPPw53sBZVkWJBGVPjHenpomgX4ree63BvB.
- **In reply to:** the coordinator's message cmsg_01HZERQioAbRPPw53sBZVkWJUrsyTmRLGkzhYoW6qJkT6f, which named the signatures on the acceptance criteria, the licence decision for the Wireshark captures and the custody level as Lee's open items.
- **Scope as relayed by the coordinator (18:03:57Z):** Lee signs `ACCEPTANCE_CRITERIA_v1_1.md` and `baseline/ANCHOR_D0.md` as written; approves the thresholds (0.995 hidden retention, 1.10x peak RSS, 1.25x CPU); accepts the Falsifier's classification of the 58 unsure cases (`baseline/UNKNOWN_CLASSIFICATION.md`, class U, stays protected).
- **Note on scope:** the thresholds and the 58 cases were listed in the earlier coordinator message of 17:40:02Z, not in the message Lee replied to. The coordinator read "approve everything" as covering them. If Lee meant less, he should say so and this record is corrected.
- **Files and digests signed:** those pinned in `baseline/ANCHOR_D0.md` and `ACCEPTANCE_CRITERIA_v1_1.md` as merged to main in PR #8 (head b041774a). Any later change to either file voids this approval for the changed file.

## Custody label

`custody: convention + hash commitments, falsifier-held`. No enforced store exists and paid infrastructure is not approved. The custody log's void procedure stays in force. Results under this custody must not be described as independently verified in the strong sense (see `CONTRACT_DESIGN_REVIEW.md` section 4).

## Not approved by this record

No merge or deployment of any candidate, no change to the licence status of Self-Evolving, no durable private store, no release of hidden data. Stage 6 (autonomous proposal) stays closed until the verifier passes the A15 effectiveness gate.
