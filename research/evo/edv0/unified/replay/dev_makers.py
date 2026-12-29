"""Development formats: file makers (other programs' encoders) and a second implementation of each parser."""
import io, random, wave, gzip, struct, warnings
from PIL import Image, PngImagePlugin
warnings.simplefilter('ignore')

def picture(r, mode, w=None, h=None):
    w = w or r.randint(1, 40); h = h or r.randint(1, 40)
    im = Image.new('RGB', (w, h), tuple(r.randrange(256) for _ in range(3)))
    px = im.load()
    for _ in range(r.randint(0, w * h // 2)):
        px[r.randrange(w), r.randrange(h)] = tuple(r.randrange(256) for _ in range(3))
    return im.convert(mode)

def mk_png(r):
    im = picture(r, r.choice(['RGB', 'RGBA', 'L', 'P', 'LA', '1'])); o = io.BytesIO(); kw = {}
    if r.random() < .5:
        t = PngImagePlugin.PngInfo()
        for _ in range(r.randint(1, 3)): t.add_text(r.choice(['Title', 'Author', 'Comment', 'Software']), 'x' * r.randint(1, 60), zip=r.random() < .3)
        kw['pnginfo'] = t
    if r.random() < .4: kw['dpi'] = (r.choice([72, 96, 300]),) * 2
    im.save(o, 'PNG', compress_level=r.randint(0, 9), **kw); return o.getvalue()

def mk_gif(r):
    o = io.BytesIO(); ims = [picture(r, 'P')]
    if r.random() < .5: ims += [picture(r, 'P', *ims[0].size) for _ in range(r.randint(1, 3))]
    kw = {'save_all': True, 'append_images': ims[1:], 'duration': r.randint(20, 200), 'loop': r.randint(0, 3)} if len(ims) > 1 else {}
    if r.random() < .3: kw['comment'] = b'c' * r.randint(1, 80)
    ims[0].save(o, 'GIF', **kw); return o.getvalue()

def mk_bmp(r):
    o = io.BytesIO(); picture(r, r.choice(['RGB', 'L', 'RGBA'])).save(o, 'BMP'); return o.getvalue()

def mk_gzip(r):
    d = r.choice([lambda n: bytes(r.randrange(256) for _ in range(n)), lambda n: b''.join(r.choice([b'the ', b'of ', b'format ', b'a ']) for _ in range(n // 3))])(r.randint(1, 1500))
    o = io.BytesIO()
    with gzip.GzipFile(filename=r.choice(['', 'a.txt', 'data.bin']), mode='wb', compresslevel=r.randint(0, 9), fileobj=o, mtime=r.randrange(1 << 31)) as g: g.write(d)
    return o.getvalue()

def mk_wav(r):
    o = io.BytesIO(); c = r.choice([1, 2]); s = r.choice([1, 2, 3, 4])
    with wave.open(o, 'wb') as w:
        w.setnchannels(c); w.setsampwidth(s); w.setframerate(r.choice([8000, 11025, 16000, 44100, 48000]))
        w.writeframes(bytes(r.randrange(256) for _ in range(c * s * r.randint(4, 400))))
    b = o.getvalue()
    for _ in range(r.choice([0, 0, 1, 2])):
        p = bytes(r.randrange(32, 127) for _ in range(2 * r.randint(1, 20)))
        ck = r.choice([b'LIST', b'note', b'fact', b'cue ']) + struct.pack('<I', len(p)) + p
        b = b[:36] + ck + b[36:] if r.random() < .5 else b + ck
    return b[:4] + struct.pack('<I', len(b) - 8) + b[8:]

def pil(fmt):
    def f(b):
        try:
            im = Image.open(io.BytesIO(b), formats=[fmt])
            if im.size[0] * im.size[1] > 1 << 22: return False
            for i in range(getattr(im, 'n_frames', 1)): im.seek(i); im.load()
            return True
        except Exception: return False
    return f
def b_gzip(b):
    try: gzip.decompress(b); return True
    except Exception: return False
def b_wav(b):
    try:
        with wave.open(io.BytesIO(b)) as w: w.readframes(w.getnframes()); return True
    except Exception: return False
MAKE = {'png': mk_png, 'gif': mk_gif, 'bmp': mk_bmp, 'gzip': mk_gzip, 'wav': mk_wav}
SECOND = {'png': pil('PNG'), 'gif': pil('GIF'), 'bmp': pil('BMP'), 'gzip': b_gzip, 'wav': b_wav}

import lz4.frame, plistlib
def mk_jpeg(r):
    o = io.BytesIO(); picture(r, r.choice(['RGB', 'L'])).save(o, 'JPEG', quality=r.randint(20, 95), progressive=r.random() < .3, **({'comment': b'c' * r.randint(1, 60)} if r.random() < .3 else {})); return o.getvalue()
def mk_lz4(r):
    d = b''.join(r.choice([b'the ', b'of ', b'format ', bytes([r.randrange(256)])]) for _ in range(r.randint(1, 900)))
    return lz4.frame.compress(d, content_checksum=r.random() < .5, block_checksum=r.random() < .5, store_size=r.random() < .5, compression_level=r.randint(0, 9))
def mk_bplist(r):
    def v(d):
        k = r.randrange(7 if d < 3 else 5)
        if k == 0: return r.randrange(1 << r.choice([4, 12, 30]))
        if k == 1: return 'x' * r.randint(1, 30)
        if k == 2: return r.random()
        if k == 3: return bytes(r.randrange(256) for _ in range(r.randint(1, 40)))
        if k == 4: return r.random() < .5
        if k == 5: return [v(d + 1) for _ in range(r.randint(1, 5))]
        return {'k%d' % i: v(d + 1) for i in range(r.randint(1, 5))}
    return plistlib.dumps({'a%d' % i: v(1) for i in range(r.randint(2, 6))}, fmt=plistlib.FMT_BINARY)
def b_lz4(b):
    try: lz4.frame.decompress(b); return True
    except Exception: return False
def b_bplist(b):
    try: plistlib.loads(b, fmt=plistlib.FMT_BINARY); return True
    except Exception: return False
MAKE.update(jpeg=mk_jpeg, lz4=mk_lz4, bplist=mk_bplist); SECOND.update(jpeg=pil('JPEG'), lz4=b_lz4, bplist=b_bplist)
