"""Дополнительные партии, синтез переходов, обработка и контроль вершин."""

from functools import lru_cache

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from instruments import (
    TAU,
    add,
    amp,
    band,
    colored,
    env,
    fade,
    phase,
    reverb,
    stereo,
    ts,
    unit,
)
from score import CYCLE, B, Q, S, bar, hz, ix, string_notes


def phasor(t, f, cents, v, r):
    return TAU * hz(f) * t * 2 ** (cents / 1200) + v * np.sin(TAU * r * t)


@lru_cache(None)
def roller(n):
    t = ts(0.148)
    p = TAU * t * hz(n) * 0.991
    if n == 38:
        y = (
            0.049 * np.sin(p)
            + 0.118 * np.sin(2 * p - 0.4)
            + 0.116 * np.sin(3 * p - 1.9)
            + 0.018 * np.sin(4 * p - 2)
            + 0.066 * np.sin(6 * p - 2) * np.exp(-t * 6)
        )
    else:
        y = (
            0.068 * np.sin(p)
            + 0.077 * np.sin(2 * p - 0.3)
            + 0.107 * np.sin(3 * p - 1.3)
            + 0.024 * np.sin(4 * p - 2)
            + 0.066 * np.sin(6 * p - 2) * np.exp(-t * 6)
        )
    y += sum(0.025 * np.cos(p * k - 2.4) * np.exp(-t * k * 4) for k in range(7, 13))
    return y * fade(t, 0, 0.006) * (1 - 0.3 * fade(t, 0.01, 0.076)) * fade(t, 0.135, 0.082)


def cloud_note(n, d, i):
    t = ts(d + 0.5)
    y = np.zeros((len(t), 2))
    for j, cents in enumerate([-14, -5, 3, 12]):
        p = phasor(t, n, cents, 0.21, 4 + i / 5) + j * 2.0 + i * 0.7
        mono = np.sin(p) + 0.14 * np.cos(2 * p + 0.3) + 0.052 * np.sin(3 * p) + 0.025 * np.sin(4 * p)
        y += stereo(mono, [-0.4, 0.9, -0.87, 0.47][j])
    e = fade(t, 0, 0.11) * fade(t, d + 0.49, d - 0.08)
    return y * (e[:, None] * 0.023)


def chords(b0, nbar):
    y = np.zeros((bar(nbar + 1), 2), "f")
    for b in range(nbar):
        for i, k in enumerate(string_notes(b0 + b)):
            add(y, bar(b), cloud_note(k, B, i), 1.24 if i == 3 else 0.9)
    return y + reverb(y, 1.65, 151) * 0.25


@lru_cache(None)
def hazelet(n):
    t = ts(0.42)
    y = np.zeros((len(t), 2))
    for j in range(5):
        c = [-19, -9, 0, 7, 16][j]
        p = phasor(t, n, c, 0.14, 4.2 + j * 0.17) + 1.4 * j
        y += stereo(
            np.sin(p) + 0.074 * np.cos(p * 2) + 0.035 * np.sin(p * 3), [-0.6, 0.75, -0.1, -0.92, 0.93][j]
        )
    e = fade(t, 0.0, 0.019) * np.exp(-t * 2.9) * fade(t, 0.41, 0.149)
    return y * (e[:, None] * 0.047)


def hazepair(b):
    return {50: (76, 77), 45: (74, 76), 43: (72, 74), 46: (76, 77)}[CYCLE[b % 24]]


def bed(b0, nbar):
    y = np.zeros((bar(nbar + 1), 2), "f")
    for b in range(nbar):
        pair = hazepair(b0 + b)
        for j, v in enumerate([0, 3, 6, 8, 11, 14]):
            add(y, bar(b) + ix(v / 4), hazelet(pair[j % 2]), [0.95, 1, 0.76, 0.87, 0.77, 0.82][j])
    for dt in [0.319, 0.645]:
        s = round(dt * S)
        y[s:] += y[:-s, ::-1] * (0.24 if dt < 0.4 else 0.11)
    return y + reverb(y, 1.88, 325) * 0.23


def upnoise(dur=3.2):
    t = ts(dur)
    rand = np.random.default_rng(1157)
    y = np.zeros((len(t), 2), "f")
    u = t / dur
    for j in range(2):
        z = 0
        for v, w, g in [
            (1690, 60, 0.86),
            (1100, 98, 0.29),
            (1460, 140, 0.22),
            (2124, 140, 0.24),
            (2500, 330, 0.1),
            (3600, 820, 0.08),
        ]:
            x = rand.normal(size=len(t))
            z += g * unit(band(x, [v - w, v + w], order=3))
        z += 0.27 * unit(band(rand.normal(size=len(t)), [440, 2150]))
        tau = 0.004 * np.sin(3 * u + j * 0.9) + 0.012 * (u - 0.61) ** 2
        z = np.interp(t + tau, t, z)
        y[:, j] = z
    y += np.roll(y[:, ::-1], round(0.008 * S), 0) * 0.36
    y *= (0.110 * fade(u, 0, 0.695) ** 1.45 * fade(u, 1, 0.71) ** 2)[:, None]
    return y + reverb(y, 2.16, 105) * 0.37


# Частота резонанса спускается от верхнего края спектра к ре малой октавы.
# Форма взята с последних секунд записи, без семплирования.
def fly_freq(t):
    return np.maximum(144.0, 13070.0 * np.exp(-0.972 * t))


@lru_cache(None)
def orbit(speed=1.0, n=38):
    t = ts(6.18 / speed)
    u = t * speed
    fc = fly_freq(u)
    z = np.zeros((len(t), 2))
    # Скользящее окно в спектре двух слегка расстроенных пил.
    for j in range(2):
        freq = hz(n) * [0.9932, 1.0032][j]
        for h in range(1, 222):
            f = freq * h
            lo = max(0, round((np.log(13070.0 / f) - 0.35) / (0.972 * speed) * S))
            r = min(len(t), round((np.log(13070.0 / f) + 0.42) / (0.972 * speed) * S)) if h > 3 else len(t)
            if r <= lo:
                continue
            w = fc[lo:r]
            tt = t[lo:r]
            bw = np.maximum(0.050 * w, 58.0)
            g = np.exp(-0.5 * ((w - f) / bw) ** 2)
            ph = TAU * f * tt + 0.0013 * f * np.sin(4.7 * tt + 0.6 * j) + 0.47 * h
            z[lo:r, j] += np.cos(ph + 1.08 * np.arctan((f - w) / bw)) * g
        z[:, j] *= env(
            u,
            [0, 0.34, 0.78, 1.56, 2.3, 2.83, 3.52, 3.88, 4.45, 4.89, 5.3, 5.66, 6.14],
            [0, 0.008, 0.017, 0.048, 0.073, 0.101, 0.135, 0.164, 0.111, 0.106, 0.084, 0.035, 0],
        )
        p = TAU * freq * t + 0.029 * np.sin(4.3 * t)
        z[:, j] += (
            sum(
                amp(v) * np.cos(p * h + 1.24 * h)
                for h, v in enumerate([-33, -25, -24, -31, -34, -34, -35, -38, -42, -45, -45], 1)
            )
            * fade(u, 0, 0.053)
            * fade(u, 5.4, 2.7)
        )
    z = fade(u, 6.12, 5.36)[:, None] * z
    y = z * 0.78 + z[:, ::-1] * 0.27
    answer = np.zeros((len(y) + int(2.1 * S), 2), "f")
    add(answer, 0, y)
    return answer + reverb(answer, 2.8, 22) * 0.42


@lru_cache(None)
def launch():
    t = ts(1.32)
    p = phase(44 + 45 * np.exp(-t / 0.015) + 2 * np.sin(t * 11))
    z = np.tanh(1.9 * np.sin(p) + 0.28 * np.sin(2 * p - 1.5))
    return z * fade(t, 0, 0.002) * fade(t, 1.31, 0.7) * 0.35


def lift():
    t = ts(4.8)
    u = t / 4.8
    y = np.zeros((len(t), 2))
    for chan in [0, 1]:
        cf = 690 * 2 ** (3.28 * u) * [0.995, 1.005][chan]
        y[:, chan] = sum(
            (np.cos(phase(cf * (1 + 0.033 * j + 0.005 * np.sin(5 * t + j))) + j * 11.6 + chan) * 0.016)
            for j in range(-5, 6)
        )
        y[:, chan] += 0.027 * colored(t, [0, 320, 1000, 7000, 19000], [-60, -50, -28, -2, -9], 610 + chan)
    return y * (fade(u, 0, 0.97) * fade(u, 1, 0.989))[:, None]


# Резонансная фигура на шестнадцатых. Смена фа на ми слышна в 04:00.
def acid_cut(x):
    return np.interp(
        x,
        [0, 1, 1.68, 2, 2.42, 2.8, 3.2, 3.65, 4, 4.3, 4.7, 5.2, 5.68, 6],
        [390, 623, 880, 1070, 1390, 1600, 1890, 2330, 2755, 2290, 1570, 995, 710, 490],
    )


def resonant_notes(nbar=6):
    # Последняя шестнадцатая полутакта тянется через сильную долю.
    for j in range(nbar * 16):
        if j > 0 and j % 8 == 0:
            continue
        release = 0.179 if j % 8 == 7 else 0.071
        yield j, 53 if j < 64 else 52, release


def acid(nbar=6):
    y = np.zeros((bar(nbar + 1), 2), "f")
    for j, k, release in resonant_notes(nbar):
        t = ts(release + 0.012)
        rate = hz(k) * 0.997
        p = TAU * rate * t
        fc = acid_cut(j / 16) * (0.762 + 0.583 * np.exp(-t * 16.1)) * (1.008 if j % 2 == 0 else 0.991)
        y0 = np.zeros(len(t))
        for h in range(1, 32):
            f = rate * h
            dist = (f - fc) / (fc * 0.054 + 44)
            weight = np.exp(-0.64 * dist**2)
            a = 0.178 * (1060 / f) ** 0.38 * weight + 0.031 / h / (1 + (f / fc) ** 4)
            y0 += a * np.sin(p * h - 0.89 * h - 1.68 * np.arctan(dist))
        y0 = np.tanh(y0 * 2.24) / 2.25
        e = fade(t, 0, 0.005) * fade(t, release + 0.007, release - 0.020) * (0.88 + 0.12 * np.exp(-t * 18))
        add(
            y, ix(j / 4), y0 * e, [0.97, 0.99, 0.99, 0.98, 1, 1, 0.94, 1.07][j % 8], np.sin(j * 1.43) * 0.16
        )
    for beat, g in [(0.75, 0.202), (0.5, 0.106), (1.5, 0.087)]:
        m = ix(beat)
        y[m:] += g * y[:-m, ::-1]
    return y + reverb(y, 1.4, 827) * 0.19


def wind(b0, nbar):
    y = np.zeros((bar(nbar + 1), 2), "f")
    for b in range(nbar):
        k = 86 if b < 4 else 84
        if b % 6 >= 4:
            k = 84
        if (b + b0) % 24 >= 12:
            k = 91 if b % 6 < 4 else 86
        t = ts(B + 0.086)
        buf = np.zeros((len(t), 2))
        for j in range(8):
            p = (
                TAU * hz(k) * (1 + 0.006 + (j - 3.5) * 0.006) * t
                + (0.9 + 1.53 * j)
                + 2.7 * np.sin(3.2 * t + 0.8 * j)
            )
            buf += stereo(np.sin(p) + 0.115 * np.cos(p * 2), np.sin(j * 1.9) * 0.71)
        e = fade(t, 0, 0.048) * fade(t, B + 0.08, B - 0.047) * (0.79 + 0.21 * np.cos(TAU * t * 2 / Q))
        add(y, bar(b), buf * e[:, None], 0.035)
    return y + 0.27 * reverb(y, 1.7, 17)


def master(mix):
    x = band(mix, 23, "highpass", 2).astype("f")
    # Короткая упреждающая огибающая. Единый регулятор для стерео.
    pre = x * 1.018
    z = np.max(abs(pre), axis=1)
    v = maximum_filter1d(z, 2 * round(0.008 * S) + 1, mode="nearest")
    v = uniform_filter1d(v, round(0.008 * S))
    g = np.minimum(1.0, 0.97 / np.maximum(v, 0.1))
    y = pre * g[:, None]
    a = np.abs(y)
    y = np.where(a < 0.73, y, np.sign(y) * (0.73 + 0.158 * np.tanh((a - 0.73) / 0.158)))
    y[:120] *= np.linspace(0, 1, 120)[:, None]
    y[-round(S * 0.33) :] *= np.linspace(1, 0, round(S * 0.33))[:, None]
    return (y * 0.913).astype("f")
