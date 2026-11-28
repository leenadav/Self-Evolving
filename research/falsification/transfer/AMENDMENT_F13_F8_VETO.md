# F-13: ruling on the F8 veto and on D

Date: 2026-11-28. Source: PR #7 F8_PREREGISTRATION.md and F8_RESULT.md (6800913), results/f8_sweep.json.

## Ruling
1. **The veto is binding for the transfer track: F8 is a no-go as a route to transfer headroom.** D is not run for the transfer track.
2. **D has value only as POC capability research**, not as transfer evidence, and is outside this track (see 4).

## Reasons
- **K2 does not depend on abstention.** Oracle-minus-best-scratch headroom is below 0.10 AULC in all 4 clusters at every W >= 96 (C-BER 0.013, C-RPCIDL 0.023, C-SMB 0.070, C-TPKT 0.080 at W = 2000). The oracle is a deliberate leak, so this is an upper bound on what any KB ranking could add. Real data can raise it only if scratch is much weaker there; the largest gaps are in families where scratch is already near the ceiling.
- **The fixture artifact points the wrong way for an overturn.** Seed-mutated fixtures inflate constants and so lower abstention. Abstention stayed at 0.90 (kerberos) and 0.60 (ldap) anyway. Real traffic is more variable, not less. Abstention under the frequency null does not depend on the ranking.

## A correction to my own F-12 premise
F-12 said fixtures can veto a longer window. That holds only where the effective window actually grew. The template length is min(W, shortest training sample). From the fixtures (cases.json), median effective window at W = 2000 and n = 4: kerberos 99 bytes, ldap 28, onc-rpc 24, rdp 19, giop 20, smb1 93, smb2 138 (message length medians 107, 58, 44, 19, 29, 159, 200). So for ldap, onc-rpc, rdp and giop the "W = 2000" arm is effectively the W = 24 arm, and K1 on ldap is weak evidence about long windows. It is not evidence against the veto, because (a) real ldap first messages (bind requests) are equally short, and (b) K2 stands on smb and kerberos, the families where the window did grow. Report any fixture sweep with the effective window per family next to every W.

## D go rule (only if the POC owner runs D for POC reasons; not a transfer decision)
The engineer's G1-G3 are confirmed with two changes:
- G2 is scored per **cluster** (C-SMB and C-BER), as K2 is, and a cluster that fails the ceiling exclusion counts as failing, not as excluded. The engineer's "every surviving family, at least 2 surviving" lets a go pass on one family; smb2 will most likely be excluded by the ceiling, which would make D unable to pass, and that should be stated up front.
- A go on D is never a transfer claim and needs a repeat of my C4 certificate check for W > 24 first.

## Process
No number from W > 24 is used beyond this veto until the certificate check is repeated for long windows. The effective-window table is reproducible from `load_families` and the fixtures; it takes seconds.
