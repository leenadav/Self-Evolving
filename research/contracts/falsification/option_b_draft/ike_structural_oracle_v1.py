#!/usr/bin/env python3
"""DRAFT v1 (frozen only when ORACLE_IKE_V1_FREEZE.md is merged): RFC 7296 structural oracle for IKEv2 IKE_SA_INIT datagrams. Falsifier-owned.
Python 3.9, standard library only.  Written from RFC 7296 and the theorist's specification (IKE_STUN_STRUCTURAL_ORACLE_SPEC.md) only; every [V]
item of that specification was checked against the RFC text (RFC7296_CONFIRMATIONS in ORACLE_IKE_STUN_CONFIRMATIONS.md).  No D0 source value, no
lab session, no candidate and no companion was looked at.
  python3 ike_structural_oracle_v1.py --self-test
classify(p) -> 'valid_target' | 'invalid' | 'valid_other';  free_bits(p) -> list of ints, bit set = that bit of that byte is FREE (any value keeps the class).
Scope (I-D1): IKE_SA_INIT (exchange type 34), both directions, major version 2.  Rules (RFC 7296 section in brackets):
  header  initiator SPI not zero [3.1]; request (R=0): responder SPI zero [3.1], I=1; response (R=1): responder SPI free [2.6], I=0 [3.1];
          major version 2 (>2: invalid, MUST reject [3.1]; 0 or 1: valid_other); minor nibble free; exchange type 34 (else valid_other);
          flags: only I and R constrained, all other bits free; message id 0 [2.2]; length field = datagram length >= 28.
  chain   payload length >= 4 and no overrun; the lengths close exactly; last next-payload 0; critical bit and reserved bits free [3.2].
  unknown payload types (not 33..48, not 0): skipped if critical clear (body free); critical set -> valid_other (I-D4).
  request needs exactly one each of SA(33), KE(34), Nonce(40) (none: invalid; more than one: valid_other); a COOKIE notify that is not first -> valid_other [2.6].
  response is either all Notify/Vendor (at least one Notify) or exactly one each of SA, KE, Nonce plus optional Notify, CERTREQ(38), Vendor(43) [C.1];
          some but not all of SA, KE, Nonce: invalid.  Other assigned payload types (35-37, 39, 42, 44-48) in INIT: valid_other.
  nonce data 16..256 octets [3.9]; KE payload length >= 8 [3.4]; SA body free (I-D2).
  notify  length >= 8; protocol id FREE when the SPI is empty ("ignored on receipt", 3.10); SPI size not 0 -> valid_other (the notification concerns the IKE SA; the requirement is on the sender);
          type 0 -> valid_other (not defined in the RFC); INVALID_KE_PAYLOAD(17): data exactly 2 octets [1.2]; NAT_DETECTION_* (16388, 16389):
          exactly 20 octets (SHA-1) [2.23]; COOKIE (16390): 1 to 64 octets [2.6]; every other type: data free [3.10.1].
"""
import struct, sys

SA, KE, N, NONCE, CERTREQ, VID = 33, 34, 41, 40, 38, 43
ASSIGNED = set(range(33, 49))
INIT_OK = {SA, KE, N, NONCE, CERTREQ, VID}


def _chain(p):
    """-> (list of (type, critical_reserved_byte, start, length), None) or (None, reason).  Walks from the header's first next-payload."""
    out, kind, pos = [], p[16], 28
    while kind != 0:
        if pos + 4 > len(p): return None, 'invalid'
        nxt, cr, ln = p[pos], p[pos + 1], struct.unpack('>H', p[pos + 2:pos + 4])[0]
        if ln < 4 or pos + ln > len(p): return None, 'invalid'
        out.append((kind, cr, pos, ln)); kind, pos = nxt, pos + ln
    if pos != len(p): return None, 'invalid'
    return out, None


def classify(p):
    p = bytes(p)
    if len(p) < 28: return 'invalid'
    if p[0:8] == bytes(8): return 'invalid'
    major, flags = p[17] >> 4, p[19]
    if major > 2: return 'invalid'
    if major != 2 or p[18] != 34: return 'valid_other'
    resp, init = bool(flags & 0x20), bool(flags & 0x08)
    if resp == init: return 'invalid'                                  # request: R=0,I=1; response: R=1,I=0
    if not resp and p[8:16] != bytes(8): return 'invalid'
    if struct.unpack('>I', p[20:24])[0] != 0: return 'invalid'
    if struct.unpack('>I', p[24:28])[0] != len(p): return 'invalid'
    chain, bad = _chain(p)
    if chain is None: return bad
    cnt = {}
    other_assigned = critical_unknown = False
    for i, (k, cr, pos, ln) in enumerate(chain):
        cnt[k] = cnt.get(k, 0) + 1
        if k in ASSIGNED and k not in INIT_OK: other_assigned = True
        if k not in ASSIGNED and cr & 0x80: critical_unknown = True
        if k == NONCE and not 4 + 16 <= ln <= 4 + 256: return 'invalid'
        if k == KE and ln < 8: return 'invalid'
        if k == N:
            if ln < 8: return 'invalid'
            spi_size, ntype = p[pos + 5], struct.unpack('>H', p[pos + 6:pos + 8])[0]
            if spi_size != 0: other_assigned = True                           # concerns the IKE SA: the RFC puts the requirement on the sender; neutral
            if ntype == 0: other_assigned = True                              # type 0 is not defined by the RFC: neutral
            dl = ln - 8
            if ntype == 17 and dl != 2: return 'invalid'
            if ntype in (16388, 16389) and dl != 20: return 'invalid'
            if ntype == 16390:
                if not 1 <= dl <= 64: return 'invalid'
                if not resp and i != 0: other_assigned = True                 # RFC 2.6 puts 'first payload' on the sender: neutral
    only_notify = bool(chain) and all(k in (N, VID) for k, *_ in chain) and cnt.get(N, 0) >= 1
    have = [cnt.get(k, 0) for k in (SA, KE, NONCE)]
    if resp:
        if only_notify: pass
        elif all(c == 1 for c in have): pass
        elif any(have): return 'invalid'
        elif not chain: return 'invalid'
        else: return 'invalid'
        if any(c > 1 for c in have): return 'valid_other'
    else:
        if any(c == 0 for c in have): return 'invalid'
        if any(c > 1 for c in have): return 'valid_other'
    if other_assigned or critical_unknown: return 'valid_other'
    return 'valid_target'


def free_bits(p):
    """Per-byte masks of FREE bits for a message classify() calls valid_target; constrained everywhere else."""
    p = bytes(p); m = [0] * len(p)
    if classify(p) != 'valid_target': return m
    resp = bool(p[19] & 0x20)
    if resp:
        for i in range(8, 16): m[i] = 0xFF
    m[17] = 0x0F; m[19] = 0xFF & ~0x28                                    # minor version; flags except I and R
    chain, _ = _chain(p)
    for k, cr, pos, ln in chain:
        m[pos + 1] = 0xFF if k in ASSIGNED else 0x7F                        # critical bit (ignored for understood types) and reserved bits; for an unknown type the critical bit is constrained
        if k not in ASSIGNED: 
            for i in range(pos + 4, pos + ln): m[i] = 0xFF
        elif k == SA:
            for i in range(pos + 4, pos + ln): m[i] = 0xFF
        elif k == KE:
            for i in range(pos + 4, pos + ln): m[i] = 0xFF                  # group number, reserved, key data
        elif k == NONCE:
            for i in range(pos + 4, pos + ln): m[i] = 0xFF
        elif k == N:
            m[pos + 4] = 0xFF                                               # protocol id (ignored when the SPI is empty)
            for i in range(pos + 8, pos + ln): m[i] = 0xFF                  # data (its size is constrained, its bytes are not)
        elif k in (VID, CERTREQ):
            for i in range(pos + 4, pos + ln): m[i] = 0xFF
    return m


def _msg(resp=False, payloads=()):
    """Test builder: payloads = [(type, body)] chained in order."""
    body = b''
    for i, (t, b) in enumerate(payloads):
        nxt = payloads[i + 1][0] if i + 1 < len(payloads) else 0
        body += bytes([nxt, 0]) + struct.pack('>H', 4 + len(b)) + b
    first = payloads[0][0] if payloads else 0
    hdr = bytes([1, 2, 3, 4, 5, 6, 7, 8]) + (bytes([8, 7, 6, 5, 4, 3, 2, 1]) if resp else bytes(8)) + bytes([first, 0x20, 34, 0x20 if resp else 0x08]) + bytes(4)
    ln = 28 + len(body)
    return hdr + struct.pack('>I', ln) + body


def _notify(t, data=b'', proto=0):
    return (N, bytes([proto, 0]) + struct.pack('>H', t) + data)


def self_test():
    sa, ke, no = (SA, bytes(8)), (KE, bytes(40)), (NONCE, bytes(32))
    req = _msg(False, [sa, ke, no])
    assert classify(req) == 'valid_target'
    full = _msg(True, [sa, ke, no, _notify(16388, bytes(20)), _notify(16389, bytes(20))])
    assert classify(full) == 'valid_target'
    assert classify(_msg(True, [_notify(16390, bytes(16))])) == 'valid_target'
    assert classify(_msg(True, [_notify(17, bytes(2))])) == 'valid_target'
    assert classify(_msg(True, [_notify(14)])) == 'valid_target'
    assert classify(_msg(False, [_notify(16390, bytes(8)), sa, ke, no])) == 'valid_target'
    assert classify(_msg(False, [sa, _notify(16390, bytes(8)), ke, no])) == 'valid_other'
    for t in (16430, 16431, 16406, 24000, 8192, 100, 40000, 65535, 16, 2):                      # unconstrained types accept any data size
        for dl in (0, 1, 37, 400): assert classify(_msg(True, [_notify(t, bytes(dl))])) == 'valid_target', (t, dl)
    assert classify(_msg(True, [_notify(0)])) == 'valid_other'
    # constrained notify sizes: boundary pairs
    assert classify(_msg(True, [_notify(17, bytes(2))])) == 'valid_target' and classify(_msg(True, [_notify(17, bytes(3))])) == 'invalid' and classify(_msg(True, [_notify(17, bytes(1))])) == 'invalid'
    assert classify(_msg(True, [_notify(16388, bytes(20))])) == 'valid_target' and classify(_msg(True, [_notify(16388, bytes(19))])) == 'invalid' and classify(_msg(True, [_notify(16389, bytes(21))])) == 'invalid'
    assert classify(_msg(True, [_notify(16390, bytes(1))])) == 'valid_target' and classify(_msg(True, [_notify(16390, bytes(64))])) == 'valid_target'
    assert classify(_msg(True, [_notify(16390, bytes(0))])) == 'invalid' and classify(_msg(True, [_notify(16390, bytes(65))])) == 'invalid'
    # nonce 16..256
    assert classify(_msg(False, [sa, ke, (NONCE, bytes(16))])) == 'valid_target' and classify(_msg(False, [sa, ke, (NONCE, bytes(15))])) == 'invalid'
    assert classify(_msg(False, [sa, ke, (NONCE, bytes(256))])) == 'valid_target' and classify(_msg(False, [sa, ke, (NONCE, bytes(257))])) == 'invalid'
    # missing and duplicated required payloads
    assert classify(_msg(False, [sa, ke])) == 'invalid' and classify(_msg(False, [sa, no])) == 'invalid' and classify(_msg(False, [])) == 'invalid'
    assert classify(_msg(False, [sa, sa, ke, no])) == 'valid_other'
    assert classify(_msg(True, [sa, ke])) == 'invalid' and classify(_msg(True, [(VID, b'x')])) == 'invalid'
    # header boundaries
    def tweak(m, i, v):
        b = bytearray(m); b[i] = v; return bytes(b)
    assert classify(tweak(req, 0, 0)) == 'valid_target'                       # only one byte of the initiator SPI zeroed
    z = bytes(8) + req[8:]; assert classify(z) == 'invalid'                   # initiator SPI all zero
    assert classify(tweak(req, 8, 1)) == 'invalid'                            # request with a responder SPI
    assert classify(tweak(full, 8, 0)) == 'valid_target'                      # response: responder SPI free
    assert classify(tweak(req, 17, 0x20)) == 'valid_target' and classify(tweak(req, 17, 0x2F)) == 'valid_target'
    assert classify(tweak(req, 17, 0x30)) == 'invalid' and classify(tweak(req, 17, 0x10)) == 'valid_other'
    assert classify(tweak(req, 18, 35)) == 'valid_other' and classify(tweak(req, 18, 33)) == 'valid_other'
    assert classify(tweak(req, 19, 0x08 | 0x10)) == 'valid_target' and classify(tweak(req, 19, 0x08 | 0x07)) == 'valid_target' and classify(tweak(req, 19, 0x08 | 0xC0)) == 'valid_target'
    assert classify(tweak(req, 19, 0x28)) == 'invalid' and classify(tweak(req, 19, 0x00)) == 'invalid' and classify(tweak(req, 19, 0x20)) == 'valid_target'
    assert classify(tweak(full, 19, 0x28)) == 'invalid' and classify(tweak(full, 19, 0x20)) == 'valid_target'
    assert classify(tweak(req, 23, 1)) == 'invalid'                           # message id 1
    # lengths and closure
    assert classify(req + b'\0') == 'invalid' and classify(req[:-1]) == 'invalid' and classify(req[:27]) == 'invalid'
    b = bytearray(req); b[27] += 1; assert classify(bytes(b)) == 'invalid'
    # unknown payload types
    unk = _msg(False, [sa, ke, no, (200, b'abc')]); assert classify(unk) == 'valid_target'
    b = bytearray(unk); b[len(unk) - 6] |= 0x80; assert classify(bytes(b)) == 'valid_other'    # critical bit of the last payload
    assert classify(_msg(False, [sa, ke, no, (35, b'abc')])) == 'valid_other'                  # IDi in INIT
    # free-bit mask: every free bit may take either value without changing the class
    for m in (req, full, _msg(True, [_notify(16390, bytes(16))]), _msg(False, [_notify(16390, bytes(8)), sa, ke, no]), unk, _msg(True, [_notify(16430, bytes(5))])):
        fb = free_bits(m); assert classify(m) == 'valid_target' and len(fb) == len(m)
        for i, mask in enumerate(fb):
            for bit in range(8):
                if mask >> bit & 1:
                    q = bytearray(m); q[i] ^= 1 << bit
                    assert classify(bytes(q)) == 'valid_target', (i, bit)
        assert sum(bin(x).count('1') for x in fb) > 0
    # constrained bytes: flipping a bit of a non-free byte never keeps valid_target AND changes meaning silently is not asserted; instead the length rules above hold
    # a real count of the free bits of the plain request: minor version 4, flags 6, three payload headers' critical/reserved bytes 24, SA body 64, KE body 320, nonce body 256
    assert sum(bin(x).count('1') for x in free_bits(req)) == 4 + 6 + 3 * 8 + 8 * 8 + 8 * 40 + 8 * 32, sum(bin(x).count('1') for x in free_bits(req))
    # a notify with SPI size 1 and a one-byte SPI is neutral, not invalid
    b = bytearray(_msg(True, [_notify(16430, bytes(2))])); b[28 + 5] = 1; assert classify(bytes(b)) == 'valid_other'
    print('ike_structural_oracle_v1 self-test ok')


if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
