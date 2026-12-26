"""Синтез звука. По умолчанию в заставке звучат семь тактов из финала."""

import argparse
import json
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from scipy import signal as sg

from instruments import (
    TAU,
    add,
    band,
    bass,
    clap,
    crash,
    fade,
    hat,
    kick,
    reverb,
    sine,
    space,
)
from score import (
    BPM,
    CODA,
    CYCLE,
    DROP,
    END,
    NB,
    NQ,
    QUOTES,
    TIT,
    B,
    N,
    Q,
    S,
    arp_notes,
    bar,
    bassline,
    ix,
    lead,
    pulse,
    replies,
    string_notes,
)
from signalvoice import gestures, speaking
from voices import (
    acid,
    bed,
    chords,
    hazepair,
    launch,
    lift,
    master,
    orbit,
    resonant_notes,
    roller,
    upnoise,
    wind,
)

NAMES = [
    "Original",
    "Kick",
    "Bass",
    "Percussion",
    "Arpeggio",
    "Theme",
    "Echo",
    "Backing",
    "Resonance",
    "FX",
    "Signal",
]


def blank():
    return np.zeros((N, 2), dtype="f")


class Prod:
    def __init__(self):
        self.tr = {k: blank() for k in NAMES}
        self.midi = {}
        self.taps = []

    def key(self, part, b, n, d, v=100):
        self.midi.setdefault(part, []).append((float(b), int(n), float(d), min(127, round(v))))

    def hit(self, b, inst, key, sound, g=1, pan=0, d=0.23):
        add(self.tr[inst], ix(b), sound, g, pan)
        self.key("Drums", b, key, d, g * 99)

    def drum(self, b, kind="groove", g=0.96, cr=False):
        for i in range(4):
            t = 4 * b + i
            self.hit(t, "Kick", 36, kick(), g, d=0.45)
            if kind in ("groove", "hat", "hats", "drop"):
                self.hit(
                    t + 0.5, "Percussion", 46, hat(True, i % 2), 0.90 if kind != "drop" else 0.99, d=0.37
                )
            if kind in ("groove", "hats", "drop"):
                self.hit(t, "Percussion", 42, hat(False, 0), 1.01 if kind == "drop" else 0.88, -0.12, 0.084)
                self.hit(
                    t + 0.25,
                    "Percussion",
                    42,
                    hat(False, 1),
                    0.48 if kind == "drop" else 0.39,
                    -0.33,
                    0.076,
                )
            if kind == "drop" and i % 2 == 1:
                self.hit(t, "Percussion", 46, hat(True, 3), 0.551, pan=0.31, d=0.396)
            if kind in ("groove", "drop") and i % 2 == 1:
                self.hit(t, "Percussion", 39, clap(i // 2), 1.215 if kind == "drop" else 1.15, -0.03, 0.23)
        if cr:
            self.hit(4 * b, "Percussion", 49, crash(), 1.03, d=3.4)

    def bass(self, b, p=0, g=1, extra=True, partials=27, short=False):
        for i, k, d, v in bassline(p, extra):
            dt = d * Q * (0.87 if short else 1.0)
            so = bass(k, round(dt, 5), int(i), partials)
            add(self.tr["Bass"], bar(b) + ix(i) + round(0.0092 * S), so, v * g)
            self.key("Bass", b * 4 + i, k, d, 104 * g * v)

    def rolling(self, b, p, g=0.94):
        for i, k, v in pulse(p):
            add(self.tr["Bass"], bar(b) + ix(i) + 128, roller(k), g * v)
            self.key("Pulse", 4 * b + i, k, 0.217, g * v * 97)

    def tones(self, b0, nbar, p0, kind="Arpeggio", wet=1.0, gain=1.0, slow=1, tail=None):
        # Огибающие построены по длительности снятых нот. Дополнительная шина эха изолирована.
        x = np.zeros(bar(nbar + 2), "f")
        for b in range(0, nbar, slow):
            p = p0 + b // slow
            onsets = (
                [(i * 4, k, v * slow) for i, (k, v) in enumerate(zip(arp_notes(p), [251, 238, 261, 226]))]
                if kind == "Arpeggio"
                else lead(p)
            )
            for j, (i, k, ms) in enumerate(onsets):
                t = 4 * b + slow * i / 4
                off = ix(t) + int(50 * (1 + np.sin((p * 3 + j) * 1.1)))
                phi = (13.22 * p + 1.065 * j + 8.12 * (kind == "Theme")) % TAU
                # Вторая партия звучит выше. Верхние ноты сделаны тише при прослушивании соло.
                level = (0.245 if kind == "Arpeggio" else 0.301) * gain
                sound = sine(k, ms, level, phi)
                x[off : off + len(sound)] += sound
                self.key(kind, 4 * b0 + t, k, (ms * 0.001) / Q, round(96 * gain))
                self.taps.append([kind, 4 * b0 + t, k, ms])
        y = space(x) - x[:, None]
        if isinstance(wet, tuple):
            a, c = wet
            m = fade(np.arange(len(x)), bar(a) - 300, bar(a) + 230)
            y[:, 1] *= m
            if c > 0:
                m = fade(np.arange(len(x)), bar(c) - 310, bar(c) + 170)
                y[:, 0] *= m
        else:
            y *= wet
        # Тонкое пространство на возврате.
        if wet == 1 or isinstance(wet, tuple):
            y += 0.037 * reverb(y, 1.27, 1881)
        if tail is not None:
            trim = fade(np.arange(len(x)), bar(tail) + 298, bar(tail) - 192)
            y *= trim[:, None]
        add(self.tr[kind], bar(b0), x)
        add(self.tr["Echo"], bar(b0), y)

    def answer(self, b0, nbar, p0, g=1):
        a = np.zeros(bar(nbar + 1), "f")
        for b in range(nbar):
            for i, k, v in replies(p0 + b):
                u = ix(4 * b + i)
                y = sine(k, 78, 0.157 * v * g, i * 1.7)
                a[u : u + len(y)] += y
                self.key("Answer", 4 * (b0 + b) + i, k, 0.178, v * 84)
        add(self.tr["Backing"], bar(b0), space(a, 0.54))

    def haze(self, b0, nbar, p0, g=0.78, ramp=None):
        z = bed(p0, nbar)
        if ramp:
            z *= fade(np.arange(len(z)), bar(ramp[0]), bar(ramp[1]))[:, None]
        add(self.tr["Backing"], bar(b0), z, g)
        for b in range(nbar):
            for j, v in enumerate([0, 3, 6, 8, 11, 14]):
                self.key("Vapour", 4 * (b0 + b) + v / 4, hazepair(b + p0)[j % 2], 0.49, 68 * g)

    def resonant(self, b0, g=1.0):
        add(self.tr["Resonance"], bar(b0), acid(), g)
        for i, k, release in resonant_notes():
            self.key("Resonance", 4 * b0 + i / 4, k, release / Q, 95 * g)

    def strings(self, b0, p0, g):
        add(self.tr["Backing"], bar(b0), chords(p0, 6), g)
        for b in range(6):
            for k in string_notes(p0 + b):
                self.key("Pad", 4 * (b0 + b), k, 3.96, 69 * g)

    def fx(self, b, z, g=1.0):
        add(self.tr["FX"], bar(b), z, g)

    def arrange(self):
        # По одному собираем ритм.
        for b in range(7, 11):
            self.drum(b, "k")
            if b >= 9:
                self.bass(b, extra=False)
        for b in range(11, 15):
            self.bass(b, partials=1 if b == 11 else 27, extra=b >= 13, g=1.11 if b == 11 else 1.0)
        for b in range(15, 23):
            if b == 22:
                self.bass(b)
                continue
            self.drum(b, ("hat", "hats")[b - 15] if b < 17 else "groove", cr=b == 19)
            if b >= 19:
                self.bass(b)
        # Арпеджио в двух темпах. Открываем стереозадержку по сторонам.
        self.tones(23, 2, 0, slow=2, wet=0)
        self.tones(25, 2, 0, wet=0)
        self.tones(27, 4, 0, wet=(2, 0), tail=4)
        self.tones(31, 6, 0, "Theme", wet=(4, 4), gain=0.868)
        self.tones(37, 12, 6, "Arpeggio")
        self.tones(37, 12, 6, "Theme")
        # Сначала тихо возникает фон, затем появляется работа фильтра.
        self.haze(43, 6, 12, 1.05, (1.2, 4.9))
        self.tones(49, 6, 18, "Arpeggio", gain=0.94)
        self.tones(49, 6, 18, "Theme", gain=0.98)
        self.haze(49, 6, 18, 0.97)
        self.fx(49, launch(), 0.72)
        self.fx(49, orbit(1.045), 0.57)
        self.hit(49 * 4, "Percussion", 49, crash(), 0.92, d=3.4)
        for b in range(49, 55):
            self.bass(b, 18 + b - 49, 0.85, extra=False)
        self.resonant(55, 1)
        self.tones(57, 4, 2, "Arpeggio", gain=0.75)
        for b in range(57, 61):
            self.bass(b, b - 55, 0.82, extra=False)
        self.fx(59, upnoise(), 0.6)
        # Шесть тактов разгона на материале из 03:02–03:12.
        self.tones(61, 6, 18, "Arpeggio", gain=0.95)
        self.tones(61, 6, 18, "Theme", gain=0.98)
        self.haze(61, 6, 18, 1.06)
        self.answer(61, 6, 18, 0.91)
        for b in range(61, 67):
            self.bass(b, 18 + b - 61, 0.92, False)
        for b in [61, 65, 66]:
            self.hit(b * 4, "Percussion", 49, crash(), 0.81, d=3.4)
        self.fx(61, launch(), 1.03)
        self.fx(61, orbit(1.01), 0.84)
        self.fx(65, launch(), 0.83)
        self.fx(67 - 4.75 / B, lift(), 1.06)
        self.fx(67 - len(crash()) / NB, crash(True), 0.80)
        # Малый барабан фильтруется, частота ударов растёт перед возвратом бочки.
        for j in range(16):
            beat = 65 * 4 + j * 0.5
            self.hit(beat, "Percussion", 38, clap(j % 2), 0.19 + 0.031 * j, pan=0.15 * np.sin(j))
            if j >= 8:
                self.hit(
                    beat + 0.25,
                    "Percussion",
                    38,
                    clap((j + 1) % 2),
                    0.36 + 0.017 * j,
                    pan=-0.12 * np.sin(j),
                )
        for j in range(4):
            self.hit(66 * 4 + j, "Kick", 36, kick(), 0.56 + 0.103 * j)
        # Полный цикл и шесть тактов клубного продолжения.
        self.tones(DROP, 30, 0, "Arpeggio", gain=0.84)
        self.tones(DROP, 24, 0, "Theme", gain=0.919)
        self.answer(DROP, 24, 0, 0.966)
        for j in range(30):
            b = DROP + j
            self.drum(b, "drop", 1.036, cr=(j in [0, 6, 12, 18, 22, 23, 24]))
            self.bass(b, j, 0.975, extra=False, short=False)
            self.rolling(b, j, 1.19 if CYCLE[j % 24] == 50 else 1.03)
        for j in [0, 12]:
            self.fx(DROP + j, orbit(1.026), 0.67)
        for j in [4, 10, 16, 22]:
            self.fx(DROP + j + 0.47, orbit(1.96), 0.56)
        for b in [DROP + 11, DROP + 23]:
            for i in [1, 2, 3]:
                self.hit(b * 4 + i, "Percussion", 49, crash(), 0.40 + 0.1 * i, d=0.89)
        self.strings(CODA, 0, 1.43)
        self.resonant(CODA, 0.97)
        # Ещё один верхний голос в 04:35. Резонанс движется внутри каждой ноты.
        add(self.tr["Signal"], bar(CODA), speaking(), 1.14)
        for pos, k, d, _ in gestures():
            self.key("Signal", 4 * CODA + pos, k, d, 101)
        add(self.tr["Backing"], bar(CODA), wind(0, 6), 1.0)
        # Последние две фигуры из конца микса и уход в тишину.
        self.tones(END, 2, 0, "Arpeggio", gain=0.96)
        self.fx(END, orbit(), 1.03)
        # Короткие естественные отражения комнаты.
        a = self.tr["Percussion"]
        a += 0.176 * reverb(a, 0.65, 502)
        # Подчёркиваем щелчок в середине спектра, оставляя место для чистого тона темы.
        freq, q, boost = 2530, 1.55, 2.8
        w = 2 * np.pi * freq / S
        alpha = np.sin(w) / (2 * q)
        shape = 10 ** (boost / 40)
        a[:] = sg.lfilter(
            [1 + alpha * shape, -2 * np.cos(w), 1 - alpha * shape],
            [1 + alpha / shape, -2 * np.cos(w), 1 - alpha / shape],
            a,
            axis=0,
        )
        # Сглаживаем одиночные самые верхние пики синтезированных хэтов.
        a[:] = band(a, 19000, "low", order=2)
        # Мягкое насыщение и негромкие ранние отражения баса.
        xb = self.tr["Bass"]
        xb[:] = 0.72 * xb + 0.28 * np.tanh(2.4 * xb) / 2.14
        xb += 0.045 * reverb(xb, 0.27, 161)
        # Тонкое раннее отражение верхних обертонов баса при входе всей группы.
        low = xb[bar(DROP) :]
        delay = round(0.0126 * S)
        side = band(low[:-delay].mean(axis=1), [103, 790], order=2) * 0.141
        low[delay:, 0] += side
        low[delay:, 1] -= side
        # Складываем естественные хвосты первых трёх гармоник.
        for ch in ("Theme", "Arpeggio"):
            o = self.tr[ch]
            o[:] = o + 0.0083 * np.tanh(9.4 * o) ** 3
        for name, buf in self.tr.items():
            if name != "Original":
                buf[: bar(TIT)] = 0
                buf[-int(S * 0.46) :] *= np.linspace(1, 0, int(S * 0.46))[:, None]

    def quote(self, source):
        # Только здесь читается внешняя запись для сравнения.
        pos = 0
        if source is None:
            return
        if str(source).lower().endswith(".flac"):
            quote, rate = sf.read(source, dtype="float32", always_2d=True)
            if rate != S or quote.shape != (bar(TIT), 2):
                raise ValueError("Intro.flac must be 12 seconds long")
            self.tr["Original"][: bar(TIT)] = quote
            return
        with sf.SoundFile(source) as src:
            if src.samplerate != S or src.channels != 2:
                raise ValueError("The intro requires a 44.1 kHz stereo copy of Space Club Mix")
            # libsndfile при seek в MP3 может декодировать на несколько кадров иначе.
            samples = src.read(dtype="float32")
            if len(samples) < round(459 * S):
                raise ValueError("Use the full Space Club Mix recording")
            for i, (start, bars) in enumerate(QUOTES):
                n = bar(bars)
                u = round(start * S)
                z = samples[u : u + n].copy()
                z[:147] *= np.linspace(0, 1, 147)[:, None]
                l = 512 if i == 0 else 1400
                z[-l:] *= np.linspace(1, 0, l)[:, None]
                self.tr["Original"][pos : pos + n] = z * (0.802 if i == 0 else 0.774)
                pos += n
            assert pos == bar(TIT)

    def emit(self, d, stems=False, intro="original"):
        d = Path(d)
        d.mkdir(exist_ok=True, parents=True)
        if stems:
            (d / "tracks").mkdir(exist_ok=True)
        mix = blank()
        for i, (name, tr) in enumerate(self.tr.items()):
            print(name, "peak", round(float(np.max(abs(tr))), 3))
            if i > 0:
                mix += tr
            if stems and i > 0:
                sf.write(d / "tracks" / f"{i:02}-{name}.flac", tr[bar(TIT) :] * 0.5, S, subtype="PCM_24")
        y = master(mix)
        if intro == "synth":
            # Последний такт разгона и первая фраза готового синтеза.
            head = y[: bar(TIT)]
            head[:] = y[bar(DROP - 1) : bar(DROP - 1 + TIT)]
            head[:147] *= np.linspace(0, 1, 147)[:, None]
            head[-1400:] *= np.linspace(1, 0, 1400)[:, None]
        else:
            y[: bar(TIT)] = self.tr["Original"][: bar(TIT)]
        assert np.all(np.isfinite(y))
        assert np.max(abs(y)) < 1
        sf.write(d / "Film.wav", y, S, subtype="PCM_24")
        sf.write(d / "PPK-Synth.wav", y[bar(DROP) :], S, subtype="PCM_24")
        (d / "events.json").write_text(json.dumps(dict(self.midi), indent=None), encoding="utf-8")
        (d / "intro.json").write_text(json.dumps({"mode": intro}), encoding="utf-8")
        self.to_midi(d / "PPK-Synth.mid", DROP * 4)
        self.to_midi(d / "Film.mid", 0)
        return y

    def to_midi(self, path, from_beat):
        mf = mido.MidiFile(ticks_per_beat=960)
        base = mf.add_track("PPK · 140")
        base.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM)))
        base.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
        total_ticks = round(960 * (N / NQ - from_beat))
        base.append(mido.MetaMessage("end_of_track", time=total_ticks))
        count = 0
        for name, events in self.midi.items():
            if count == 9:
                count += 1
            ch = 9 if name == "Drums" else count
            if name != "Drums":
                count += 1
            notes = sorted((b, n, d, v) for b, n, d, v in events if b >= from_beat)
            if not notes:
                continue
            track = mf.add_track(name)
            pr = {
                "Arpeggio": 80,
                "Theme": 80,
                "Pad": 50,
                "Bass": 38,
                "Pulse": 39,
                "Resonance": 81,
                "Answer": 80,
                "Vapour": 89,
                "Signal": 85,
            }
            if name in pr:
                track.append(mido.Message("program_change", channel=ch, program=pr[name]))
            times = []
            # На каждой клавише закрываем предыдущую ноту перед следующей атакой.
            next_attack = {}
            for b, n, d, v in reversed(notes):
                on = round(960 * (b - from_beat))
                off = min(round(960 * (b + d - from_beat)), next_attack.get(n, total_ticks))
                if off > on:
                    times.extend([(on, 1, n, v), (off, 0, n, 0)])
                next_attack[n] = on
            t = 0
            for off, hit, k, v in sorted(times):
                track.append(
                    mido.Message(
                        "note_on" if hit else "note_off", note=k, velocity=v, time=off - t, channel=ch
                    )
                )
                t = off
        mf.save(path)


def build(path, out, stems=False, no_intro=False):
    if path is not None and no_intro:
        raise ValueError("Choose a single intro mode")
    mode = "original" if path is not None else ("silent" if no_intro else "synth")
    p = Prod()
    p.quote(path)
    p.arrange()
    p.emit(out, stems, intro=mode)


if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    inputs = arg.add_mutually_exclusive_group()
    inputs.add_argument("--mp3", "--intro", dest="mp3", type=Path)
    inputs.add_argument("--no-intro", action="store_true")
    arg.add_argument("--out", default="render")
    arg.add_argument("--stems", action="store_true")
    a = arg.parse_args()
    build(a.mp3, a.out, a.stems, a.no_intro)
