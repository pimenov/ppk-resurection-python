"""Волны, уровни и спектр рассчитываются по изданному комплекту дорожек."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk
import soundfile as sf
from scipy import signal as sg
from scipy.ndimage import gaussian_filter

from paint import INK, clamp, crop, dim, mix, path, pen, rgbframe
from score import FPS, TIT, B, S, bar


class Tape:
    def __init__(self, d):
        self.d = Path(d)
        self.buf = {}
        self.events = json.loads((self.d / "events.json").read_text())
        self.paths = {p.stem.split("-", 1)[1]: p for p in (self.d / "tracks").glob("*.flac")}
        self.paths["Film"] = self.d / "Film.wav"
        # Кеши принадлежат одной сборке и не удерживают предыдущие экземпляры Tape.
        self.get = lru_cache(56)(self.get)
        self.leveldata = lru_cache(64)(self.leveldata)
        self.shape = lru_cache(180)(self.shape)
        self.waveimage = lru_cache(120)(self.waveimage)
        self.spectrogram = lru_cache(6)(self.spectrogram)

    def get(self, key, lo, hi):
        times = 0 if key == "Film" else TIT
        left = bar(lo - times)
        n = bar(hi) - bar(lo)
        with sf.SoundFile(self.paths[key]) as a:
            a.seek(max(0, left))
            x = a.read(frames=n + min(0, left), dtype="float32")
            if left < 0:
                x = np.pad(x, ((-left, 0), (0, 0)))
            if len(x) < n:
                x = np.pad(x, ((0, n - len(x)), (0, 0)))
        return x

    def leveldata(self, key, lo, hi, c=-1):
        x = self.get(key, lo, hi)
        if c >= 0:
            x = x[:, c]
        a = round(S / FPS)
        trim = np.pad(x, ((0, (-len(x)) % a),) + ((0, 0),) * (x.ndim - 1))
        l = np.sqrt((trim.reshape(len(trim) // a, -1) ** 2).mean(axis=-1))
        return l / (np.quantile(l, 0.98) + 0.000001)

    def level(self, key, lo, hi, b, c=-1):
        data = self.leveldata(key, lo, hi, c)
        pos = min(len(data) - 1, max(0, int((b - lo) * B * FPS)))
        return clamp(float(max(data[max(0, pos - 1) : pos + 1])))

    def shape(self, key, lo, hi, w, h, c=-1):
        x = self.get(key, lo, hi)
        if c >= 0:
            x = x[:, c]
        elif x.ndim > 1:
            x = (x[:, 0] + x[:, 1]) * 0.5
        n = round(w / 1.39)
        edges = np.linspace(0, len(x), n + 1).astype(int)
        pos = np.maximum.reduceat(x, edges[:-1])
        neg = np.minimum.reduceat(x, edges[:-1])
        g = h * 0.465 / max(np.quantile(abs(np.r_[pos, neg]), 0.998), np.max(abs(x)) * 0.67, 0.003)
        upper = np.maximum(0.58, np.minimum(h * 0.5, pos * g))
        lower = np.maximum(0.58, np.minimum(h * 0.5, -neg * g))
        xp = np.linspace(0, w, n)
        points = list(zip(xp, -upper)) + list(zip(xp[::-1], lower[::-1]))
        return path(points, True)

    def waveimage(self, key, lo, hi, w, h, c, col, fraction):
        a = sk.Surface(int(w) + 3, int(h) + 4)
        cv = a.getCanvas()
        cv.clear(0)
        cv.translate(0, h * 0.5 + 2)
        cv.drawPath(self.shape(key, lo, hi, w, h, c), pen(col if fraction == 1 else dim(col, fraction)))
        return a.makeImageSnapshot()

    def wave(self, p, key, lo, hi, x, y, w, h, col, b, c=-1, pale=0.35):
        cv = p.cv
        progress = clamp((b - lo) / (hi - lo))
        cv.drawImage(self.waveimage(key, lo, hi, w, h, c, col, pale), x, y - h / 2 - 2)
        if progress > 0:
            crop(cv, x, y - h * 0.5 - 2, w * progress, h + 4)
            cv.drawImage(self.waveimage(key, lo, hi, w, h, c, col, 1), x, y - h / 2 - 2)
            cv.restore()

    def spectrogram(self, key, lo, hi, w, h, f0, f1, col):
        z = self.get(key, lo, hi)
        a = z[:, 0] * 0.7 + z[:, 1] * 0.3
        _, t, out = sg.stft(a, fs=S, nperseg=2048, noverlap=2048 - 286, nfft=4096)
        ix = np.geomspace(f1, f0, h) * 4096 / S
        freqs2 = np.round(ix).astype(int)
        strength = abs(out[freqs2])
        db = 20 * np.log10(1e-7 + strength)
        dt = np.linspace(0, len(t) - 1, w)
        p0 = dt.astype(int)
        p1 = np.minimum(p0 + 1, len(t) - 1)
        arr = db[:, p0] * (1 - (dt - p0)) + db[:, p1] * (dt - p0)
        bright = np.clip((gaussian_filter(arr, (1.6, 0.51)) + 65) / 35, 0, 1)
        cs = np.array(
            [
                [c >> 16, (c >> 8) & 255, c & 255]
                for c in (dim(col, 0.036), dim(col, 0.145), dim(col, 0.66), col, mix(col, INK, 0.75))
            ]
        )
        img = np.empty((h, w, 4), "uint8")
        for j in range(3):
            img[:, :, j] = np.interp(bright, [0, 0.17, 0.44, 0.72, 1], cs[:, j])
        img[:, :, 3] = 255
        return rgbframe(img)

    def keys(self, kind, b):
        return [(k, d, v, 4 * b - start) for start, k, d, v in self.events[kind] if 0 <= 4 * b - start < d]
