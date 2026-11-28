# Unhinted, non-identified public datagram cases at 352b00c, by anchor status and reason (Engineer)

Source: `migration/fixtures/cases.json` (sha256 `a8e34746…`), read-only, stdlib script inline in AUTHORITATIVE_BUILD_DESIGN.md §6. There are 495 cases. N/U/I classes are the Falsifier's to assign (UNKNOWN_CLASSIFICATION covers streams only); this table is the input.

| Status | Reason | Cases | Distinct payloads |
|---|---|---|---|
| unknown | No supported datagram structure selected | 145 | 125 |
| malformed | TP-Link Smart Home plaintext is not one JSON document | 74 | 53 |
| malformed | BER field exceeds enclosing length | 26 | 25 |
| malformed | Invalid DNS label length | 14 | 14 |
| malformed | SSDP message must be exactly one complete HTTP header block | 11 | 11 |
| malformed | Invalid STUN header | 10 | 10 |
| malformed | Incomplete or invalid SIP datagram headers | 8 | 7 |
| malformed | Truncated or cyclic DNS name | 5 | 5 |
| unknown | Unsupported CoAP code profile | 5 | 5 |
| malformed | Invalid STUN message length | 5 | 4 |
| budget_exhausted | DNS record count exceeds inspection limit | 4 | 4 |
| malformed | Invalid TFTP request length or terminator | 4 | 4 |
| malformed | Invalid CoAP empty message | 4 | 3 |
| malformed | TP-Link Smart Home message must be an object of module objects | 4 | 4 |
| malformed | CoAP option length outside its format | 4 | 4 |
| malformed | Incomplete RFC5424 header | 3 | 3 |
| malformed | Invalid or truncated DTLS plaintext record length | 3 | 3 |
| malformed | NetFlow v5 datagram length disagrees with record count | 3 | 2 |
| malformed | Reserved CoAP option number | 3 | 3 |
| malformed | Invalid TFTP packet length or terminator | 3 | 3 |
| malformed | Truncated RPC message | 3 | 3 |
| malformed | Truncated DNS resource record | 3 | 3 |
| unknown | NetBIOS name service needs an encoded name with a query, registration, release, WACK or refresh opcode | 3 | 3 |
| unknown | TP-Link Smart Home plaintext must be printable ASCII JSON | 3 | 3 |
| malformed | IKE cookie must be first and contain1..64 bytes | 3 | 3 |
| malformed | IKE KE/nonce disagrees with algorithm proposals | 3 | 3 |
| malformed | IKE message length must exactly occupy datagram after optional marker | 3 | 3 |
| budget_exhausted | Kerberos padata count exceeds budget | 2 | 2 |
| malformed | Kerberos error-code outside RFC 4120 range | 2 | 2 |
| malformed | Kerberos microseconds outside range | 2 | 2 |
| malformed | Unexpected BER field tag | 2 | 2 |
| unknown | Only SNMPv1, v2c and v3 messages are supported | 2 | 2 |
| malformed | Invalid IKE transform chaining or reserved bytes | 2 | 2 |
| malformed | OpenVPN control framing does not match plain or tls-auth layouts | 2 | 2 |
| malformed | RIP v1 entries must zero the route tag, mask and next hop | 2 | 2 |
| malformed | DNS RDATA exceeds message | 2 | 2 |
| malformed | Tuya LAN CRC32 does not match (3.4 HMAC framing is outside the profile) | 2 | 2 |
| malformed | TFTP option outside permitted range | 2 | 2 |
| unknown | IKE notification outside NAT-detection/cookie profile | 2 | 2 |
| unknown | IKE payload type outside SA_INIT request profile | 2 | 2 |
| malformed | IKE AES requires one TV key-length attribute (128/192/256) | 2 | 2 |
| malformed | IKE CBC needs integrity; AEAD-only proposals must omit it | 2 | 2 |
| budget_exhausted | IKE payload/proposal/transform work budget exceeded | 2 | 2 |
| malformed | IKE CERTREQ requires a supported encoding and SHA-1 hash list | 2 | 2 |
| unknown | Kerberos pvno outside version 5 | 1 | 1 |
| malformed | Kerberos msg-type disagrees with application tag | 1 | 1 |
| malformed | Kerberos fields out of order or outside the message definition | 1 | 1 |
| malformed | Kerberos time must be a GeneralizedTime in UTC | 1 | 1 |
| malformed | Kerberos realm must be a non-empty GeneralString | 1 | 1 |
| malformed | KRB-ERROR requires pvno, msg-type, stime, susec, error-code, realm and sname | 1 | 1 |
| malformed | CoAP option outside message or number range | 1 | 1 |
| malformed | Invalid syslog timestamp framing | 1 | 1 |
| malformed | Invalid control-protocol header | 1 | 1 |
| malformed | QUIC Initial length field disagrees with datagram | 1 | 1 |
| malformed | L2TP first AVP must be the mandatory Message Type | 1 | 1 |
| malformed | Invalid Host authority | 1 | 1 |
| malformed | NetFlow v9 header without flowsets | 1 | 1 |
| malformed | NetFlow v9 flowset length invalid | 1 | 1 |
| malformed | IPFIX message length disagrees with datagram | 1 | 1 |
| malformed | Truncated sFlow sample header | 1 | 1 |
| malformed | Unsupported indefinite or truncated BER length | 1 | 1 |
| malformed | SNMP binding value tag outside the SMI profile | 1 | 1 |
| malformed | Incomplete DTLS record/handshake headers | 1 | 1 |
| unknown | TLS 1.2 ServerHello extension outside supported profile | 1 | 1 |
| malformed | Invalid numeric TFTP option | 1 | 1 |
| malformed | Truncated RPC opaque_auth | 1 | 1 |
| malformed | AUTH_SYS machine name must be printable with zero padding | 1 | 1 |
| malformed | RPC opaque_auth length outside the specification | 1 | 1 |
| malformed | RPC reject status outside the specification | 1 | 1 |
| malformed | RIP whole-table request must be family zero, address zero, metric 16 | 1 | 1 |
| unknown | STUN method outside Binding and the TURN methods | 1 | 1 |
| malformed | NetBIOS node status data must hold NUM_NAMES 18-byte entries and the 46-byte statistics | 1 | 1 |
| unknown | Unsupported DNS question type/class profile | 1 | 1 |
| malformed | DNS pointer must reference an earlier parsed name boundary | 1 | 1 |
| malformed | Truncated DNS question | 1 | 1 |
| malformed | NetBIOS NB_FLAGS reserved bits set | 1 | 1 |
| malformed | DNS response without a question | 1 | 1 |
| malformed | Invalid syslog timestamp value | 1 | 1 |
| malformed | RPC authentication status outside the specification | 1 | 1 |
| unknown | RPC program version outside the known range | 1 | 1 |
| malformed | OpenVPN session id must be nonzero | 1 | 1 |
| malformed | WireGuard sender index must be nonzero | 1 | 1 |
| malformed | BACnet NPDU version must be 1 | 1 | 1 |
| malformed | BACnet APDU type reserved | 1 | 1 |
| unknown | Unsupported TFTP transfer mode | 1 | 1 |
| unknown | TFTP OACK option outside the RFC 2348/2349/7440 set or repeated | 1 | 1 |
| malformed | L2TP SCCRQ requires zero identifiers; SCCRP carries the peer's assigned tunnel id | 1 | 1 |
| unknown | L2TP profile covers SCCRQ and SCCRP as the first control messages | 1 | 1 |
| malformed | CoAP payload marker without payload | 1 | 1 |
| malformed | RIP metric outside 1..16 | 1 | 1 |
| malformed | LIFX LAN payload size disagrees with its message type | 1 | 1 |
| malformed | LIFX LAN target must end in two zero bytes and be zero when tagged | 1 | 1 |
| budget_exhausted | L2TP AVP count exceeds budget | 1 | 1 |
| malformed | NetFlow v5 record requires nonzero packet and byte counters | 1 | 1 |
| malformed | NetFlow v9 flowset id reserved | 1 | 1 |
| malformed | IPFIX set id or length invalid | 1 | 1 |
| malformed | Trailing bytes after sFlow samples | 1 | 1 |
| unknown | sFlow sample type outside flow/counter samples | 1 | 1 |
| malformed | STUN class inconsistent with its method (Send/Data/ConnectionAttempt are indications only) | 1 | 1 |
| malformed | Invalid STUN address attribute | 1 | 1 |
| malformed | Invalid STUN MESSAGE-INTEGRITY size | 1 | 1 |
| malformed | STUN FINGERPRINT mismatch | 1 | 1 |
| malformed | DHCP message type conflicts with operation | 1 | 1 |
| malformed | DHCP options require END | 1 | 1 |
| unknown | DHCP overloaded option fields are outside this profile | 1 | 1 |
| malformed | Reserved DHCPv4 flags set | 1 | 1 |
| malformed | SNMP request error-status and error-index must be zero | 1 | 1 |
| unknown | SNMP PDU kind outside the version's PDU set | 1 | 1 |
| malformed | Nonminimal SNMP OID subidentifier | 1 | 1 |
| malformed | SNMP binding value length outside its type | 1 | 1 |
| malformed | SNMPv3 privacy without authentication is invalid | 1 | 1 |
| malformed | SNMPv3 authentication flag without authentication parameters | 1 | 1 |
| malformed | SSDP M-SEARCH requires MAN ssdp:discover and ST headers | 1 | 1 |
| malformed | SSDP NOTIFY requires NTS and NT headers | 1 | 1 |
| malformed | SSDP response requires ST and USN headers | 1 | 1 |
| malformed | SIP datagram body disagrees with Content-Length | 1 | 1 |
| budget_exhausted | Header count budget exceeded | 1 | 1 |
| unknown | TP-Link Smart Home message names a module outside the documented vocabulary | 1 | 1 |
| malformed | TP-Link Smart Home JSON exceeds the nesting budget | 1 | 1 |
| malformed | IKE NAT-detection hash must contain20 bytes | 1 | 1 |
| malformed | IKE initial notify requires zero protocol and SPI size | 1 | 1 |
| malformed | Empty IKE Vendor ID | 1 | 1 |
| budget_exhausted | IKE Vendor ID exceeds opaque field budget | 1 | 1 |
| malformed | Duplicate required IKE payload | 1 | 1 |
| malformed | IKE nonce must contain16..256 bytes | 1 | 1 |
| malformed | IKE public value width disagrees with MODP group | 1 | 1 |
| malformed | Invalid IKE key-exchange header | 1 | 1 |
| malformed | IKE profile requires zero reserved payload bits | 1 | 1 |
| malformed | IKE initiator SPI must be nonzero | 1 | 1 |
| malformed | Invalid IKE proposal chaining or reserved byte | 1 | 1 |
| malformed | IKE proposal numbers must begin at one and increase | 1 | 1 |
| unknown | IKE initial proposal requires IKE protocol and no inner SPI | 1 | 1 |
| unknown | IKE encryption offer outside AES-CBC/GCM profile | 1 | 1 |
| unknown | IKE PRF offer outside HMAC-SHA profile | 1 | 1 |
| unknown | IKE integrity offer outside HMAC-SHA profile | 1 | 1 |
| unknown | IKE DH offer outside MODP groups14..18 | 1 | 1 |
| unknown | IKE transform type outside supported initial profile | 1 | 1 |
| unknown | IKE profile excludes attributes on non-encryption transforms | 1 | 1 |
| malformed | IKE proposal missing encryption, PRF or DH offers | 1 | 1 |
| unknown | Mixed CBC/AEAD in one IKE proposal is outside this profile | 1 | 1 |
| budget_exhausted | IKE CERTREQ exceeds opaque field budget | 1 | 1 |
| malformed | IKE responder capability notifications carry no data | 1 | 1 |
| malformed | IKE responder SA must carry exactly one proposal | 1 | 1 |
| malformed | IKE responder proposal must select one transform per type | 1 | 1 |
| budget_exhausted | Datagram exceeds byte budget | 1 | 1 |
| malformed | Repeated non-repeatable CoAP option | 1 | 1 |
