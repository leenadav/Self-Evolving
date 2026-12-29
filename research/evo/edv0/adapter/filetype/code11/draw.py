#!/usr/bin/env python3
"""FILETYPE-11 sample: one-second microphone recordings of single words, turned into strings of signs, laid out as FILETYPE-9 laid out texts, so that code8/run.py runs on them unchanged.

  python3 draw.py --audio speech_commands_v0.02.tar.gz --set dev1|dev2|final --out DIR

The engine reads bytes. So the only new thing is a translation that knows nothing about words (Signs): short pieces of sound are grouped by likeness, each group is one sign, and a recording becomes the string of its pieces,
written six times over with six groupings (three coarse, three finer), each with signs of its own.
The groups are found in the recordings of the first cycle alone, without labels, and then stay as they are. A speaker is a group: all recordings of one person are in the test or none.
dev1 and dev2 use 17 of the 35 words, with common and rare words exchanged; final uses the other 18, and puts recordings of the 17, which that engine never met, into DIR/never. A word outside the chosen set is not read.
"""
import argparse
import collections
import hashlib
import io
import json
import os
import sys
import tarfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "code3")]
import sources  # noqa: E402

nine = sources.load("ft9_draw", os.path.join(os.path.dirname(HERE), "code9", "draw.py"))
h = nine.h
WORDS = ("backward bed bird cat dog down eight five follow forward four go happy house learn left marvin nine no off on one right seven sheila six stop three tree two up visual wow yes zero").split()
DEV, NEVER, MORE = 17, 70, 1.5                                             # words on the dev side; recordings per never-met word; recordings per word against FILETYPE-9's sizes
RATE, FRAME, STEP, BANDS, KEEP = 16000, 400, 160, 26, 13                   # 25 ms every 10 ms; 26 bands, 13 numbers of their shape
SIGNS = bytes(list(range(33, 127)) + list(range(161, 247)))                # 180 bytes, none of them a space
VIEWS = (20, 20, 20, 40, 40, 40)                                          # signs per grouping


def words(which):
    """(words of the sample, from common to rare; never-met words)."""
    o = sorted(WORDS, key=lambda w: h("filetype11side:" + w))
    dev, final = o[:DEV], o[DEV:]
    return {"dev1": (dev, []), "dev2": (dev[::-1], []), "final": (final, dev)}[which]


class Signs:
    """Sound to string. fit on unlabelled recordings, then text(recording)."""
    def __init__(self):
        import numpy as np
        up = lambda f: 2595 * np.log10(1 + f / 700)  # noqa: E731
        b = 700 * (10 ** (np.linspace(up(60), up(7600), BANDS + 2) / 2595) - 1) * 512 / RATE
        k = np.arange(257)
        self.bands = np.array([np.clip(np.minimum((k - b[i]) / (b[i + 1] - b[i]), (b[i + 2] - k) / (b[i + 2] - b[i + 1])), 0, None) for i in range(BANDS)])

    def shape(self, x):
        """Per 10 ms of the spoken part 39 numbers: the band shape now, 40 ms before and 40 ms after, without the recording's mean."""
        import numpy as np
        from scipy.fft import dct
        x = np.pad(np.asarray(x, "f4")[:RATE], (0, max(0, RATE - len(x))))
        x = np.append(x[0], x[1:] - .97 * x[:-1])
        F = np.lib.stride_tricks.sliding_window_view(x, FRAME)[::STEP] * np.hamming(FRAME)
        L = np.log(np.abs(np.fft.rfft(F, 512)) ** 2 @ self.bands.T + .1)
        loud = L.mean(1)
        low, high = np.percentile(loud, (10, 98))
        on = np.flatnonzero(loud > low + .35 * (high - low))
        s, e = (max(0, on[0] - 5), min(len(L), on[-1] + 6)) if len(on) else (0, len(L))
        C = dct(L, axis=1, norm="ortho")[:, :KEEP]
        C = np.pad(C - C[s:e].mean(0), ((4, 4), (0, 0)), mode="edge")
        return np.concatenate([C[:-8], C[4:-4], C[8:]], 1)[s:e].astype("f4")

    def fit(self, X):
        import numpy as np
        from sklearn.cluster import MiniBatchKMeans
        F = np.concatenate([self.shape(x) for x in X])
        self.scale = F.std(0)
        self.km = [MiniBatchKMeans(n, n_init=3, random_state=s, batch_size=4096).fit(F / self.scale) for s, n in enumerate(VIEWS)]
        return self

    def text(self, x):
        F = self.shape(x) / self.scale
        return b"".join(bytes(SIGNS[sum(VIEWS[:v]) + c] for c in km.predict(F)) for v, km in enumerate(self.km))


def read(path, want):
    """{word: {file name: samples}} for the wanted words only."""
    import numpy as np
    out = collections.defaultdict(dict)
    with tarfile.open(path, "r|gz") as t:
        for m in t:
            p = m.name.strip("./").split("/")
            if m.isfile() and len(p) == 2 and p[0] in want and p[1].endswith(".wav"):
                with wave.open(io.BytesIO(t.extractfile(m).read())) as w:
                    if (w.getframerate(), w.getsampwidth(), w.getnchannels()) != (RATE, 2, 1):
                        raise SystemExit("unexpected sound format")
                    out[p[0]][p[1]] = np.frombuffer(w.readframes(RATE), "<i2")
    return out


def first(half, group):
    """Is it in the first cycle of code8/run.py?"""
    return half == 1 and int(hashlib.sha256(("filetype8cycle:" + group).encode()).hexdigest(), 16) % 2 == 0


def choose(names, want):
    """names: {word: {file name: digest}}, want: {word: how many, or None for a never-met one}. Rows (word, file name, group, half); equal recordings once."""
    rows = []
    for y, n in want.items():
        seen, got = set(), []
        for f in sorted(names[y], key=lambda f: h("filetype11file:%s:%s" % (y, f))):
            g = hashlib.sha256(("filetype11group:" + f.split("_nohash_")[0]).encode()).hexdigest()[:16]
            if names[y][f] in seen or n is None and nine.part(g) != "test":                # a never-met word only from people of the test part
                continue
            seen.add(names[y][f])
            got.append((y, f, g, nine.part(g) if n else "never"))
            if len(got) == (n or NEVER):
                break
        rows += got
    return sorted(rows, key=lambda r: h("filetype11id:%s:%s" % r[:2]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--set", required=True, choices=("dev1", "dev2", "final"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.out, "rows.json")):
        raise SystemExit("already drawn")
    mine, never = words(a.set)
    want = {**{y: int(MORE * n) for y, n in zip(mine, nine.sizes(len(mine)))}, **dict.fromkeys(never)}
    sound = read(a.audio, set(want))
    rows = choose({y: {f: hashlib.sha256(x.tobytes()).hexdigest() for f, x in v.items()} for y, v in sound.items()}, want)
    signs = Signs().fit([sound[y][f] for y, f, g, half in rows if first(half, g)])
    out = {"files": [], "never": []}
    size = []
    for y, f, g, half in rows:
        where = "never" if half == "never" else "files"
        out[where].append({"id": "%05d" % len(out[where]), "y": y, "group": g, "half": half})
        t = signs.text(sound[y][f])
        size.append(len(t))
        os.makedirs(os.path.join(a.out, where), exist_ok=True)
        with open(os.path.join(a.out, where, out[where][-1]["id"] + ".bin"), "wb") as o:
            o.write(t)
    for name, v in (("rows.json", out["files"]), ("never.json", out["never"]), ("source.json", [[y, f] for y, f, *_ in rows])):   # source: which recording is which; the engine never opens it
        with open(os.path.join(a.out, name), "w") as o:
            json.dump(v, o)
    size.sort()
    R = out["files"]
    print(len(R), "recordings of", len({r["group"] for r in R}), "people,", collections.Counter(str(r["half"]) for r in R), "and", len(out["never"]), "of never-met words; signs per recording: middle %d, %d to %d" % (size[len(size) // 2], size[0], size[-1]))
    for y in mine:
        v = [r for r in R if r["y"] == y]
        print("%-9s %5d recordings, %4d people, %4d in the test" % (y, len(v), len({r["group"] for r in v}), sum(r["half"] == "test" for r in v)))


if __name__ == "__main__":
    main()
