"""Input format `evo-input/1` and its conversion to the detector's session replay cases. Python 3.9, standard library only.

One input file is one flow, kept as raw application bytes so that M1's byte features and its delta debugging act on protocol bytes:

    byte 0       transport: b"T" (TCP) or b"U" (UDP)
    bytes 1..2   server port, big endian (0: none recorded; the synthesised flow then uses NEUTRAL_PORT)
    then records: direction b"C" (client to server) or b"S" (server to client), length (2 bytes, big endian), payload

A TCP payload is one direction's bytes in order (a turn longer than 65535 bytes is split over records). A UDP payload is one datagram.
`to_session_case` synthesises IPv4/Ethernet frames with a full TCP handshake (or plain UDP datagrams), correct checksums and sequence
numbers, so the detector's whole analyzer (tracker, both directions, engine, record layer) sees the flow, exactly as `replay` replays a
session case. The detector's identification does not depend on ports (they only feed the application layer's port-usage field).
A file that does not parse is reported as `None`, and the observer projects it as `!input`."""
import binascii
import struct

CLIENT_IP, SERVER_IP = (10, 77, 0, 2), (10, 77, 0, 1)
CLIENT_PORT, NEUTRAL_PORT = 40000, 40999
MAX_SEG = 1400


def encode(transport, records, server_port=0):
    """records: [(dir, bytes)] with dir "C" or "S". Returns the evo-input/1 bytes."""
    if transport not in ("tcp", "udp"):
        raise ValueError("transport must be tcp or udp")
    out = bytearray(b"T" if transport == "tcp" else b"U")
    out += struct.pack(">H", server_port & 0xFFFF)
    for d, payload in records:
        if d not in ("C", "S"):
            raise ValueError("direction must be C or S")
        payload = bytes(payload)
        if transport == "udp" and len(payload) > 0xFFFF:
            raise ValueError("datagram longer than 65535 bytes")
        for i in range(0, max(len(payload), 1), 0xFFFF):
            part = payload[i:i + 0xFFFF]
            if not part and payload:
                break
            out += d.encode() + struct.pack(">H", len(part)) + part
    return bytes(out)


def decode(data):
    """(transport, server_port, [(dir, bytes)]) or None when the bytes are not evo-input/1."""
    if len(data) < 3 or data[0:1] not in (b"T", b"U"):
        return None
    transport = "tcp" if data[0:1] == b"T" else "udp"
    port = struct.unpack(">H", data[1:3])[0]
    recs, i = [], 3
    while i < len(data):
        if i + 3 > len(data) or data[i:i + 1] not in (b"C", b"S"):
            return None
        n = struct.unpack(">H", data[i + 1:i + 3])[0]
        if i + 3 + n > len(data):
            return None
        recs.append((data[i:i + 1].decode(), data[i + 3:i + 3 + n]))
        i += 3 + n
    return transport, port, recs


def _csum(b):
    if len(b) % 2:
        b += b"\0"
    s = sum(struct.unpack("!%dH" % (len(b) // 2), b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def _ip(src, dst, proto, payload, ident):
    hdr = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident & 0xFFFF, 0x4000, 64, proto, 0, bytes(src), bytes(dst))
    hdr = hdr[:10] + struct.pack("!H", _csum(hdr)) + hdr[12:]
    return hdr + payload


def _eth(ip):
    return b"\x02\x00\x00\x00\x00\x01" + b"\x02\x00\x00\x00\x00\x02" + b"\x08\x00" + ip


def _tcp(src, dst, sp, dp, seq, ack, flags, payload):
    hdr = struct.pack("!HHIIBBHHH", sp, dp, seq & 0xFFFFFFFF, ack & 0xFFFFFFFF, 5 << 4, flags, 65535, 0, 0)
    pseudo = struct.pack("!4s4sBBH", bytes(src), bytes(dst), 0, 6, len(hdr) + len(payload))
    c = _csum(pseudo + hdr + payload)
    return hdr[:16] + struct.pack("!H", c) + hdr[18:] + payload


def _udp(src, dst, sp, dp, payload):
    hdr = struct.pack("!HHHH", sp, dp, 8 + len(payload), 0)
    pseudo = struct.pack("!4s4sBBH", bytes(src), bytes(dst), 0, 17, 8 + len(payload))
    c = _csum(pseudo + hdr + payload) or 0xFFFF
    return hdr[:6] + struct.pack("!H", c) + payload


# OBS-1 step B (dev-only opt-in): session options (tcp_hint, udp_hint, fingerprints, ...) of inputs taken from frozen config/hint
# parity cases, by input id. The adapter fills it only with its replay_options flag on; empty, every case is byte-identical.
REPLAY_OPTIONS = {}


def to_session_case(case_id, data, label=None):
    """A `session` replay case for one evo-input/1 file, or None when it does not parse."""
    dec = decode(data)
    if dec is None:
        return None
    transport, port, recs = dec
    sport = port or NEUTRAL_PORT
    C, S = (CLIENT_IP, CLIENT_PORT), (SERVER_IP, sport)
    frames, t, ident = [], 0.0, 1

    def emit(raw):
        nonlocal t, ident
        frames.append({"frame": binascii.hexlify(_eth(raw)).decode(), "linktype": 1, "t": round(t, 6)})
        t += 0.001
        ident += 1

    if transport == "tcp":
        cseq, sseq = 1000, 9000
        emit(_ip(C[0], S[0], 6, _tcp(C[0], S[0], C[1], S[1], cseq, 0, 0x02, b""), ident))
        emit(_ip(S[0], C[0], 6, _tcp(S[0], C[0], S[1], C[1], sseq, cseq + 1, 0x12, b""), ident))
        cseq += 1
        sseq += 1
        emit(_ip(C[0], S[0], 6, _tcp(C[0], S[0], C[1], S[1], cseq, sseq, 0x10, b""), ident))
        for d, payload in recs:
            for i in range(0, len(payload), MAX_SEG):
                seg = payload[i:i + MAX_SEG]
                if d == "C":
                    emit(_ip(C[0], S[0], 6, _tcp(C[0], S[0], C[1], S[1], cseq, sseq, 0x18, seg), ident))
                    cseq += len(seg)
                else:
                    emit(_ip(S[0], C[0], 6, _tcp(S[0], C[0], S[1], C[1], sseq, cseq, 0x18, seg), ident))
                    sseq += len(seg)
        emit(_ip(C[0], S[0], 6, _tcp(C[0], S[0], C[1], S[1], cseq, sseq, 0x11, b""), ident))
    else:
        for d, payload in recs:
            if d == "C":
                emit(_ip(C[0], S[0], 17, _udp(C[0], S[0], C[1], S[1], payload), ident))
            else:
                emit(_ip(S[0], C[0], 17, _udp(S[0], C[0], S[1], C[1], payload), ident))
    case = {"id": case_id, "kind": "session", "finish": "eof", "options": dict(REPLAY_OPTIONS.get(case_id) or {}), "packets": frames}
    if label is not None:
        case["label"] = label
    return case


# ---- classic pcap reading (traffic-lab sessions) ----

def read_pcap(path):
    """[(t, linktype, frame bytes)] from a classic pcap file (either byte order, micro or nano seconds)."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 24:
        raise ValueError("short pcap")
    magic = data[:4]
    if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
        e = "<"
    elif magic in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        e = ">"
    else:
        raise ValueError("not a classic pcap")
    nano = magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")
    link = struct.unpack(e + "I", data[20:24])[0]
    out, i = [], 24
    while i + 16 <= len(data):
        sec, frac, incl, _ = struct.unpack(e + "IIII", data[i:i + 16])
        i += 16
        out.append((sec + frac / (1e9 if nano else 1e6), link, data[i:i + incl]))
        i += incl
    return out


def _l3(link, frame):
    if link == 1 and len(frame) >= 14:
        et = struct.unpack("!H", frame[12:14])[0]
        return frame[14:] if et == 0x0800 else None
    if link == 113 and len(frame) >= 16:
        return frame[16:] if struct.unpack("!H", frame[14:16])[0] == 0x0800 else None
    if link == 0 and len(frame) >= 4:
        return frame[4:] if frame[:4] in (b"\x02\x00\x00\x00", b"\x00\x00\x00\x02") else None
    if link in (101, 228):
        return frame
    return None


def pcap_to_input(path, client_side=None):
    """evo-input/1 bytes for the first IPv4 TCP or UDP flow of a pcap (application bytes per direction, in capture order; TCP
    retransmissions are dropped by sequence number). client_side "ip:port" names the client; otherwise the sender of the first
    SYN, or of the first datagram, is the client. Returns None when the capture has no IPv4 TCP/UDP payload flow."""
    pkts = []
    for _, link, fr in read_pcap(path):
        ip = _l3(link, fr)
        if ip is None or len(ip) < 20 or ip[0] >> 4 != 4:
            continue
        ihl = (ip[0] & 15) * 4
        tot = struct.unpack("!H", ip[2:4])[0]
        proto = ip[9]
        src, dst = ".".join(map(str, ip[12:16])), ".".join(map(str, ip[16:20]))
        l4 = ip[ihl:tot] if tot >= ihl else ip[ihl:]
        if proto == 6 and len(l4) >= 20:
            sp, dp, seq = struct.unpack("!HHI", l4[:8])
            off = (l4[12] >> 4) * 4
            pkts.append(("tcp", (src, sp), (dst, dp), l4[13], seq, l4[off:]))
        elif proto == 17 and len(l4) >= 8:
            sp, dp = struct.unpack("!HH", l4[:4])
            pkts.append(("udp", (src, sp), (dst, dp), 0, 0, l4[8:]))
    if not pkts:
        return None
    client = None
    if client_side:
        h, _, p = client_side.rpartition(":")
        client = (h, int(p))
    else:
        syn = [p for p in pkts if p[0] == "tcp" and p[3] & 0x02 and not p[3] & 0x10]
        client = syn[0][1] if syn else pkts[0][1]
    first = next((p for p in pkts if client in (p[1], p[2])), None)
    if first is None:
        return None
    transport = first[0]
    server = first[2] if first[1] == client else first[1]
    recs, seen = [], {}
    for tr, a, b, flags, seq, payload in pkts:
        if tr != transport or {a, b} != {client, server} or not payload:
            continue
        d = "C" if a == client else "S"
        if tr == "tcp":
            key = (d, seq)
            if key in seen:
                continue
            seen[key] = True
        if recs and recs[-1][0] == d and tr == "tcp":
            recs[-1] = (d, recs[-1][1] + payload)
        else:
            recs.append((d, payload))
    if not recs:
        return None
    return encode(transport, recs, server[1])
