"""Инструменты. Все генераторы получают только ноты, время и настройки тембра."""

from functools import lru_cache

import numpy as np
from scipy import signal as sg
from scipy.interpolate import PchipInterpolator

from score import S, hz

PI = np.pi
TAU = 2 * PI
rng = np.random.default_rng(20261226)


def ts(dur):
    return np.arange(round(dur * S)) / S


def amp(x):
    return 10.0 ** (x / 20.0)


def unit(x):
    return x / np.std(x)


def env(t, dt, values):
    return np.interp(t, dt, values)


def fade(t, a, b):
    z = np.clip((t - a) / (b - a), 0.0, 1.0)
    return z * z * (3 - 2 * z)


def band(x, fs, kind="bandpass", order=2):
    return sg.sosfilt(sg.butter(order, fs, btype=kind, fs=S, output="sos"), x, axis=0)


def rms(x):
    return np.sqrt(np.mean(x.astype(float) ** 2))


def phase(freq):
    return TAU / S * np.cumsum(freq)


def mono_pair(x):
    return np.column_stack([x, x])


def stereo(x, pan=0):
    if x.ndim == 1:
        return x[:, None] * np.sqrt([1 - pan, 1 + pan])
    return x * np.sqrt([1 - pan, 1 + pan])


def add(buf, at, x, g=1.0, pan=0.0):
    off = round(at)
    l = min(len(x), len(buf) - off)
    if l > 0:
        buf[off : off + l] += stereo(x[:l], pan) * g


# Бочка. Быстрый изгиб тона и спад уровня измерены отдельно на первых ударах.
# Точки задают число периодов осциллятора. Кубическая интерполяция даёт непрерывную высоту.
KT = [
    0,
    0.8,
    1.9,
    3.2,
    4.5,
    5.6,
    6.5,
    8,
    12,
    16,
    20,
    24,
    28,
    32,
    36,
    40,
    44,
    48,
    52,
    56,
    60,
    64,
    68,
    72,
    76,
    80,
    84,
    88,
    92,
    96,
    100,
    104,
    108,
    112,
    116,
    126,
    136,
    146,
    156,
    166,
    176,
    186,
    196,
    208,
    215,
]
KC = [
    0.84,
    2.06,
    3.39,
    4.65,
    5.73,
    6.42,
    6.62,
    7.03,
    8.12,
    9.08,
    9.83,
    10.58,
    11.18,
    11.81,
    12.32,
    12.81,
    13.26,
    13.64,
    14.05,
    14.38,
    14.71,
    15.06,
    15.31,
    15.64,
    15.86,
    16.16,
    16.35,
    16.61,
    16.78,
    17,
    17.18,
    17.35,
    17.56,
    17.75,
    17.91,
    18.29,
    18.76,
    19.02,
    19.32,
    19.60,
    19.82,
    20.05,
    20.33,
    20.65,
    20.82,
]
KAMP = [
    0,
    0.44,
    0.47,
    0.47,
    0.42,
    0.48,
    0.46,
    0.73,
    0.66,
    0.61,
    0.74,
    0.70,
    0.78,
    0.79,
    0.81,
    0.8,
    0.79,
    0.8,
    0.85,
    0.82,
    0.8,
    0.86,
    0.79,
    0.78,
    0.69,
    0.7,
    0.63,
    0.67,
    0.58,
    0.61,
    0.57,
    0.61,
    0.56,
    0.46,
    0.33,
    0.23,
    0.14,
    0.19,
    0.27,
    0.22,
    0.14,
    0.085,
    0.025,
    0.003,
    0,
]
KCURVE = PchipInterpolator(KT, KC)


def kickfreq(ms):
    return KCURVE.derivative()(ms) * 1000


@lru_cache(None)
def kick():
    t = ts(0.215) * 1000
    p = TAU * KCURVE(t)
    g = env(t, KT, KAMP)
    x = np.cos(p) * g - 0.044 * (np.cos(2 * p + 0.5) - 0.42 * np.sin(3 * p)) * g
    x += 0.047 * np.sin(phase(850 * np.exp(-t * 0.06) + 140)) * np.exp(-t * 0.034) * fade(t, 2, 5)
    x += 0.038 * np.sin(p * 2 - 0.6) * np.exp(-t * 0.052) * fade(t, 0, 3)
    # Небольшой перегруз низкой части и пара тихих призвуков мембраны.
    x += (
        g
        * (0.118 * np.sin(3 * p - 0.75) + 0.035 * np.cos(4 * p + 0.8) + 0.029 * np.cos(5 * p))
        * fade(t, 26, 61)
        * fade(t, 152, 75)
    )
    x += g * 0.015 * np.sin(phase(530.0 - 0.54 * t)) * fade(t, 0, 12) * fade(t, 113, 67)
    x += 0.071 * np.cos(TAU * 0.192 * t - 1.113) * np.exp(-t * 0.008) * fade(t, 0, 8) * fade(t, 107, 74)
    return (x * fade(t, 0, 0.22) * fade(t, 214, 194)).astype("f")


# Спектр баса быстро темнеет. Фазы подвижны от запуска к запуску.
AP = [
    0.25,
    0.205,
    0.043,
    0.043,
    0.070,
    0.079,
    0.068,
    0.060,
    0.052,
    0.042,
    0.036,
    0.030,
    0.024,
    0.020,
    0.017,
    0.014,
    0.012,
    0.010,
    0.009,
    0.008,
    0.007,
    0.005,
    0.004,
    0.003,
    0.002,
    0.002,
    0.001,
]
PH = [
    -1.33,
    2.18,
    1.2,
    2.57,
    2.54,
    2.7,
    3.06,
    3.58,
    4.04,
    4.54,
    5.10,
    5.65,
    6.3,
    6.98,
    7.7,
    8.5,
    9.3,
    10,
    10.9,
    11.77,
    12.65,
    13.65,
    14.6,
    15.5,
    16.4,
    17.4,
    18.3,
]


@lru_cache(None)
def bass(n=38, d=0.172, variant=0, partials=27):
    t = ts(d + 0.08)
    f = hz(n) * 0.993
    shift = variant * 0.825
    x = np.zeros(len(t))
    for m, (g, p) in enumerate(zip(AP[:partials], PH), 1):
        tone = TAU * t * f * m + p + m * shift
        if m == 1:
            y = g * (1.0 + 0.04 * fade(t, 0.022, 0.064))
            tone += 0.14 * fade(t, 0.021, 0.04) + 0.12 * fade(t, 0.105, 0.177)
        elif m <= 4:
            tone += -0.53 * fade(t, 0.015, 0.084) + 0.23 * fade(t, 0.08, 0.17)
            y = g * (0.92 + 0.08 * np.exp(-t * 18)) if m == 2 else g * (0.53 + 0.57 * np.exp(-t * 17))
        else:
            y = (
                g
                * (0.24 + 0.94 * np.exp(-np.maximum(t - 0.009, 0) * (22 + 1.5 * (m - 5))))
                * np.exp(-t * t * max(0, m - 4.5) ** 2 * 5.85)
            )
            tone += 0.32 * fade(t, 0.07, 0.132)
        x += y * np.cos(tone)
    x *= fade(t, 0.000, 0.0095) * (1 - 0.685 * fade(t, d - 0.01, d + 0.031)) * fade(t, d + 0.069, d + 0.021)
    return x.astype("f")


# Шумовые инструменты. Предварительно придаём шуму форму, затем управляем огибающей.
def colored(t, f, db, seed):
    src = np.random.default_rng(seed).normal(size=len(t))
    p = np.fft.rfft(src)
    curve = np.interp(np.fft.rfftfreq(len(src), 1 / S), f, db)
    return unit(np.fft.irfft(p * amp(curve), len(src)))


@lru_cache(None)
def hat(opened=True, variant=0):
    t = ts(0.32 if opened else 0.071)
    if opened:
        fr = [
            0,
            1000,
            1440,
            1630,
            1650,
            1690,
            2300,
            2800,
            3410,
            4035,
            4064,
            4189,
            4310,
            4610,
            5410,
            5900,
            6220,
            6750,
            7370,
            7610,
            8100,
            8545,
            8570,
            9340,
            10700,
            12200,
            14200,
            15900,
            18500,
            20000,
            21999,
        ]
        lv = [
            -68,
            -50,
            -27,
            -13,
            8,
            -16,
            -12,
            -5,
            -6,
            4,
            5,
            4,
            1,
            -6,
            -7,
            -3,
            1,
            -3,
            -5,
            2,
            -4,
            3,
            -2,
            -6,
            -4,
            -4,
            -11,
            -9,
            -10,
            -15,
            -55,
        ]
        e = amp(
            env(
                t,
                [0, 0.002, 0.012, 0.05, 0.058, 0.095, 0.118, 0.14, 0.164, 0.19, 0.223, 0.3, 0.32],
                [-40, -22, -22, -22, -25, -26.1, -26.5, -28, -32, -41, -48, -64, -74],
            )
        )
    else:
        fr = [0, 1700, 3500, 5300, 6200, 7300, 8000, 10500, 12000, 13500, 16100, 19000, 22050]
        lv = [-70, -36, -19, -10, -4, -1, -4, -1, -4, -9, -6, -8, -36]
        e = amp(
            env(t, [0, 0.001, 0.01, 0.021, 0.033, 0.045, 0.068], [-50, -22.5, -25, -28.5, -35, -45, -72])
        )
    x = colored(t, fr, lv, 905 + variant)
    y = colored(t, fr, lv, 410 + variant)
    if opened:
        x += 0.21 * np.sin(TAU * 1578 * t) + 0.19 * np.sin(TAU * 1648 * t - 0.45)
        x += sum(0.231 * np.cos(TAU * v * t + v * 0.13) for v in [1649, 4058, 4190, 7608, 8545, 6171])
    m = 0.93 * x + 0.28 * y
    side = 0.204 * colored(t, fr, lv, 345 + variant)
    return (
        np.column_stack([m + side, m - side])
        * (e * fade(t, 0, 0.0007) * fade(t, t[-1], t[-1] - 0.015))[:, None]
    )


@lru_cache(None)
def clap(variant=0):
    t = ts(0.425)
    fr = [
        0,
        260,
        460,
        650,
        775,
        880,
        1094,
        1320,
        1530,
        1780,
        2120,
        2360,
        2630,
        3120,
        4430,
        5720,
        7460,
        9750,
        12200,
        14500,
        22100,
    ]
    lv = [-82, -42, -26, -18, -14, -9, -1, 1, 0, -4, -4, -2, -6, -8, -13, -18, -20, -23, -25, -38, -66]
    x = colored(t, fr, lv, 215 + variant)
    y = colored(t, fr, lv, 580 + variant)
    side = colored(t, fr, lv, 780 + variant)
    e = sum(
        v * np.exp(-np.maximum(0, t - p) / d) * fade(t, p, p + 0.00045)
        for p, d, v in [
            (0.0, 0.005, 0.17),
            (0.009, 0.005, 0.132),
            (0.019, 0.005, 0.108),
            (0.029, 0.006, 0.108),
            (0.036, 0.014, 0.16),
        ]
    )
    body = unit(band(x, [950, 2520]))
    m = x * e * (1 + 0.34 * fade(t, 0.044, 0.011)) + body * 0.033 * np.exp(-t / 0.047)
    bright = unit(band(y, [3900, 10350]))
    m += bright * 0.065 * np.exp(-t / 0.034) * fade(t, 0, 0.0006)
    m += unit(band(side, [1420, 3100])) * 0.018 * np.exp(-t / 0.115) * fade(t, 0, 0.022)
    tail = amp(env(t, [0, 0.026, 0.058, 0.1, 0.23, 0.41], [-65, -36, -34, -36, -46, -80])) * fade(
        t, 0.42, 0.32
    )
    return np.column_stack(
        [m + 0.23 * y * e + (y + side * 0.83) * tail, m - 0.23 * y * e + (y - side * 0.83) * tail]
    )


@lru_cache(None)
def crash(reverse=False):
    t = ts(2.38)
    f = [
        0,
        500,
        900,
        1300,
        1600,
        2300,
        2900,
        3450,
        4000,
        4550,
        4900,
        5150,
        6000,
        7400,
        8900,
        11400,
        13000,
        17000,
        21300,
    ]
    p = [-80, -34, -28, -22, -11, -9, -9, -6, -4, -7, 3, -5, -5, -8, -8, -11, -13, -16, -55]
    x = colored(t, f, p, 370)
    y = colored(t, f, p, 707)
    m = colored(t, f, p, 597)
    w = sum(np.sin(TAU * v * t + v + t * t * 12) for v in [3422, 4211, 4902, 6184, 8205]) * 0.14
    a = np.column_stack([m * 0.76 + x * 0.64 + w, m * 0.76 + y * 0.64 + w])
    a *= (0.098 * np.exp(-t * 2.9) * fade(t, 0, 0.002) * fade(t, t[-1], 1.8))[:, None]
    return a[::-1].copy() if reverse else a


@lru_cache(None)
def sine(k, ms, lvl=1, phi=0):
    t = ts(ms * 0.001 + 0.012)
    e = (
        fade(t, 0, 0.0035)
        * (0.76 + 0.24 * np.exp(-t * 6))
        * fade(t, ms * 0.001 + 0.005, ms * 0.001 - 0.003)
    )
    return np.sin(TAU * hz(k) * 1.00048 * t + phi) * lvl * e


# Два разных времени, измерены в отрезке 01:43–02:10.
DL, DR = 14250, 9445


def space(x, wet=1.0):
    # Замкнутый канал с обратной связью и перекрёстными посылами.
    y = x.copy()
    for i in range(1, 10):
        n = DL * i
        if n >= len(x):
            break
        y[n:] += (0.515**i) * x[:-n]
    z = 0.26 * x + 0.52 * (y - x)
    r = x.copy()
    for i in range(1, 11):
        n = DR * i
        if n >= len(x):
            break
        r[n:] += (0.56 ** (i - 1)) * z[:-n]
    out = np.column_stack([y, r]) - x[:, None]
    return x[:, None] + out * wet


def reverb(x, seconds=1.8, seed=912):
    a = ts(seconds)
    rand = np.random.default_rng(seed)
    if x.ndim == 1:
        x = mono_pair(x)
    ans = np.zeros_like(x)
    for c in range(2):
        ir = rand.normal(size=len(a)) * fade(a, 0.014, 0.034) * np.exp(-6.7 * a / seconds)
        ir = band(ir, [245, 6500], order=2)
        ir /= np.linalg.norm(ir)
        ans[:, c] = sg.oaconvolve(x[:, c], ir.astype("f"))[: len(x)]
    return ans
