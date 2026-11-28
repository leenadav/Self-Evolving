#!/usr/bin/env python3
"""Writes e0d_universe_structures.json (specs from memory; see E0D_UNIVERSE_METHOD.md)."""
import json
U = {}
def add(fam, items, a_nz, a_zero, note='', applicable=True):
    U[fam] = dict(a_nz=a_nz, a_zero=a_zero, items=items, note=note)
def E(name, w, place, hi, conf='med', eff=None, turn=2, pair='1-2', derived=False):
    d = dict(name=name, w=w, placement=place, high_entropy=hi, conf=conf, turn=turn, pair=pair, derived=derived)
    if eff: d['eff_bits'] = eff
    return d
add('DNS', [E('txid (UDP)', 2, 'udp c2s@0->s2c@0', True, 'high'), E('txid (TCP, after 2-byte length)', 2, 'tcp c2s@2->s2c@2', True, 'high')], False, False,
    'resolvers randomize the 16-bit id (RFC 5452 advice); question echo is not high-entropy, composite not computed')
add('NBNS', [E('transaction id', 2, 'udp c2s@0->s2c@0', True, 'med')], False, False)
add('LLMNR', [E('transaction id', 2, 'udp c2s@0->s2c@0', True, 'med')], False, False)
add('Kerberos', [], False, False, 'AS-REQ nonce is echoed only inside the encrypted enc-part; KRB-ERROR echoes no nonce: nothing observable in plaintext')
add('LDAP', [E('messageID (BER INTEGER)', 2, 'hdr ldap-messageID', False, 'high')], False, False, 'small counter')
add('RADIUS', [E('Identifier', 1, 'udp c2s@1->s2c@1', False, 'high')], False, False,
    'Request Authenticator is not echoed; Response Authenticator = MD5(code,id,len,ReqAuth,attrs,secret) is keyed with the shared secret: excluded')
add('TACACS+', [E('session_id', 4, 'tcp c2s@4->s2c@4', True, 'high')], False, False, 'RFC 8907: session_id chosen randomly')
add('DHCP', [E('xid', 4, 'udp c2s@4->s2c@4', True, 'high'), E('chaddr (MAC, NIC 24 bits)', 6, 'udp c2s@28->s2c@28', True, 'high', eff=24)], True, True,
    'cookie 63825363 + option 53 forms a 7-byte constant run at offset 236')
add('SNMPv3', [E('msgID (BER INTEGER)', 4, 'hdr snmp3-msgID', False, 'med')], False, False, 'many agents start random then count: not guaranteed high-entropy')
add('STUN/TURN', [E('transaction id (96 bits)', 12, 'udp c2s@8->s2c@8', True, 'high')], False, False, 'magic cookie 2112A442 at offset 4 is only 4 bytes')
add('DTLS', [E('HelloVerifyRequest cookie -> ClientHello cookie (empty session id)', 16, 'udp s2c@28->c2s@61', True, 'med', turn=3, pair='2-3')], False, True)
add('QUIC', [E('client SCID = server DCID (typical 8 bytes)', 8, 'hdr quic-scid-dcid', True, 'med')], False, False,
    'the Initial AEAD tag (keys derivable from the DCID) is an E0-I item, not counted here')
add('IKE (v1/v2, UDP 500)', [E('initiator SPI/cookie', 8, 'udp c2s@0->s2c@0', True, 'high')], False, False)
add('IKE NAT-T (UDP 4500)', [E('initiator SPI after the 4-byte non-ESP marker', 8, 'udp c2s@4->s2c@4', True, 'high')], False, True)
add('OpenVPN (UDP)', [E('client session id = remote session id in the server reply (no tls-auth)', 8, 'udp c2s@1->s2c@14', True, 'med')], False, False,
    'offset shifts with tls-auth or tls-crypt')
add('WireGuard', [E('initiator sender_index = responder receiver_index', 4, 'udp c2s@4->s2c@8', True, 'high')], False, False)
add('CoAP', [E('token (0-8 bytes; width counted at the maximum for collisions)', 8, 'udp c2s@4->s2c@4', False, 'med'), E('message id (ACK)', 2, 'udp c2s@2->s2c@2', False, 'high')], False, False,
    'RFC 7252 advises random 32-bit tokens against off-path spoofing, but many stacks use 1-2 byte counters')
add('BFD', [E('my discriminator = your discriminator', 4, 'udp c2s@4->s2c@8', False, 'med')], False, False, 'counters are common')
add('Diameter', [E('End-to-End id (12 time bits + 20 random bits)', 4, 'tcp c2s@16->s2c@16', True, 'med', eff=20), E('Hop-by-Hop id', 4, 'tcp c2s@12->s2c@12', False, 'high')], False, True)
add('TLS 1.3 compat', [E('legacy_session_id echo (32 random bytes)', 32, 'tcp c2s@44->s2c@44', True, 'med')], False, False,
    'only for 1.3 clients in middlebox-compat mode; 1.2 servers return their own session id')
add('Bitcoin P2P', [E('ping nonce = pong nonce', 8, 'tcp c2s@24->s2c@24', True, 'med', turn=5, pair='5-6')], True, True, 'after the version/verack handshake: outside turns 1-4')
add('WS-Discovery', [E('MessageID -> RelatesTo (urn:uuid)', 16, 'hdr wsd-relatesto', True, 'med')], True, True, 'XML text')
add('RTMP', [E('C1 random (1528 bytes) = S2 echo', 32, 'tcp c2s@9->s2c@1545', True, 'med')], False, False, 'S0S1S2 span more than one TCP segment')
add('WebSocket', [E('Sec-WebSocket-Key -> Accept = base64(SHA-1(key + public GUID))', 16, 'hdr ws-key-accept', True, 'high', derived=True)], False, False,
    'derived relation, needs SHA-1 in the engine')
add('BitTorrent', [E('info_hash', 20, 'tcp c2s@28->s2c@28', True, 'high')], True, True, 'constant 19-byte protocol string at offset 0')
add('IPMI RMCP+', [E('remote console session id', 4, 'udp c2s@20->s2c@20', True, 'low')], True, True, 'offsets recalled with low confidence')
add('PCP', [E('MAP nonce (96 bits)', 12, 'udp c2s@24->s2c@24', True, 'med')], False, False)
add('PTP', [E('requestingPortIdentity (clockIdentity from MAC, NIC 24 bits)', 10, 'udp c2s@20->s2c@44', True, 'med', eff=24, turn=3, pair='2-3')], False, False)
add('EtherNet/IP', [E('sender context', 8, 'tcp c2s@12->s2c@12', False, 'med')], True, True, 'senders often use zero or a counter')
add('MongoDB wire', [E('requestID = responseTo', 4, 'tcp c2s@4->s2c@8', False, 'high')], False, False)
add('HTTP/2 PING', [E('PING opaque data', 8, 'tcp c2s@9->s2c@9', False, 'low', turn=5, pair='5-6')], True, True, 'many stacks send zeros; after the 24-byte preface and SETTINGS')
out = dict(label='independently agent-authored (not human-authored); written after E0D_UNIVERSE_METHOD.md was registered (commit 5bff7a7); specs from memory, no traffic or held-out data',
           a_flags='a_nz = constant run >=7 bytes, not all zero, fixed offset, best turn-1 initiator message; a_zero allows zero runs',
           added_after_registration='sensitivity S-impl (a relation of width w is also satisfied by any other lineage echoing at the same offsets with width >= w); CoAP token width fixed at the 8-byte maximum',
           universe=U,
           not_counted=dict(DHCPv6='IPv6 only', SCTP='IP protocol 132 (verification tag echo, 32 random bits, would otherwise qualify)', ESP='not TCP/UDP', ICMP='not TCP/UDP'))
json.dump(out, open('e0d_universe_structures.json', 'w'), indent=1)
print(len(U), 'families')
