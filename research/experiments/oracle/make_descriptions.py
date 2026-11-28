#!/usr/bin/env python3
"""Spec-derived descriptions for the 52-protocol frame (T_strict) plus a small deep-offset dev set.

Written from public protocol specifications as I know them, WITHOUT looking at any capture bytes for these protocols
(the dev corpus was only used to measure, after this file was frozen). Each entry carries a confidence (high/medium) and the
specification it comes from; protocols I cannot state a constant for with confidence are listed in SKIPPED with the reason.
A wrong description shows up as low recall, which is itself a finding about spec-derived rules, not a defect of the mechanism.
"""
import json, sys

def const(h, off=None, **kw):
    d = {"kind": "const", "hex": h}
    if off is not None: d["offset"] = off
    d.update(kw); return d
def any_(n, off=None):
    d = {"kind": "any", "length": n}
    if off is not None: d["offset"] = off
    return d
def enum(vals, w, off, endian="be"): return {"kind": "enum", "width": w, "endian": endian, "offset": off, "values": vals}
def lenof(off, w, c, endian="be"): return {"kind": "length_of", "width": w, "endian": endian, "offset": off, "c": c}
def mask(off, w, m, v, endian="be"): return {"kind": "mask", "width": w, "endian": endian, "offset": off, "mask": m, "value": v}
def rng(off, w, lo, hi, endian="be"): return {"kind": "range", "width": w, "endian": endian, "offset": off, "lo": lo, "hi": hi}
def win(h, a, b): return {"kind": "window", "hex": h, "window": [a, b]}
def asc(s): return s.encode().hex()

P = []   # (label, transport, confidence, source, messages)
def add(label, transport, conf, source, *messages): P.append((label, transport, conf, source, list(messages)))
def msg(name, fields, length=None, observable=False): return {"name": name, "message_length": length, "length_is_observable": observable, "fields": fields}

add("BITCOIN", "tcp", "high", "Bitcoin protocol documentation, message header: magic, 12-byte command",
    msg("version", [enum([0xf9beb4d9, 0x0b110907, 0xfabfb5da, 0xdab5bffa], 4, 0), const(asc("version") + "0000000000", 4)]))
add("BJNP", "udp", "high", "Canon BJNP header, ASCII magic BJNP", msg("hdr", [const(asc("BJNP"), 0)]))
add("CAPWAP", "udp", "medium", "RFC 5415 section 4.3: preamble version/type byte, HLEN field",
    msg("ctl", [enum([0x00, 0x01], 1, 0), mask(1, 1, 0xf8, 0x10)]))
add("CiscoSkinny", "tcp", "medium", "Skinny (SCCP) message layout: data length, header version, message id (little-endian)",
    msg("sccp", [lenof(0, 4, 4, "le"), enum([0x00000000, 0x00000010, 0x00000011, 0x00000012, 0x00000013, 0x00000014, 0x00000015, 0x00000016], 4, 4, "le")]))
add("DICOM", "tcp", "high", "DICOM PS3.8 A-ASSOCIATE-RQ PDU: type 1, reserved 0, length, protocol version 1",
    msg("assoc-rq", [const("0100", 0), lenof(2, 4, 6), const("0001", 6)]))
add("DLEP", "udp", "medium", "RFC 8175 section 11.1: signal prefix DLEP, signal type, length",
    msg("signal", [const(asc("DLEP"), 0), enum([1, 2], 2, 4)]))
add("Elasticsearch", "tcp", "high", "Elasticsearch transport header: ES marker and 4-byte length of the rest",
    msg("hdr", [const(asc("ES"), 0), lenof(2, 4, 6)]))
add("FIX", "tcp", "high", "FIX tag-value: 8=FIX.x as the first field, 9=BodyLength second",
    msg("logon", [const(asc("8=FIX."), 0), win("01393d", 8, 14)]))
add("Gnutella", "tcp", "high", "Gnutella 0.6 handshake: GNUTELLA CONNECT/0.",
    msg("connect", [const(asc("GNUTELLA CONNECT/0."), 0)]))
add("Gnutella", "udp", "medium", "Gnutella2 UDP datagram header: GND marker",
    msg("gnd", [const(asc("GND"), 0)]))
add("H323", "tcp", "medium", "RFC 1006/TPKT: version 3, reserved 0, length including header; Q.931 protocol discriminator 8",
    msg("q931", [const("0300", 0), lenof(2, 2, 0), const("08", 4)]))
add("HAProxy", "tcp", "high", "PROXY protocol v1: 'PROXY TCP'",
    msg("v1", [const(asc("PROXY TCP"), 0)]),
    msg("v2", [const("0d0a0d0a000d0a515549540a", 0), enum([0x20, 0x21], 1, 12)]))
add("HART-IP", "tcp", "medium", "HART-IP header: version 1, message type, message id, status, sequence, byte count",
    msg("hdr", [const("01", 0), enum([0, 1, 2, 3], 1, 1), enum([0, 1, 2, 3, 4], 1, 2), lenof(6, 2, 0)]))
add("HART-IP", "udp", "medium", "HART-IP header (same layout over UDP)",
    msg("hdr", [const("01", 0), enum([0, 1, 2, 3], 1, 1), enum([0, 1, 2, 3, 4], 1, 2), lenof(6, 2, 0)]))
add("HL7", "tcp", "high", "HL7 v2 MLLP: <VT> then an MSH segment with the standard encoding characters",
    msg("mllp", [const("0b" + asc("MSH|^~\\&|"), 0)]),
    msg("bare", [const(asc("MSH|^~\\&|"), 0)]))
add("HSRP", "udp", "medium", "RFC 2281: version 0, opcode 0..2, state, 20-byte message",
    msg("hello", [const("00", 0), enum([0, 1, 2], 1, 1), enum([0, 1, 2, 4, 8, 16], 1, 2)], 20, True))
add("HiSLIP", "tcp", "high", "HiSLIP header: HS prefix, 16-byte header",
    msg("hdr", [const(asc("HS"), 0), any_(14)]))
add("IEC62056", "tcp", "medium", "IEC 62056-47 wrapper: version 1, source and destination wPort, length of the APDU",
    msg("wrapper", [const("0001", 0), any_(4, 2), lenof(6, 2, 8)]))
add("IEC62056", "udp", "medium", "IEC 62056-47 wrapper over UDP",
    msg("wrapper", [const("0001", 0), any_(4, 2), lenof(6, 2, 8)]))
add("IEEE-C37118", "tcp", "medium", "IEEE C37.118.2 frame: sync 0xAA, frame type and version, frame size",
    msg("frame", [const("aa", 0), enum([0x01, 0x11, 0x21, 0x31, 0x41, 0x51, 0x02, 0x12, 0x22, 0x32, 0x42, 0x52], 1, 1), lenof(2, 2, 0)]))
add("IEEE-C37118", "udp", "medium", "IEEE C37.118.2 frame over UDP",
    msg("frame", [const("aa", 0), enum([0x01, 0x11, 0x21, 0x31, 0x41, 0x51, 0x02, 0x12, 0x22, 0x32, 0x42, 0x52], 1, 1), lenof(2, 2, 0)]))
add("KNXnet_IP", "tcp", "high", "KNXnet/IP header: length 6, version 0x10, service type, total length",
    msg("hdr", [const("0610", 0), enum([0x0201, 0x0202, 0x0203, 0x0204, 0x0205, 0x0206, 0x0207, 0x0208, 0x0209, 0x0310, 0x0311, 0x0420, 0x0421, 0x0530, 0x0531], 2, 2), lenof(4, 2, 0)]))
add("KNXnet_IP", "udp", "high", "KNXnet/IP header over UDP",
    msg("hdr", [const("0610", 0), enum([0x0201, 0x0202, 0x0203, 0x0204, 0x0205, 0x0206, 0x0207, 0x0208, 0x0209, 0x0310, 0x0311, 0x0420, 0x0421, 0x0530, 0x0531], 2, 2), lenof(4, 2, 0)]))
add("LDP", "tcp", "medium", "RFC 5036 PDU header: version 1, PDU length excluding the first 4 bytes, 6-byte LDP identifier",
    msg("pdu", [const("0001", 0), lenof(2, 2, 4)]))
add("LDP", "udp", "medium", "RFC 5036 PDU header over UDP (hello)",
    msg("pdu", [const("0001", 0), lenof(2, 2, 4)]))
add("MELSEC", "tcp", "medium", "MELSEC MC protocol binary frames: subheader 5000/D000 (3E) or 5400/D400 (4E)",
    msg("mc", [enum([0x5000, 0xd000, 0x5400, 0xd400], 2, 0)]))
add("MELSEC", "udp", "medium", "MELSEC MC protocol over UDP",
    msg("mc", [enum([0x5000, 0xd000, 0x5400, 0xd400], 2, 0)]))
add("MGCP", "udp", "medium", "RFC 3435: command line ends with the protocol version 'MGCP 1.0'",
    msg("cmd", [rng(0, 1, 65, 90), win(asc("MGCP 1"), 10, 80)]))
add("Monero", "tcp", "medium", "Levin header: 8-byte signature 0x0101010101012101 (little-endian bytes 01 21 01 ...)",
    msg("levin", [const("0121010101010101", 0)]))
add("Munin", "tcp", "medium", "Munin node protocol client commands",
    msg("cap", [const(asc("cap multigraph"), 0)]), msg("list", [const(asc("list"), 0)]))
add("NAT-PMP", "udp", "high", "RFC 6886: version 0, opcode 0 (public address) or 1/2 (map), 2 or 12 byte request",
    msg("req", [const("00", 0), enum([0, 1, 2], 1, 1)], [2, 12], True))
add("RMCP", "udp", "high", "RMCP header: version 6, reserved, sequence 0xFF, class 6 (ASF) or 7 (IPMI)",
    msg("hdr", [const("0600ff", 0), enum([6, 7], 1, 3)]))
add("RX", "udp", "medium", "Rx packet header (28 bytes): packet type 1..13, security index 0..3",
    msg("hdr", [rng(20, 1, 1, 13), rng(23, 1, 0, 3)], [28, 1500], True))
add("SOMEIP", "udp", "high", "SOME/IP header: length counts from the request id, protocol version 1, message type",
    msg("hdr", [lenof(4, 4, 8), const("01", 12), enum([0x00, 0x01, 0x02, 0x40, 0x41, 0x80, 0x81], 1, 14)]))
add("SOMEIP", "tcp", "high", "SOME/IP header over TCP",
    msg("hdr", [lenof(4, 4, 8), const("01", 12), enum([0x00, 0x01, 0x02, 0x40, 0x41, 0x80, 0x81], 1, 14)]))
add("Service_Location_Protocol", "udp", "high", "RFC 2608 SLPv2 header: version 2, function id 1..11, reserved flag bits zero",
    msg("hdr", [const("02", 0), rng(1, 1, 1, 11), mask(5, 2, 0x1fff, 0)]))
add("TINC", "tcp", "medium", "Tinc meta protocol: ID request is '0 <name> 17.x'",
    msg("id", [const("3020", 0), win(asc("17."), 3, 80)]))
add("TRDP", "udp", "medium", "IEC 61375-2-3: sequence counter, protocol version 0x0100, message type (two ASCII letters)",
    msg("hdr", [const("0100", 4), enum([0x5064, 0x5072, 0x5070, 0x4d6e, 0x4d72, 0x4d70, 0x4d71, 0x4d63, 0x4d65], 2, 6)]))
add("Teredo", "udp", "medium", "RFC 4380: origin indication 0x0000 or authentication 0x0001 header",
    msg("hdr", [enum([0x0000, 0x0001], 2, 0)]))
add("Thrift", "tcp", "high", "Thrift binary protocol, strict write: 0x80 0x01 0x00 then message type 1..4",
    msg("binary", [const("800100", 0), enum([1, 2, 3, 4], 1, 3)]))
add("Usenet", "tcp", "medium", "NNTP RFC 3977 client commands",
    msg("mode", [const(asc("MODE READER"), 0)]), msg("caps", [const(asc("CAPABILITIES"), 0)]))
add("WSD", "udp", "medium", "WS-Discovery: SOAP 1.2 envelope over UDP",
    msg("soap", [const("3c", 0), win(asc("soap-e"), 20, 276)]))
add("Zabbix", "tcp", "high", "Zabbix protocol header: ZBXD then flags byte 1",
    msg("hdr", [const(asc("ZBXD") + "01", 0)]))
add("collectd", "udp", "medium", "collectd binary protocol: part type (host/time/plugin/signature/encryption), part length",
    msg("part", [enum([0x0000, 0x0001, 0x0002, 0x0100, 0x0200, 0x0210], 2, 0), rng(2, 2, 5, 1452)]))
add("ATG", "tcp", "medium", "Veeder-Root TLS-350 serial commands: SOH then a function class letter",
    msg("cmd", [const("01", 0), enum([0x49, 0x53, 0x52, 0x43], 1, 1)]))
add("BFCP", "udp", "medium", "RFC 8855 common header: version 1 in the top 3 bits, primitive 1..18",
    msg("hdr", [mask(0, 1, 0xe0, 0x20), rng(1, 1, 1, 18)]))
add("BFCP", "tcp", "medium", "RFC 8855 common header over TCP",
    msg("hdr", [mask(0, 1, 0xe0, 0x20), rng(1, 1, 1, 18)]))

SKIPPED = {
 "ANSI_C1222": "ASN.1 application context OID bytes not stated with confidence",
 "Controller_Area_Network": "no public wire constant for the encapsulation seen in test traffic",
 "DNScrypt": "client magic comes from the provider certificate, not a protocol constant",
 "DLEP/tcp": "TCP messages carry only a type and length; nothing constant",
 "ETHEREUM": "RLPx handshake and discovery have no fixed prefix I can state",
 "GLBP": "header layout not recalled with confidence",
 "HP_VIRTGRP": "no public specification",
 "LISP": "flag-bit layout not recalled with confidence",
 "Lustre": "no public wire constant recalled",
 "Mikrotik": "MNDP layout not recalled with confidence",
 "RSH": "first message is port digits and user names, no constant",
 "RipeAtlas": "no public wire constant recalled",
 "Softether": "no public specification",
 "TriStation": "no public specification",
 "UFTP": "header layout not recalled with confidence",
}

# Deep-offset dev rules (atoms at offset 64 or beyond), from public specs, for the null-conservatism diagnostic only.
DEEP = []
def deep(label, transport, conf, source, *messages): DEEP.append((label, transport, conf, source, list(messages)))
deep("DHCP", "udp", "high", "RFC 2131: op 1 or 2, htype 1, magic cookie 63 82 53 63 at offset 236",
     msg("bootp", [enum([1, 2], 1, 0), const("01", 1), const("63825363", 236)]))
deep("SMB2", "tcp", "high", "MS-SMB2 over NetBIOS session service: type 0, 0xFE 'SMB' at 4, header StructureSize 64 at 8, Negotiate StructureSize 36 at 68",
     msg("negotiate", [const("00", 0), const("fe534d42", 4), const("4000", 8), const("2400", 68)]))
deep("DNSSEC-EDNS", "udp", "medium", "RFC 6891 OPT record: additional count 1 and an OPT RR (type 41) near the end of a short query (from_end)",
     msg("opt", [{"kind": "const", "hex": "0029", "offset": 11, "from_end": True}]))

def build(entries):
    out = {}
    for label, transport, conf, source, msgs in entries:
        out.setdefault((label, transport), []).append((conf, source, msgs))
    return out

def desc_for(label, transport, entries):
    msgs = []
    for conf, source, ms in entries:
        msgs += ms
    return {"protocols": [{"protocol": label, "transport": transport, "direction": "c2s", "messages": msgs}]}

if __name__ == "__main__":
    import os
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    notes = []
    for tag, entries in (("frame", P), ("deep", DEEP)):
        for (label, transport), es in sorted(build(entries).items()):
            fn = f"{tag}__{label}__{transport}.json"
            json.dump(desc_for(label, transport, es), open(os.path.join(out, fn), "w"), indent=1)
            notes.append({"file": fn, "set": tag, "protocol": label, "transport": transport, "confidence": [e[0] for e in es], "source": [e[1] for e in es]})
    json.dump({"described": notes, "skipped": SKIPPED}, open(os.path.join(out, "INDEX.json"), "w"), indent=1)
    frame = sorted({p[0] for p in P})
    print("frame protocols described:", len(frame), "of 52;", "skipped", len(SKIPPED), "(DLEP tcp counted separately)")
