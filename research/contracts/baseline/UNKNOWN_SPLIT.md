# Reason-code split of the frozen `unknown` stream answers

Derived from `migration/fixtures/cases.json` (sha256 a8e34746940e8e2a) by `unknown_split.py`; the code mapping mirrors
`go/internal/appid/unknown.go`. Cases are not independent: one message is usually replayed under several
chunkings, so distinct payloads are shown beside cases. **No essential/incidental classification is made here.**

Stream cases: 5297. Frozen `unknown` stream answers: 489.

| code | cases | distinct payloads | with hint | mutated variants | reason sentences |
|---|---:|---:|---:|---:|---:|
| ambiguous | 16 | 5 | 1 | 0 | 4 |
| no-dispatch | 77 | 43 | 0 | 12 | 1 |
| profile-unsupported | 396 | 146 | 153 | 27 | 102 |

## ambiguous

Top reason sentences:

- 6 x Command shared by FTP and POP3; the server greeting decides
- 4 x A 220 server greeting alone is ambiguous between SMTP and FTP; a client command is required
- 3 x Untagged text without explicit IMAP revision capabilities is ambiguous
- 3 x USER with four parameters is valid for FTP and IRC; the server direction decides

Families (by case label): text-21-smtp-220-ambiguous 3, text-36-imap-untagged-plain 3, text-60-ftp-user-ambiguous 3, text-61-ftp-pass-ambiguous 3, text-65-irc-user 3, hint-text 1

Variants: whole 5, bytes 5, sevens 5, greeting 1

## no-dispatch

Top reason sentences:

- 77 x Prefix outside supported protocol families

Families (by case label): tls-17-not-handshake 4, framed-07-postgresql-bad-version 4, framed-45-zmtp-v2 4, desktop-26-x11-setup-version 4, database-11-tns-connect-version 4, messaging-29-amqp-start-method 4, messaging-41-onc-fragment 4, messaging-57-diameter-command 4, tunnel-08-bgp-marker 4, tunnel-37-fastcgi-version 4, session-14-tacacs-version 4, kerberos-35-unknown-tag 4, kerberos-36-trailing 4, tpkt-52-tpkt-version 4, database-18-tns-checksum 3, tunnel-15-openvpn-data 3, tunnel-17-openvpn-key-id 3, tns 2, stun 1, rfb 1

Variants: whole 17, bytes 17, sevens 17, half 14, mutated 12

## profile-unsupported

Top reason sentences:

- 21 x Server key share group outside supported profile
- 18 x X.224 request without TSAP parameters is outside the ISO-TSAP profile
- 12 x Unsupported X.224 routing token or negotiation type
- 8 x Only uncompressed MongoDB OP_MSG is supported
- 8 x RPC authentication flavor outside the profile
- 6 x LDAP controls are outside the initial bind profile
- 6 x FINS/TCP magic expected
- 6 x Unsupported RFB version banner
- 5 x SOCKS5 authentication subnegotiation is not supported
- 5 x SMB1 negotiate response profile covers STATUS_SUCCESS
- 5 x Fragmented GIOP and reserved flags outside profile
- 5 x X11 setup reply status must be 0, 1 or 2

Families (by case label): hint-dcerpc 6, hint-fins 6, hint-onc-rpc 6, hint-rfb 6, hint-afp 5, hint-fastcgi 5, hint-mongodb 5, hint-spice 5, hint-x11-server 5, tpkt-12-rdp-offer-flags 5, tpkt-14-rdp-routing-token 5, tpkt-29-rdp-confirm-alone 5, tpkt-30-rdp-request-alone 5, tpkt-36-iso-tsap-no-tsap 5, desktop-09-giop-version-10 4, desktop-10-giop-fragment 4, desktop-36-spice-version 4, database-hinted-31-mongodb-flags 4, ics-hinted-11-s7comm-cotp 4, tunnel-09-bgp-update 4

Variants: whole 85, sevens 85, bytes 84, zeros 18, http-request 17, tls-hello 17, greeting 17, hint-rdp 16, hint-iso-tsap 13, mutated-2 12, half 11, mutated-1 9, mutated 6, open 6
