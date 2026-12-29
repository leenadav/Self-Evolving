"""The format adapter's SUPPLIED rule-kind menu (rev 1.4 U1/U5: pure functions only; the only stdlib module used is zlib, for crc32 and adler32 alone). All of it is knowledge we put in (R), not learned. Origin is the author's statement
(RULE2.md of FORMAT-2, the table 'The menus'); `needed_by_dev` names the development format that needed the entry, or says none did.

This module is data and pure functions that enumerate options (no learning, no questions asked). The rule learner searches over
these options; which ones hold for a format is learned from the format's files and the parser's answers.
The values are exactly those inside FORMAT-2's engine2.py / engine.py, so the replay can be exact."""
import zlib

from adapter.format.config import CONTRADICTION


class Menu:
    pass


class Limits:
    """Generic search limits of the composition search (U1: every literal other than 0, 1, -1 and len is listed with its origin). Origin of all of them:
    engine2.py b077a933 (FORMAT-2), chosen in the FORMAT work before this move; none is fitted per format. Names say what each bounds."""
    far = (17, 200)             # places beyond the start where a number may stand, tried only where a changed byte is refused
    top = (120, 40)             # ways to jump looked at closely: top level, inside records
    rec_sum_starts = 13         # a checksum over a record may start at byte 0..12 of the record
    file_sum_starts = 17        # a checksum over the file may start at byte 0..16
    head_sum_min = 16           # a head-sum relation is looked for only in record heads of at least this many bytes
    type_bytes = 5              # a record type may be 1..4 bytes after the number
    inside_min, inside_max = 2500, 6   # questions that must be left to look inside records, and the most record types looked into
    far_payload = 600           # bytes of a far record probed one by one
    probe_min = 700             # questions that must be left to probe a byte
    slope_window = 112          # bytes at the start where a change moves the shortest accepted length
    slope_min = 3500            # questions that must be left for the slope search
    slope_steps = (8, 4, 1)     # sizes of the changes in the slope search
    data_steps = (1, 5)         # changes added as formula data
    plus_window = 62            # a 2-byte number that differs between files may enter the size formula within this many bytes
    prune_n = (3000, 600)       # changed items asked in one contradiction pass: top level, inside records


def _crc16(poly, init):
    def f(d):
        c = init
        for x in d:
            c ^= x << 8
            for _ in range(8): c = ((c << 1) ^ poly if c & 0x8000 else c << 1) & 0xffff
        return c
    return f


def _xor(d):
    c = 0
    for x in d: c ^= x
    return c


_T = []
for _i in range(256):
    _c = _i
    for _ in range(8): _c = (_c >> 1) ^ (0x82f63b78 if _c & 1 else 0)
    _T.append(_c)


def _crc32c(d):
    c = 0xffffffff
    for x in d: c = _T[(c ^ x) & 255] ^ (c >> 8)
    return c ^ 0xffffffff


def checksums():
    """Common checksums, in the order FORMAT-1/2 tried them. {(name, width in bytes): function over bytes}"""
    S = {('crc32', 4): lambda d: zlib.crc32(d), ('adler32', 4): lambda d: zlib.adler32(d), ('crc32c', 4): None,
         ('sum', 1): lambda d: sum(d) & 255, ('sum', 2): lambda d: sum(d) & 65535, ('sum', 4): lambda d: sum(d) & 0xffffffff,
         ('crc32low', 2): lambda d: zlib.crc32(d) & 65535, ('crc16ccitt', 2): _crc16(0x1021, 0xffff), ('crc16x', 2): _crc16(0x1021, 0)}
    S[('xor', 1)] = _xor
    S[('crc32c', 4)] = _crc32c
    return S


def fold_entries():
    """(base, shift, mask, order, stop, width): numbers of 1,2,3,4,8 bytes in both orders; base 128 while the high bit is set; text digits base 8 and 10."""
    return [(256, 0, 255, o, 'count', w) for w in (1, 2, 3, 4, 8) for o in ('little', 'big') if w > 1 or o == 'little'] + \
           [(128, 0, 127, o, 'high', 0) for o in ('little', 'big')] + [(b, 48, 255, 'big', 'digit', 0) for b in (8, 10)]


def jump_heads(lo):
    """Ways to say where the next record starts: head after the number (0..16, not fixed); fixed heads 0..32 rounded up to 2,4,8,16;
    head 0 rounded to 32..512; heads 64..512 rounded to 1..2**h; 32 rounded to 32; fixed heads up to the number's place."""
    return [(k, False, 1) for k in range(0, 17)] + ([(k, True, a) for a in (2, 4, 8, 16) for k in range(0, 33)] + [(0, True, 2 ** i) for i in range(5, 10)] + [(2 ** h, True, 2 ** i) for h in range(6, 10) for i in range(0, h + 1, 1)] + [(32, True, 32)] + [(k, True, 1) for k in range(0, lo + 1)])


def build_menu():
    m = Menu()
    m.folds = fold_entries()
    m.sums = checksums()
    m.jump_heads = jump_heads
    m.jump_places = (range(0, 13), range(0, 9))   # where the number may stand in a record: top level, inside records
    m.jump_starts = (range(0, 49), range(0, 9))   # where the repeat may start
    m.limits = Limits(); m.contradiction = CONTRADICTION
    m.head, m.tail, m.pay = 64, 8, 32             # bytes at the start, at the end, in a record's payload that are probed one by one
    m.bits = (1, 2, 4, 8, 16, 24, 32, 64)         # a byte that is one of these in all files may be 'bits per item' in a size formula
    m.product_factors, m.product_factors_bits, m.product_rounds = (1, 2, 3, 4, .125, .25, .5), (1, .125), (1, 2, 4)
    return m


# RULE2.md, "The menus": every entry, its origin, whether a development format needed it. Printed in the results.
TABLE = [
    ('number of 1, 2, 3, 4, 8 bytes, both orders', 'png (4, big), wav (4, little), bmp (2, 4 little); 1, 3, 8: none'),
    ('base 128 while the high bit is set, both orders', 'none'),
    ('text digits (byte - 48), base 8 and base 10', 'none'),
    ('base 1: sum of a record head without the number, plus a solved constant', 'none'),
    ('head after or around the number: 0 to 32, also 64, 128, 256, 512', 'png, wav (8, 12) up to 32; 64 and more: none'),
    ('round a record up to 2, 4, 8, 16', 'none'),
    ('round up to 32, 64, 128, 256, 512', 'none'),
    ('the repeat may end where only zeros are left', 'none'),
    ('number at 0 to 12 in the record; further only where a changed byte is refused, up to 200', 'png, wav; further: none'),
    ('the repeat starts at byte 0 to 48', 'png (8), wav (12)'),
    ('number = count of records + constant', 'none'),
    ('the same again inside records, twice deep', 'none'),
    ('size = sum of number x constant + one product; factors 1,2,3,4,1/8,1/4,1/2; rounding 1,2,4', 'bmp'),
    ('third factor in the product: a byte that is 1,2,4,8,16,24,32 or 64 in all files', 'bmp (bits per pixel)'),
    ('in the sum, one 2-byte number that differs between files, in the first 62 bytes, factor 1', 'bmp (where the picture starts)'),
    ('numbers that move the shortest accepted length: first 112 bytes; 2 bytes joined, both orders', 'bmp'),
    ('crc32, adler32, crc32c, crc16, sums, xor', 'png (crc32); the others: none'),
]


def ablated_menu():
    """U6: the menu with every supplied rule kind removed: no fold entries, no checksums, no bits-per-item values, no product factors or rounding
    beyond 1, no head/round-up options beyond the plain next-record jump, and places/starts reduced to byte 0. The learner's generic search limits stay."""
    a = build_menu(); a.folds = []; a.sums = {}; a.bits = ()
    a.product_factors, a.product_factors_bits, a.product_rounds = (1,), (), (1,)
    a.jump_heads = lambda lo: [(0, False, 1)]
    a.jump_places = (range(0, 1), range(0, 1)); a.jump_starts = (range(0, 1), range(0, 1))
    return a
