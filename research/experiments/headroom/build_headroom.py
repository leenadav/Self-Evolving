#!/usr/bin/env python3
"""Headroom inventory: structural features that could back an authoritative (~1e-6 FP) rule.
Rows are hand-curated from public specs and the engine parsers (src column); no traffic is read.
Columns: family, transport, kind, field, offset, width_bits, computable_alone, info_bits, first_msg, grade, engine_checked, source, note
computable_alone: Y = from the message alone; Y-pub = needs only public/derivable constants (e.g. QUIC salt);
 S = needs session context (earlier turn / peer); K = needs a shared secret (not computable)
grade: A authoritative-candidate (>=20 bits, alone), B strong but partial (10-20 bits or needs session), C weak/context, N not usable alone
engine_checked: path of the engine parser that already verifies it (clone 352b00c) or '-' when from spec only
"""
import csv, json, os
R = []
def r(*a): R.append(a)
# family, transport, kind, field, offset, width_bits, computable_alone, info_bits, first_msg, grade, engine_checked, source, note
# ---- integrity: CRC / checksum / hash
r("QUIC","udp","AEAD tag (Initial)","16-byte GCM tag over payload, keys from DCID+version salt","end of Initial",128,"Y-pub",128,"Y","A","protocols/quicx/quic.go:110-140","RFC 9001 5.2","engine already opens client Initial; fails for server/Retry/long-DCID cases (see note)")
r("DNP3","tcp/udp","CRC-16 per block","header CRC (bytes 8-9), then CRC after each 16-byte data block","8, then every 16+2",16,"Y",16,"Y","A","protocols/framed/ics.go:133-183","IEEE 1815","bits = 16 per block + 0x0564 start; a 3-block frame is ~16*4+16 = 80 bits")
r("Tuya-LAN","tcp/udp","CRC-32 + magic","CRC32 over frame, 0x000055AA prefix, 0x0000AA55 suffix","len-8",32,"Y",64,"Y","A","protocols/framed/datagram_wire.go:500","Tuya LAN 3.3 (reverse-engineered)","3.4 uses HMAC-SHA256 (K-free? no: needs local key) -> N")
r("STUN","udp","CRC-32 FINGERPRINT + magic cookie","FINGERPRINT attr = CRC32(msg) xor 0x5354554e; cookie 0x2112A442","4 (cookie), last attr",32,"Y",64,"Y when attr present","A","protocols/framed/datagram_services.go:229-232","RFC 5389/8489","cookie is 32 bits always; FINGERPRINT is optional (many clients omit it)")
r("STUN","udp","MESSAGE-INTEGRITY","HMAC-SHA1 over msg","attr",160,"K",0,"N","N","datagram_services.go:237 (unverified)","RFC 8489","needs credential")
r("Bitcoin","tcp","checksum + magic","first 4 bytes of dSHA256(payload); network magic","0 (magic), 20 (checksum)",32,"Y",64,"Y","A","- (not in engine)","Bitcoin protocol","payload hash over payload alone; version msg is first")
r("FIX","tcp","BodyLength + CheckSum","tag 9 BodyLength; tag 10 = sum of bytes mod 256","tag 9, tag 10",8,"Y",24,"Y","B","-","FIX 4.x spec","sum mod 256 is 8 bits; with 8=FIX.4.x and BodyLength closure ~24 bits")
r("PROXY v2","tcp","CRC32C TLV + 12-byte signature","12-byte magic 0D0A0D0A000D0A515549540A; optional CRC32C TLV (0x03)","0, TLV",96,"Y",96,"Y","A","engine parser not inspected","HAProxy PROXY spec","the 96-bit signature alone is authoritative-grade; CRC is optional extra")
r("MongoDB","tcp","OP_MSG CRC-32C","checksumPresent flag bit0, CRC32C over message","len-4",32,"Y",32,"only if flag set","B","protocols/framed/database.go:237-273","MongoDB wire spec","flag usually unset by drivers for OP_MSG -> B")
r("WireGuard","udp","mac1 (BLAKE2s keyed with H(label||server pub))","mac1 over msg, 16 bytes","len-32",128,"K",0,"Y","N","-","WireGuard whitepaper","key is the responder public key: computable only if the responder key is known (per-server). Y with that key")
r("WebSocket","tcp","Sec-WebSocket-Accept","base64(SHA-1(key||GUID))","response header",160,"S",160,"N (server response)","A","engine parser not inspected","RFC 6455","needs the client's key from the request (earlier turn)")
r("BGP","tcp","16-byte marker","0xFF*16 + length","0",128,"Y",128,"Y","A","protocols/framed/routing.go:16","RFC 4271","constant: 128 bits; length closure also")
r("ZMTP","tcp","greeting constants","0xFF,.. 0x7F signature + 'NULL' mechanism + filler","0-63",400,"Y",64,"Y","A","-","ZMTP 3.x","signature bytes ~10 + mechanism string ~20 bytes const; ~400 const bits total in 64-byte greeting, effective >100")
r("SSH","tcp","KEXINIT length closure","packet_length, padding_length, name-list lengths nest","5+",40,"Y",24,"later turn","B","protocols/textroute/ssh.go:79","RFC 4253","banner is the first message; KEXINIT closure is second")
r("OpenVPN","udp/tcp","tls-auth HMAC / session id","8-byte session id, packet-id; HMAC 16/20/..","1, hmac",64,"K",0,"Y (session id random)","N","protocols/framed/routing.go:86-107","OpenVPN","HMAC needs shared key; session id echoed in ACK (S)")
r("IKEv2","udp","length closure + cookie","message length = datagram; payload next-types chain","24",32,"Y",32,"Y","B","protocols/framed/ikev2.go:209","RFC 7296","exact length closure + payload-chain well-formed")
r("DHCP","udp","magic cookie + options end","0x63825363 at 236; option 255 end","236",32,"Y",32,"Y","B","protocols/framed/datagram_services.go:251","RFC 2131","cookie 32 bits; DHCP also len fields")
r("Oracle TNS","tcp","packet length + checksums zero + byte-order marker","length, packet checksum 0, header checksum 0","0-8",32,"Y",32,"Y","B","protocols/framed/database.go:498","TNS","zero checksums are constant bits")
# ---- self-describing lengths / nested TLV
r("TLS","tcp","record length + handshake length + extension length nest","5-byte record hdr; hs len 24 bit; ext total len; each ext len","0-..",48,"Y",32,"Y","B","protocols/tlsx","RFC 8446","closure over record/handshake/extension lengths and list lengths: ~30+ bits for real ClientHello")
r("TDS","tcp","packet length + PRELOGIN option table offsets","option token, offset, length triplets","0-..",48,"Y",32,"Y","B","engine parser not inspected","MS-TDS","offset+length must tile the payload")
r("SMB1/2","tcp","NetBIOS length + header size","0x00+len24; 0xFF'SMB' or 0xFE'SMB'; StructureSize 64","4",64,"Y",56,"Y","A","protocols/framed/smb.go","MS-SMB2","32 bits magic + 16 bits StructureSize + length closure")
r("SNMP","udp","BER/DER closure","SEQUENCE len nests; version int; community; PDU tag/len","0..",48,"Y",24,"Y","B","engine parser not inspected","RFC 3416","BER definite-length closure; unconstrained community string")
r("LDAP","tcp","BER closure","SEQUENCE{INTEGER msgid, APPLICATION[0]}","0",32,"Y",24,"Y","B","-","RFC 4511","BER closure")
r("Kerberos","tcp/udp","DER closure + msg type tags","APPLICATION [10] AS-REQ, pvno 5","0",32,"Y",28,"Y","B","protocols/framed/kerberos.go","RFC 4120","TCP has 4-byte length prefix")
r("DNS","udp/tcp","header counts vs body","QDCOUNT etc must tile the body; name compression pointers","4-12",32,"Y",20,"Y","B","protocols/dnsx","RFC 1035","weak alone; counts must match parse")
r("MQTT","tcp","protocol name 'MQTT' + remaining-length varint","CONNECT: len(4) 'MQTT' level","2",48,"Y",48,"Y","A","-","MQTT 3.1.1","string 'MQTT' 32 bits + level + varint closure")
r("AMQP","tcp","protocol header","'AMQP' 0 0 9 1","0",64,"Y",64,"Y","A","-","AMQP 0-9-1","64 const bits")
r("RTMP","tcp","C0/C1 handshake","C0 version 3; C1 1536 bytes, zero field","0,5",64,"Y",40,"Y","B","-","RTMP spec","1537 bytes; zero field 4 bytes")
# ---- echoed IDs
r("DNS","udp","echoed transaction ID","16-bit ID","0",16,"S",16,"S","B","-","RFC 1035","request/response pair, needs both directions")
r("SNMP","udp","request-id","32-bit int","PDU",32,"S",32,"S","B","-","RFC 3416","echoed")
r("SMB2","tcp","MessageId","64-bit counter","24",64,"S",32,"S","B","-","MS-SMB2","monotonic")
r("NTP","udp","origin timestamp","server echoes client transmit ts","24",64,"S",64,"S","B","-","RFC 5905","needs request")
r("STUN","udp","transaction id","96 bits","8",96,"S",96,"S","B","-","RFC 8489","echoed in response")
r("TACACS+","tcp","session id","32-bit","4",32,"S",32,"S","B","-","RFC 8907","echoed")
r("OpenVPN","udp","remote session id","64-bit","ACK",64,"S",64,"S","B","-","OpenVPN","echoed in ACK")
r("DTLS","udp","HelloVerifyRequest cookie","echoed in ClientHello","after 1 RTT",128,"S",64,"S","B","-","RFC 6347","stateful")
# ---- MAC needing a key (not computable alone)
r("RADIUS","udp","Response Authenticator","MD5(code|id|len|reqAuth|attrs|secret)","4",128,"K",0,"N","N","-","RFC 2865","shared secret")
r("NTP","udp","MAC","key id + MD5/SHA1 digest","after 48",160,"K",0,"N","N","-","RFC 5905","symmetric key")
r("SMB2","tcp","Signature","HMAC-SHA256/CMAC","48",128,"K",0,"N","N","-","MS-SMB2","session key")
r("SNMPv3","udp","msgAuthenticationParameters","HMAC-MD5/SHA","-",96,"K",0,"N","N","-","RFC 3414","auth key")
fields=["family","transport","kind","field","offset","width_bits","computable_alone","info_bits","first_msg","grade","engine_checked","source","note"]
with open("headroom.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(fields); w.writerows(R)
from collections import Counter
c=Counter(x[9] for x in R); cc=Counter(x[6] for x in R)
json.dump({"rows":len(R),"grade":c,"computable":cc},open("headroom_summary.json","w"),indent=1)
print(len(R),c,cc)
