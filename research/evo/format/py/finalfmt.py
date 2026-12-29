"""The 12 test formats: file makers (other programs' encoders) and a second implementation of each parser. The engine has not been run on them before the official run."""
import atexit, io, lzma, os, random, struct, subprocess, tarfile, warnings, wave, zipfile, zoneinfo
import numpy as np, mido, qoi, soundfile, dpkt
from devfmt import picture, pil
warnings.simplefilter('ignore')
words = lambda r, n: b' '.join(r.choice([b'the', b'record', b'of', b'length', b'%d' % r.randrange(9999)]) for _ in range(n))
blob = lambda r, n: bytes(r.randrange(256) for _ in range(n))

def mk_midi(r):
    m = mido.MidiFile(type=r.choice([0, 1]), ticks_per_beat=r.choice([96, 120, 480, 960]))
    for i in range(1 if m.type == 0 else r.randint(1, 4)):
        t = mido.MidiTrack(); m.tracks.append(t)
        if r.random() < .6: t.append(mido.MetaMessage('track_name', name='t' * r.randint(1, 20)))
        if r.random() < .5: t.append(mido.MetaMessage('set_tempo', tempo=r.randrange(200000, 900000)))
        for _ in range(r.randint(1, 60)): t.append(mido.Message(r.choice(['note_on', 'note_off']), note=r.randrange(128), velocity=r.randrange(128), time=r.randrange(500)))
        if r.random() < .3: t.append(mido.Message('program_change', program=r.randrange(128)))
    o = io.BytesIO(); m.save(file=o); return o.getvalue()
def mk_qoi(r):
    a = np.array(picture(r, r.choice(['RGB', 'RGBA']))); return bytes(qoi.encode(np.ascontiguousarray(a)))
def mk_npy(r):
    a = np.frombuffer(blob(r, 8 * r.randint(1, 200)), dtype=r.choice(['<f8', '<i4', '<u2', '|u1', '<i8', '<f4']))
    if r.random() < .4 and len(a) % 2 == 0: a = a.reshape(2, -1)
    o = io.BytesIO(); np.save(o, a); return o.getvalue()
def mk_flac(r):
    n = r.randint(64, 1200); c = r.choice([1, 2]); s = np.cumsum(np.array([[r.randint(-40, 40) for _ in range(c)] for _ in range(n)]), 0).astype('int16')
    o = io.BytesIO(); soundfile.write(o, s, r.choice([8000, 16000, 44100]), format='FLAC', subtype='PCM_16'); return o.getvalue()
_Z = sorted(zoneinfo.available_timezones())
def mk_tzif(r):
    while True:
        b = open(os.path.join('/usr/share/zoneinfo', r.choice(_Z)), 'rb').read()
        if len(b) < 4096: return b
def mk_pcap(r):
    o = io.BytesIO(); w = dpkt.pcap.Writer(o, snaplen=r.choice([1500, 65535]), linktype=r.choice([1, 101, 113])); t = r.randrange(1 << 30)
    for _ in range(r.randint(1, 12)): t += r.randrange(100); w.writepkt(blob(r, r.randint(20, 200)), ts=t + r.random())
    return o.getvalue()
def mk_tar(r):
    o = io.BytesIO()
    with tarfile.open(fileobj=o, mode='w', format=r.choice([tarfile.USTAR_FORMAT, tarfile.GNU_FORMAT])) as t:
        for i in range(r.randint(1, 3)):
            d = words(r, r.randint(1, 60)); h = tarfile.TarInfo('dir/f%d.txt' % r.randrange(999)); h.size = len(d); h.mtime = r.randrange(1 << 30); h.mode = r.choice([0o644, 0o755]); h.uname = r.choice(['', 'root']); t.addfile(h, io.BytesIO(d))
    b = o.getvalue(); return b[:len(b.rstrip(b'\0')) // 512 * 512 + 512 + 1024]
def mk_zip(r):
    o = io.BytesIO()
    with zipfile.ZipFile(o, 'w', r.choice([zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])) as z:
        for i in range(r.randint(1, 4)): z.writestr(zipfile.ZipInfo('f%d.txt' % r.randrange(9999), (r.randint(1985, 2030), r.randint(1, 12), r.randint(1, 28), 1, 2, 4)), words(r, r.randint(1, 60)), compress_type=z.compression)
    return o.getvalue()
def leb(n):
    o = b''
    while True:
        o += bytes([n & 127 | (128 if n > 127 else 0)]); n >>= 7
        if not n: return o
def mk_wasm(r):
    """Written by hand: a few functions of one type, exports, memory, custom sections."""
    vec = lambda L: leb(len(L)) + b''.join(L); sec = lambda i, d: bytes([i]) + leb(len(d)) + d
    n = r.randint(1, 5); k = r.randint(0, 3)
    body = lambda: (lambda c: leb(len(c)) + c)(b'\0' + b''.join(b'\x41' + leb(r.randrange(64)) + b'\x1a' for _ in range(r.randint(0, 12))) + b'\x41' + leb(r.randrange(64)) + b'\x0b')
    o = b'\0asm\1\0\0\0'; cu = lambda: sec(0, (lambda s: leb(len(s)) + s)(b'n' * r.randint(1, 12)) + blob(r, r.randint(0, 40)))
    if r.random() < .4: o += cu()
    o += sec(1, vec([b'\x60' + vec([b'\x7f'] * k) + vec([b'\x7f'])])) + sec(3, vec([b'\0'] * n))
    if r.random() < .5: o += sec(5, vec([b'\0' + leb(r.randint(1, 4))]))
    o += sec(7, vec([(lambda s: leb(len(s)) + s)(b'f%d' % i) + b'\0' + leb(i) for i in range(n)])) + sec(10, vec([body() for _ in range(n)]))
    if r.random() < .4: o += cu()
    return o
def mk_xz(r): return lzma.compress(words(r, r.randint(1, 200)), check=r.choice([lzma.CHECK_CRC32, lzma.CHECK_CRC64, lzma.CHECK_SHA256]), preset=r.randint(0, 9))
def mk_webp(r):
    o = io.BytesIO(); picture(r, r.choice(['RGB', 'RGBA'])).save(o, 'WEBP', lossless=r.random() < .5, quality=r.randint(20, 95)); return o.getvalue()
def mk_tiff(r):
    o = io.BytesIO(); picture(r, r.choice(['RGB', 'L', 'RGBA'])).save(o, 'TIFF', compression=r.choice(['raw', 'tiff_lzw', 'tiff_adobe_deflate', 'packbits'])); return o.getvalue()

def tried(f):
    def g(b):
        try: return bool(f(b))
        except Exception: return False
    return g
def s_npy(b):
    f = io.BytesIO(b); a = np.lib.format.read_array(f, allow_pickle=False, max_header_size=10000); return a.size < 1 << 22
def s_tar(b):
    with tarfile.open(fileobj=io.BytesIO(b), mode='r:', errorlevel=2) as t:
        m = t.getmembers()
        return len(m) > 0 and all(t.extractfile(x) is None or len(t.extractfile(x).read()) == x.size for x in m)
def s_zip(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z: return bool(z.namelist()) and z.testzip() is None
def s_flac(b):
    a, _ = soundfile.read(io.BytesIO(b)); return len(a) > 0
def s_tzif(b): zoneinfo.ZoneInfo.from_file(io.BytesIO(b)); return True
def s_pcap(b):
    return all(len(d) >= 0 for _, d in dpkt.pcap.Reader(io.BytesIO(b)))
class Node:
    p = None
    def __call__(self, b):
        if self.p is None:
            js = 'const rl=require("readline").createInterface({input:process.stdin});rl.on("line",l=>{let r=0;try{r=WebAssembly.validate(Buffer.from(l,"hex"))?1:0}catch(e){}console.log(r)})'
            Node.p = subprocess.Popen(['node', '-e', js], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); atexit.register(Node.p.kill)
        self.p.stdin.write(b.hex() + '\n'); self.p.stdin.flush(); return self.p.stdout.readline().strip() == '1'
def s_qoi(b):
    if len(b) < 14 or struct.unpack('>I', b[4:8])[0] * struct.unpack('>I', b[8:12])[0] > 1 << 22: return False
    return qoi.decode(b).size > 0
MAKE = dict(midi=mk_midi, qoi=mk_qoi, npy=mk_npy, flac=mk_flac, tzif=mk_tzif, pcap=mk_pcap, tar=mk_tar, zip=mk_zip, wasm=mk_wasm, xz=mk_xz, webp=mk_webp, tiff=mk_tiff)
SECOND = dict(midi=tried(lambda b: mido.MidiFile(file=io.BytesIO(b)) is not None), qoi=tried(s_qoi), npy=tried(s_npy), flac=tried(s_flac), tzif=tried(s_tzif), pcap=tried(s_pcap), tar=tried(s_tar), zip=tried(s_zip),
              wasm=Node(), xz=tried(lambda b: lzma.decompress(b, format=lzma.FORMAT_XZ) is not None), webp=pil('WEBP'), tiff=pil('TIFF'))
