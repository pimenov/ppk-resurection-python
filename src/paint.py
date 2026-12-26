"""Рисование в пикселях 1920×1080. Геометрия и шрифты, без внешних картинок."""

import math
import os
from functools import lru_cache

import numpy as np
import skia as sk

W, H = 1920, 1080
PAPER = 0xF5F3E9
INK = 0x142321
TEXT = 0x4F615F
MID = 0x6F7C76
RULE = 0xD7D9CD
DARK = 0x233836
OFF = 0xE5E8DE
WHITE = 0xFFFEF9
TEAL = 0x00776A
TEALD = 0x005A55
ORANGE = 0xCB4822
AMBER = 0xBD6D15
PURPLE = 0x764BA1
BLUE = 0x285F98
RED = 0xAC3551
L = 88
R = 1832
COLS = [
    ORANGE,
    ORANGE,
    TEAL,
    ORANGE,
    ORANGE,
    TEAL,
    TEAL,
    PURPLE,
    PURPLE,
    PURPLE,
    BLUE,
    ORANGE,
    ORANGE,
    TEAL,
    PURPLE,
    TEAL,
]


def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3.0 - 2 * x)


def clamp(x):
    return min(max(x, 0.0), 1.0)


def mix(a, b, t):
    r = clamp(t)
    return sum(round(((a >> k) & 255) * (1.0 - r) + ((b >> k) & 255) * r) << k for k in (16, 8, 0))


def color(c, alpha=1.0):
    return int(c) | (round(clamp(alpha) * 255) << 24)


def dim(c, r=0.23):
    return mix(PAPER, c, r)


def stamp(s):
    s = max(0, int(s))
    return f"{s // 60:02}:{s % 60:02}"


@lru_cache(2048)
def pen(c=INK, w=0, a=1):
    p = sk.Paint(AntiAlias=True, Color=color(c, a))
    if w:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    return p


mgr = sk.FontMgr.RefDefault()


@lru_cache(48)
def face(name, w):
    family = {"sans": "Avenir Next", "mono": "Menlo", "hel": "Helvetica Neue"}[name]
    for n in [family, "DejaVu Sans Mono" if name == "mono" else "DejaVu Sans"]:
        f = mgr.matchFamilyStyle(n, sk.FontStyle(w, 5, sk.FontStyle.kUpright_Slant))
        if f and f.unicharToGlyph(ord("П")):
            return f
    raise RuntimeError("Нужна гарнитура с кириллицей")


@lru_cache(480)
def font(size, wt=500, family="sans"):
    f = sk.Font(face(family, wt), float(size))
    f.setEdging(sk.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    f.setHinting(sk.FontHinting.kNone)
    f.setLinearMetrics(True)
    return f


def path(points, closed=False):
    p = sk.Path()
    p.addPoly(points, closed)
    return p


def rect(x, y, w, h):
    return sk.Rect.MakeXYWH(x, y, w, h)


def fmtfreq(x):
    return f"{round(x):,}".replace(",", " ") + " Гц"


def gradient(pts, colors, stops=None):
    s = sk.GradientShader.MakeLinear(pts, [color(c) for c in colors], stops)
    return sk.Paint(AntiAlias=True, Shader=s)


def crop(cv, x, y, w, h):
    cv.save()
    cv.clipRect(rect(x, y, w, h), doAntiAlias=True)


def width(s, sz, wt=500, fam="sans"):
    return font(sz, wt, fam).measureText(s)


@lru_cache(4096)
def textdata(s, sz, wt, fam):
    f = font(sz, wt, fam)
    if not all(f.textToGlyphs(s)):
        fam = "hel" if fam != "mono" else "mono"
        f = font(sz, wt, fam)
        if not all(f.textToGlyphs(s)):
            raise ValueError("Отсутствует знак " + s)
    return f, f.measureText(s)


class P:
    def __init__(self, cv):
        self.cv = cv

    def fill(self, c):
        self.cv.clear(color(c))

    def line(self, x, y, xx, yy, c=RULE, w=2, a=1):
        self.cv.drawLine(x, y, xx, yy, pen(c, w, a))

    def rect(self, x, y, w, h, c=INK, r=0, sw=0, a=1):
        p = pen(c, sw, a) if isinstance(c, int) else c
        if r:
            self.cv.drawRoundRect(rect(x, y, w, h), r, r, p)
        else:
            self.cv.drawRect(rect(x, y, w, h), p)

    def circle(self, x, y, r, c, w=0, a=1):
        self.cv.drawCircle(x, y, r, pen(c, w, a) if isinstance(c, int) else c)

    def plot(self, points, c, w=3, a=1, close=False):
        self.cv.drawPath(path(points, close), pen(c, w, a) if isinstance(c, int) else c)

    def poly(self, points, c, a=1):
        self.plot(points, c, 0, a, True)

    def words(
        self, s, x, y, size, c=INK, weight=600, align="l", family="sans", maxw=None, alpha=1, track=0
    ):
        if not s:
            return 0.0
        s = str(s)
        f, width0 = textdata(s, size, weight, family)
        w = width0 + max(0, len(s) - 1) * track
        if maxw and w > maxw + 0.5:
            if maxw / w < 0.89 and os.getenv("LAYOUT_CHECK"):
                raise ValueError(f"{s} · {int(w)} > {int(maxw)}")
            sc = (maxw - track * (len(s) - 1)) / width0
            f, _ = textdata(s, round(size * sc, 2), weight, family)
            w = f.measureText(s) + track * (len(s) - 1)
        if align == "c":
            x -= w / 2
        if align == "r":
            x -= w
        if os.getenv("LAYOUT_CHECK") and (x < 0 or x + w > W or y > H or y < 0):
            raise ValueError(f"{s} выходит за край {x}..{x + w} на {y}")
        p = pen(c, 0, round(alpha, 3))
        if track:
            for ch in s:
                self.cv.drawString(ch, x, y, f, p)
                x += f.measureText(ch) + track
        else:
            self.cv.drawString(s, x, y, f, p)
        return w

    def mono(self, s, x, y, sz=31, c=TEXT, weight=400, align="l", maxw=None, track=0):
        return self.words(s, x, y, sz, c, weight, align, "mono", maxw, track=track)

    def star(self, x, y, r, c, w=0.175, a=1):
        self.poly(
            [
                (x, y - r),
                (x + w * r, y - w * r),
                (x + r, y),
                (x + w * r, y + w * r),
                (x, y + r),
                (x - w * r, y + w * r),
                (x - r, y),
                (x - w * r, y - w * r),
            ],
            c,
            a,
        )

    def needle(self, x, y, end, sz=16, c=INK):
        self.line(x, y, x, end, c, 4)
        self.poly([(x, y + sz * 0.9), (x - sz, y - sz * 0.52), (x + sz, y - sz * 0.52)], c)

    def dashed(self, x, y, x1, y1, c=RULE, w=2, n=14):
        N = max(1, round(math.hypot(x - x1, y - y1) / n))
        for j in range(N):
            a = j / N
            b = (j + 0.55) / N
            self.line(x + (x1 - x) * a, y + (y1 - y) * a, x + (x1 - x) * b, y + (y1 - y) * b, c, w)

    def rhythm(self, x, y, u, tint, rad=7):
        for k in range(4):
            b = (u - k) % 4
            self.circle(
                x + k * (rad * 3.6),
                y,
                rad * (1 + 0.26 * math.exp(-b * 9)),
                tint if b < 1 else dim(tint, 0.28),
            )


def snap(sur, p):
    img = sur.makeImageSnapshot()
    img.save(str(p), sk.kPNG, 98)


def rgbframe(arr):
    return sk.Image.fromarray(np.ascontiguousarray(arr), colorType=sk.ColorType.kRGBA_8888_ColorType)


def px(img):
    return img.toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
