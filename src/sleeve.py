"""Авторская рисованная обложка, геометрия в условном квадрате 1000 х 1000."""

import math
from functools import lru_cache

import numpy as np
import skia as sk

from paint import P, gradient, pen, px, rect, rgbframe

NAVY = 0x08253A
BONE = 0xFFF3D1
TANGERINE = 0xFF592B
SEA = 0x538894


def monogram(p, x, y, w, c=BONE):
    cv = p.cv
    cv.save()
    cv.translate(x, y)
    cv.scale(w / 536, w / 544)
    cv.skew(-0.107, 0)
    # Each P has a closed bowl and an open space below it.
    glyph = sk.Path()
    glyph.setFillType(sk.PathFillType.kEvenOdd)
    glyph.moveTo(0, 0).lineTo(103, 0)
    glyph.cubicTo(146, 0, 166, 20, 166, 55)
    glyph.cubicTo(166, 91, 143, 111, 103, 111)
    glyph.lineTo(50, 111).lineTo(50, 158).lineTo(0, 158).close()
    glyph.moveTo(50, 38).lineTo(96, 38)
    glyph.cubicTo(109, 38, 116, 44, 116, 55)
    glyph.cubicTo(116, 67, 109, 73, 96, 73)
    glyph.lineTo(50, 73).close()
    for offset in (0, 183):
        cv.save()
        cv.translate(offset, 0)
        cv.drawPath(glyph, pen(c))
        cv.restore()
    cv.translate(-10, 0)
    p.poly(
        [
            (376, 0),
            (425, 0),
            (425, 57),
            (477, 0),
            (541, 0),
            (469, 73),
            (546, 158),
            (478, 158),
            (425, 95),
            (425, 158),
            (376, 158),
        ],
        c,
    )
    cv.restore()


def oval(p, x, y, rx, ry, rot, c, sw, alpha):
    p.cv.save()
    p.cv.translate(x, y)
    p.cv.rotate(rot)
    p.cv.drawOval(rect(-rx, -ry, rx * 2, ry * 2), pen(c, sw, alpha))
    p.cv.restore()


def onellipse(x, y, rx, ry, theta, rot):
    a = theta * PI / 180
    b = rot * PI / 180
    X = rx * math.cos(a)
    Y = ry * math.sin(a)
    return x + X * math.cos(b) - Y * math.sin(b), y + Y * math.cos(b) + X * math.sin(b)


PI = math.pi


@lru_cache(4)
def cover(size=806):
    rng = np.random.default_rng(200112)
    surf = sk.Surface(size, size)
    cv = surf.getCanvas()
    cv.scale(size / 1000, size / 1000)
    p = P(cv)
    p.fill(NAVY)
    p.rect(0, 0, 1000, 1000, gradient([(160, 45), (650, 791)], [0x061C2C, 0x12394B, 0x22616D], [0, 0.7, 1]))
    for j in range(850):
        x, y = rng.uniform(0, 1000, 2)
        p.circle(x, y, float(rng.uniform(0.36, 1.37)), BONE, a=round(rng.uniform(0.19, 0.88), 2))
    # Тонкие орбитальные дуги за планетой.
    for i in range(7):
        p.circle(862, 748, 397 + i * 34, BONE, 0.84, 0.3)
    for x, y, r in [
        (840, 377, 21),
        (482, 245, 12),
        (683, 100, 14),
        (295, 393, 7),
        (56, 512, 12),
        (160, 291, 17),
        (517, 129, 9),
        (950, 102, 7),
    ]:
        p.star(x, y, r, BONE, 0.13)
        p.circle(x, y, r * 0.18, 0xFFFEE8)
    # Диск светила и параллели.
    sun = (728, 500)
    p.circle(*sun, 245, gradient([(656, 231), (751, 700)], [0xFFC261, 0xFF5A25, 0xD1241E], [0, 0.47, 1]))
    for i in range(39):
        y = 353 + i * 9
        wd = np.sqrt(245**2 - (y - 500) ** 2)
        p.line(728 - wd + 1, y, 728 + wd - 1, y, NAVY, 0.66 + i * 0.049, 0.36)
    # Лимб Земли.
    cx, cy, rad = 1000, 1770, 1375
    for inc, c in [
        (78, 0xFE6A38),
        (64, 0xFFE19A),
        (46, BONE),
        (35, 0xFFAB55),
        (25, 0xFD6030),
        (0, 0x081F30),
    ]:
        p.circle(cx, cy, rad + inc, c)
    # Континент и тонкая сетка полутонов в тени.
    earth = sk.Path()
    earth.addCircle(cx, cy, rad - 4)
    cv.save()
    cv.clipPath(earth, doAntiAlias=True)
    for i in range(34):
        p.circle(cx, cy, rad - i * 9, 0x215367, 3.35 * (1 - i / 34), 0.8)
    for i in range(51):
        a = math.radians(-146 + i * 1.17)
        x = cx + rad * np.cos(a)
        y = cy + rad * np.sin(a)
        dx = math.cos(a) * -513
        dy = math.sin(a) * -513
        pt = sk.Path().moveTo(x, y).quadTo(x + dx * 0.4 - 35, y + dy * 0.34, x + dx + 135, y + dy)
        cv.drawPath(pt, pen(0x3E7180, 1.18, 0.46))
    for _ in range(530):
        a = rng.uniform(-2.46, -1.525)
        r = rad - rng.chisquare(1.96) * 38
        x = cx + r * np.cos(a)
        y = cy + r * np.sin(a)
        p.circle(x, y, float(rng.uniform(0.4, 2)), BONE, a=float(round(rng.uniform(0.11, 0.68), 2)))
    cv.restore()
    # Орбита и след спутника.
    for yy in range(3):
        oval(p, 471, 468 + yy * 11, 689, 179, -31, BONE, 2.3 if not yy else 1.1, [0.91, 0.47, 0.33][yy])
    ss = (
        sk.Path()
        .moveTo(-29, 805)
        .cubicTo(121, 706, 271, 552, 509, 354)
        .cubicTo(589, 289, 665, 240, 796, 183)
    )
    for off, sw, c in [(11, 13, TANGERINE), (5, 7, 0xFFCA6A), (0, 4.7, BONE)]:
        cv.save()
        cv.translate(0, off)
        cv.drawPath(ss, pen(c, sw))
        cv.restore()
    p.poly([(757, 203), (805, 174), (773, 212), (766, 205)], BONE)
    p.circle(793, 181, 26, NAVY)
    p.circle(793, 181, 17, BONE)
    p.circle(793, 181, 8, TANGERINE)
    p.star(713, 353, 69, BONE, 0.117)
    p.star(713, 353, 36, 0xFFFFFF, 0.255)
    p.circle(713, 353, 22, BONE, 1.7)
    p.star(349, 596, 21, BONE, 0.144)
    p.circle(361, 669, 7, BONE)
    # Оригинальный набор для этой обложки.
    monogram(p, 76, 64, 434)
    p.mono("P P K     /     S T E R E O", 61, 243, 18, BONE, 400)
    p.line(61, 840, 939, 840, BONE, 1.5)
    p.words("ResuRection", 58, 929, 81, BONE, 700, family="hel", track=-2.3)
    p.mono("SPACE CLUB MIX", 938, 925, 24, BONE, 700, "r", track=2.2)
    p.star(934, 787, 18, TANGERINE)
    # Печатное зерно неподвижно, как на конверте.
    arr = px(surf)
    g = rng.normal(0, 6, (size, size, 1)).astype("f")
    arr[:, :, :3] = np.clip(arr[:, :, :3] + g, 0, 255)
    return rgbframe(arr)


if __name__ == "__main__":
    cover(960).save("sleeve.png", sk.kPNG, 100)
