#!/usr/bin/env python3
"""DRAFT v1 (frozen only when ORACLE_STUN_V1_FREEZE.md is merged): RFC 3489 structural oracle for classic STUN datagrams. Falsifier-owned.
Python 3.9, standard library only.  Written from RFC 3489 and the theorist's specification (IKE_STUN_STRUCTURAL_ORACLE_SPEC.md) only; every [V] item was
checked against the RFC text (ORACLE_IKE_STUN_CONFIRMATIONS.md).  No D0 source value, lab session, candidate or companion was looked at.
  python3 stun_structural_oracle_v1.py --self-test
classify(p) -> 'valid_target' | 'invalid' | 'valid_other';  free_bits(p) -> per-byte int, bit set = that bit is FREE.
Rules (RFC 3489 section 11 in brackets):
  header  20 bytes; message type one of the six classic types [11.1], else invalid.  0x0001 request, 0x0101 response, 0x0111 error response -> gain-eligible;
          0x0002, 0x0102, 0x0112 (Shared Secret) -> valid_other (S-D1).  Bytes 4 to 7 equal to 0x2112A442 (the RFC 5389 cookie) -> valid_other, decided right after the length check, before any attribute rule (an RFC 5389 message must not come out invalid).
          Message Length = datagram length - 20 [11.1], else invalid.  A length that is not a multiple of 4 -> valid_other (RFC 3489 does not require it for the whole
          message: only USERNAME, PASSWORD, the ERROR-CODE reason phrase and UNKNOWN-ATTRIBUTES are required to be multiples of 4; S-D2).
  attributes TLV (type 2, length 2, value), packed with no padding: no overrun, closing exactly [11.2].  Unknown types are valid (S-D3).
          MAPPED-ADDRESS 1, RESPONSE-ADDRESS 2, SOURCE-ADDRESS 4, CHANGED-ADDRESS 5, REFLECTED-FROM 11: value exactly 8 octets (reserved byte, family, port,
          IPv4 address) [11.2.1]; family byte other than 1 -> valid_other (the project is IPv4 only); the reserved byte, port and address are free.
          CHANGE-REQUEST 3: exactly 4 octets, all bits free.  USERNAME 6 and PASSWORD 7: length a multiple of 4 [11.2.6, 11.2.7].  MESSAGE-INTEGRITY 8: exactly 20
          octets and the last attribute [11.2.8].  ERROR-CODE 9: at least 4 octets, a multiple of 4 [11.2.9]; a class (hundreds digit) outside 1..6 -> valid_other.
          UNKNOWN-ATTRIBUTES 10: a multiple of 4 [11.2.10].
  mandatory (Table 2): a Binding Response needs MAPPED-ADDRESS, else invalid; SOURCE-ADDRESS or CHANGED-ADDRESS missing -> valid_other; a Binding Error
          Response needs ERROR-CODE, else invalid.  Attributes not applicable to a message type are ignored by receivers [11.2], so they are free.
"""
import struct, sys

CLASSIC = {0x0001, 0x0101, 0x0111}
SHARED = {0x0002, 0x0102, 0x0112}
ADDR = {0x0001, 0x0002, 0x0004, 0x0005, 0x000B}
COOKIE = bytes([0x21, 0x12, 0xA4, 0x42])


def _attrs(p):
    out, pos = [], 20
    while pos < len(p):
        if pos + 4 > len(p): return None
        t, ln = struct.unpack('>HH', p[pos:pos + 4])
        if pos + 4 + ln > len(p): return None
        out.append((t, pos, ln)); pos += 4 + ln
    return out


def classify(p):
    p = bytes(p)
    if len(p) < 20: return 'invalid'
    mt = struct.unpack('>H', p[0:2])[0]
    if mt not in CLASSIC and mt not in SHARED: return 'invalid'
    if struct.unpack('>H', p[2:4])[0] != len(p) - 20: return 'invalid'
    if mt in SHARED or p[4:8] == COOKIE: return 'valid_other'         # RFC 5389 messages and Shared Secret messages are outside the classic scope: no classic attribute rule applies
    attrs = _attrs(p)
    if attrs is None: return 'invalid'
    other = False
    seen = set()
    for i, (t, pos, ln) in enumerate(attrs):
        seen.add(t)
        if t in ADDR:
            if ln != 8: return 'invalid'
            if p[pos + 5] != 1: other = True
        elif t == 0x0003 and ln != 4: return 'invalid'
        elif t in (0x0006, 0x0007) and ln % 4: return 'invalid'
        elif t == 0x0008 and (ln != 20 or i != len(attrs) - 1): return 'invalid'
        elif t == 0x0009:
            if ln < 4 or ln % 4: return 'invalid'
            if not 1 <= (p[pos + 6] & 7) <= 6: other = True
        elif t == 0x000A and ln % 4: return 'invalid'
    if mt == 0x0101 and 0x0001 not in seen: return 'invalid'
    if mt == 0x0111 and 0x0009 not in seen: return 'invalid'
    if (len(p) - 20) % 4: return 'valid_other'
    if mt == 0x0101 and not {0x0004, 0x0005} <= seen: other = True
    return 'valid_other' if other else 'valid_target'


def free_bits(p):
    p = bytes(p); m = [0] * len(p)
    if classify(p) != 'valid_target': return m
    for i in range(8, 20): m[i] = 0xFF                    # transaction id bytes 8 to 19; bytes 4 to 7 are constrained (one bit away from the RFC 5389 cookie the class changes)
    for t, pos, ln in _attrs(p):
        v = pos + 4
        if t in ADDR:
            m[v] = 0xFF
            for i in range(v + 2, v + 8): m[i] = 0xFF     # port and address; the family byte (v+1) is constrained
        elif t in (0x0003, 0x0006, 0x0007, 0x0008, 0x000A) or t not in (0x0001, 0x0002, 0x0004, 0x0005, 0x000B, 0x0009):
            for i in range(v, v + ln): m[i] = 0xFF
        elif t == 0x0009:
            m[v] = m[v + 1] = 0xFF; m[v + 2] = 0xF8; m[v + 3] = 0xFF   # reserved bits and the number; the class bits are constrained
            for i in range(v + 4, v + ln): m[i] = 0xFF                 # reason phrase
    return m


def _attr(t, v): return struct.pack('>HH', t, len(v)) + v
def _addr(fam=1): return _attr(1, bytes([0, fam]) + bytes(6))
def _msg(mt, attrs=b'', tid=bytes(range(1, 17))):
    return struct.pack('>HH', mt, len(attrs)) + tid + attrs


def self_test():
    addr = lambda t: _attr(t, bytes([0, 1, 0x0D, 0x96, 10, 0, 0, 1]))
    req = _msg(0x0001)
    assert classify(req) == 'valid_target'
    assert classify(_msg(0x0001, _attr(3, bytes(4)) + _attr(6, b'user') + _attr(8, bytes(20)))) == 'valid_target'
    resp = _msg(0x0101, addr(1) + addr(4) + addr(5)); assert classify(resp) == 'valid_target'
    err = _msg(0x0111, _attr(9, bytes([0, 0, 4, 20]) + b'Unau' + b'thor')); assert classify(err) == 'valid_target', classify(err)
    assert classify(_msg(0x0101, addr(1) + addr(4))) == 'valid_other' and classify(_msg(0x0101, addr(4) + addr(5))) == 'invalid'
    assert classify(_msg(0x0111, addr(1))) == 'invalid'
    for mt in (0x0002, 0x0102, 0x0112): assert classify(_msg(mt)) == 'valid_other'
    assert classify(_msg(0x0003)) == 'invalid' and classify(_msg(0x4001)) == 'invalid' and classify(_msg(0x0011)) == 'invalid'
    assert classify(_msg(0x0001, tid=COOKIE + bytes(12))) == 'valid_other'
    for tid in (bytes(16), bytes([255]) * 16, bytes(range(16)), b'A' * 16, bytes(4) + bytes(12)): assert classify(_msg(0x0001, tid=tid)) == 'valid_target'
    one_off = bytes([0x21, 0x12, 0xA4, 0x43]) + bytes(12); assert classify(_msg(0x0001, tid=one_off)) == 'valid_target' and all(free_bits(_msg(0x0001, tid=one_off))[i] == 0 for i in range(4, 8))
    # RFC 5389 messages are valid_other whatever their attributes (the three probes of the theorist's review)
    ck = lambda body: _msg(0x0001, body, tid=COOKIE + bytes(12))
    assert classify(ck(_attr(6, b'abc') + bytes(1) + _attr(8, bytes(20)) + _attr(0x8028, bytes(4)))) == 'valid_other'
    assert classify(_msg(0x0101, _attr(0x0020, bytes(8)), tid=COOKIE + bytes(12))) == 'valid_other'
    assert classify(_msg(0x0101, _attr(1, bytes([0, 2]) + bytes(18)), tid=COOKIE + bytes(12))) == 'valid_other'
    assert classify(_msg(0x0101, _attr(1, bytes([0, 2]) + bytes(18)))) == 'invalid'          # without the cookie a 20-octet mapped address is not classic
    assert classify(ck(b'\x00\x01\x00\xff')) == 'valid_other'                                   # broken TLV after the cookie: still outside the classic scope
    # lengths
    assert classify(req + b'\\0') == 'invalid' and classify(req[:19]) == 'invalid'
    b = bytearray(req); b[3] = 4; assert classify(bytes(b)) == 'invalid'
    assert classify(_msg(0x0001, _attr(0xC001, b'x'))) == 'valid_other'                              # message length 5 is not a multiple of 4
    assert classify(_msg(0x0001, _attr(0xC001, b'xyzw') + _attr(0xC002, b''))) == 'valid_target'      # unknown types are valid
    assert classify(_msg(0x0001, _attr(0x0001, bytes(8)))) == 'valid_other'                           # family byte 0: neutral
    # boundary pairs on constrained lengths
    assert classify(_msg(0x0001, _attr(0x0003, bytes(4)))) == 'valid_target' and classify(_msg(0x0001, _attr(0x0003, bytes(8)))) == 'invalid'
    assert classify(_msg(0x0101, _attr(1, bytes([0, 1]) + bytes(6)))) == 'valid_other' and classify(_msg(0x0101, _attr(1, bytes([0, 1]) + bytes(10)))) == 'invalid'
    assert classify(_msg(0x0001, _attr(8, bytes(20)))) == 'valid_target' and classify(_msg(0x0001, _attr(8, bytes(24)))) == 'invalid'
    assert classify(_msg(0x0001, _attr(8, bytes(20)) + _attr(6, b'abcd'))) == 'invalid'                # integrity not last
    assert classify(_msg(0x0001, _attr(6, b'abcd'))) == 'valid_target' and classify(_msg(0x0001, _attr(6, b'abcde' + bytes(3)))) == 'valid_target'
    assert classify(_msg(0x0001, _attr(6, b'abc'))) == 'invalid' and classify(_msg(0x0001, _attr(7, b'abcde'))) == 'invalid'
    assert classify(_msg(0x0001, _attr(0xA, bytes(4)))) == 'valid_target' and classify(_msg(0x0001, _attr(0xA, bytes(6)))) == 'invalid'
    assert classify(_msg(0x0111, _attr(9, bytes(3)))) == 'invalid' and classify(_msg(0x0111, _attr(9, bytes(6)))) == 'invalid'
    assert classify(_msg(0x0111, _attr(9, bytes([0, 0, 0, 5])))) == 'valid_other'                       # class 0: neutral
    assert classify(_msg(0x0111, _attr(9, bytes([0, 0, 7, 5])))) == 'valid_other'                       # class 7: neutral
    b = bytearray(_msg(0x0001, _attr(6, b'abcd'))); b[23] = 200; assert classify(bytes(b)) == 'invalid'   # attribute overruns
    # free bits: every free bit may take either value
    for m in (req, resp, err, _msg(0x0001, _attr(3, bytes(4)) + _attr(6, b'user') + _attr(8, bytes(20)) ), _msg(0x0001, _attr(0xC001, b'xyzw'))):
        fb = free_bits(m); assert classify(m) == 'valid_target' and len(fb) == len(m)
        for i, mask in enumerate(fb):
            for bit in range(8):
                if mask >> bit & 1:
                    q = bytearray(m); q[i] ^= 1 << bit
                    assert classify(bytes(q)) == 'valid_target', (i, bit)
    print('stun_structural_oracle_v1 self-test ok')


if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
