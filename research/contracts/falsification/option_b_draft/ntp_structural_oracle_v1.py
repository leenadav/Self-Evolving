#!/usr/bin/env python3
"""FROZEN v1 (decisions D1 to D4 approved by Lee, 2026-11-29 04:16 UTC; the hash is in ORACLE_V1_FREEZE.md): RFC 5905 structural oracle for NTP client packets, with a free-field mask.  Falsifier-owned.
Python 3.9, standard library only.  Written from RFC 5905 section 7.3 and the layouts below only: no candidate and no hidden case was
looked at, and the old hidden companion is not used.  Scope: the three layouts {48, 68, 72} (no extension fields).
  python3 ntp_structural_oracle_v1.py --self-test

classify(payload) -> one of
  'valid_client'   structurally valid NTP client request in scope: a detector that is correct about NTP MUST identify it as ntp
  'invalid'        not a valid NTP client request: a detector MUST NOT identify it as ntp (negative)
  'valid_other'    a valid NTP packet of another mode or an out-of-scope layout: neutral (see PLAN, decision D2)
Fields (offsets in bytes, RFC 5905 fig. 8):          rule
  0  LI(2) VN(3) Mode(3)    LI any 0..3; VN in 1..4; Mode == 3 for a client request (modes 1,2,4,5 -> valid_other; 0,6,7 -> invalid)
  1  Stratum                0..16 (17..255 reserved -> invalid)
  2  Poll (signed)          0..17 (the RFC's operating range is 3..17 and clients send 0 in a first request, so 0 is allowed); else invalid
  3  Precision (signed)     <= 0 (a positive precision is a clock tick of 2 s or more: invalid for any host)
  4..7   Root Delay         FREE (any 32-bit 16.16 value)
  8..11  Root Dispersion    FREE
  12..15 Reference ID       FREE (ASCII or address or zero)
  16..23 Reference Ts       FREE
  24..31 Origin Ts          FREE
  32..39 Receive Ts         FREE
  40..47 Transmit Ts        FREE
  48..   MAC (optional)     length 68: key id (4) + MD5 digest (16);  length 72: key id (4) + SHA-1 digest (20); contents FREE
  any other length          'invalid'
Length rule (D1, Lee): 48, 68, 72 -> in scope.  Shorter than 48 -> invalid (truncated).  Longer than 48 and not 68 or 72 -> invalid
(extension fields, RFC 7822, are out of scope).  D2: modes 1, 2, 4, 5 are 'valid_other' (neutral).  D3: poll 0 to 17.
"""
import struct, sys

FREE = {'root_delay': (4, 8), 'root_dispersion': (8, 12), 'reference_id': (12, 16), 'reference_ts': (16, 24),
        'origin_ts': (24, 32), 'receive_ts': (32, 40), 'transmit_ts': (40, 48)}      # free-field mask: byte ranges [a, b)
CONSTRAINED = {'li_vn_mode': (0, 1), 'stratum': (1, 2), 'poll': (2, 3), 'precision': (3, 4)}
LENGTHS = (48, 68, 72)


def classify(p):
    if not isinstance(p, (bytes, bytearray)) or len(p) < 48 or len(p) not in LENGTHS: return 'invalid'
    b0, stratum, poll, prec = p[0], p[1], struct.unpack('b', p[2:3])[0], struct.unpack('b', p[3:4])[0]
    vn, mode = (b0 >> 3) & 7, b0 & 7
    if not 1 <= vn <= 4 or mode in (0, 6, 7): return 'invalid'
    if stratum > 16 or not 0 <= poll <= 17 or prec > 0: return 'invalid'
    return 'valid_client' if mode == 3 else 'valid_other'


def free_mask(n):
    """Boolean list: True where the byte is free (any value keeps the class), for a packet of length n in scope."""
    m = [False] * n
    for a, b in FREE.values():
        for i in range(a, b): m[i] = True
    for i in range(48, n): m[i] = True
    return m


def self_test():
    base = bytes([0x23, 0, 0, 0xE8]) + bytes(44)                      # LI 0, VN 4, mode 3, stratum 0, poll 0, precision -24
    assert classify(base) == 'valid_client'
    assert classify(base + bytes(20)) == 'valid_client' and classify(base + bytes(24)) == 'valid_client'
    assert classify(base[:47]) == 'invalid' and classify(base + b'\0') == 'invalid' and classify(base + bytes(8)) == 'invalid'
    for i, (a, b) in enumerate(FREE.values()):                       # every free field accepts any value: first and last
        for v in (0x00, 0x7F, 0xFF, 0x41):
            q = bytearray(base)
            for j in range(a, b): q[j] = v
            assert classify(bytes(q)) == 'valid_client', (a, b, v)
    for b0, want in ((0x23 & ~7 | 4, 'valid_other'), (0x23 & ~7 | 1, 'valid_other'), (0x23 & ~7, 'invalid'), (0x23 | 7, 'invalid'),
                     (0x03, 'invalid'), (0x2B | 0x00, 'invalid')):   # VN 0 and others
        q = bytearray(base); q[0] = b0
        assert classify(bytes(q)) == want, (hex(b0), classify(bytes(q)), want)
    q = bytearray(base); q[1] = 17; assert classify(bytes(q)) == 'invalid'
    q = bytearray(base); q[1] = 16; assert classify(bytes(q)) == 'valid_client'
    q = bytearray(base); q[2] = 18; assert classify(bytes(q)) == 'invalid'
    q = bytearray(base); q[2] = 0xFF; assert classify(bytes(q)) == 'invalid'
    q = bytearray(base); q[3] = 1; assert classify(bytes(q)) == 'invalid'
    m = free_mask(48); assert m.count(True) == 44 and not any(m[:4])
    m = free_mask(72); assert m.count(True) == 68
    print('ntp_structural_oracle_v1 self-test ok')


if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
