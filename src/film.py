"""Синхронная графика. Часы партитуры — единый источник времени для звука и картинки."""

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import skia as sk

from attribution import MIX, PURPOSE, THEME
from instruments import AP, DL, DR, bass
from paint import (
    BLUE,
    COLS,
    INK,
    MID,
    ORANGE,
    PAPER,
    PURPLE,
    RULE,
    TEAL,
    TEALD,
    TEXT,
    WHITE,
    H,
    L,
    P,
    R,
    W,
    clamp,
    dim,
    fmtfreq,
    mix,
    smooth,
    snap,
    stamp,
)
from score import DROP, SECTIONS, SYL, B, Q, S, arp_notes, bassline, en, lead
from sleeve import cover
from tape import Tape
from voices import acid_cut, fly_freq


def beat(b):
    return 4 * (b % 1.0)


def flare(x, k=6):
    return math.exp(-x * k)


def play(x, a, b, lo, hi):
    return a + (b - a) * clamp((x - lo) / (hi - lo))


def nh(n):
    return SYL[n % 12]


def ch(b):
    return next(i for i, (_, to, _) in enumerate(SECTIONS) if b < to)


class Film:
    def __init__(self, folder):
        self.tape = Tape(folder)
        # В исходном комплекте ролика ещё не было intro.json.
        info = Path(folder) / "intro.json"
        self.intro = json.loads(info.read_text(encoding="utf-8"))["mode"] if info.exists() else "original"
        self.intro_label = {"synth": "Синтез", "original": "Оригинал", "silent": "Пауза"}[self.intro]

    def draw(self, time, scale=1, canvas=None):
        s = sk.Surface(round(W * scale), round(H * scale)) if canvas is None else canvas
        cv = s.getCanvas()
        cv.save()
        cv.scale(scale, scale)
        self.p = p = P(cv)
        p.fill(PAPER)
        self.t = t = time
        self.b = b = min(t / B, 101.499999)
        self.i = i = ch(b)
        self.start, self.finish, self.title = SECTIONS[i]
        self.z = b - self.start
        self.col = COLS[i]
        if i == 0:
            self.opening()
        else:
            self.header()
            cues = [
                None,
                self.pulse,
                self.bass_page,
                self.kit,
                self.beats,
                self.piano,
                self.stereo,
                self.motif,
                self.duet,
                self.response,
                self.haze,
                self.filter,
                self.build,
                self.full,
                self.vowel,
                self.outro,
            ]
            cues[i]()
            self.progress()
        cv.restore()
        return s

    def progress(self):
        p = self.p
        for j, (start, end, name) in enumerate(SECTIONS[1:], 1):
            left = (start - 7) * W / 94.5
            right = (end - 7) * W / 94.5
            pad = 4 if j != 15 else 0
            p.rect(left, 1060, right - left - pad, 20, dim(INK, 0.135))
            if self.b >= start:
                w = (right - left - pad) * clamp((self.b - start) / (end - start))
                p.rect(left, 1060, w, 20, COLS[j])

    def opening(self):
        p = self.p
        cv = p.cv
        b = self.b
        si = 798
        side, sy = 84, 104
        cv.drawImage(cover(si), side, sy)
        # Короткий блик на виниловой иллюстрации отзывается на удар.
        m = (1 + math.cos(self.t * 2.7)) * 0.5
        p.star(
            side + 0.713 * si,
            sy + 0.353 * si,
            si * (0.053 + 0.009 * m + 0.016 * flare(beat(b) % 1)),
            0xFFFCEE,
            0.096,
            0.90,
        )
        x = 969
        p.mono(MIX.upper(), x, 133, 31, TEXT, 400, track=1.8)
        p.mono("140 BPM", R, 133, 31, TEXT, 400, "r", track=1.4)
        p.line(x, 162, R, 162)
        p.words("PPK", x - 4, 258, 94, INK, 700)
        p.words("ResuRection", x - 4, 362, 106, INK, 700, maxw=R - x + 16)
        p.words("Собираю трек на Python", x, 441, 54, TEAL, 700, maxw=R - x)
        p.line(x, 487, R, 487)
        p.words(THEME[0], x, 550, 39, TEXT, 600, maxw=R - x)
        p.words(THEME[1], x, 614, 54, INK, 700, maxw=R - x)
        p.words(THEME[2], x, 667, 41, TEXT, 500, maxw=R - x)
        p.line(x, 706, R, 706)
        p.circle(x + 15, 755, 12 + 3 * flare(beat(b) % 1), ORANGE)
        p.words(self.intro_label, x + 47, 770, 44, INK, 700)
        p.mono(stamp(self.t) + " / 00:12", R, 768, 33, TEXT, 400, "r")
        self.tape.wave(p, "Film", 0, 7, x, 854, R - x, 103, ORANGE, b, pale=0.235)
        p.needle(play(b, x, R, 0, 7), 799, 910, 13)
        if self.intro != "original":
            p.mono("ResuRection", side, 986, 33, TEXT, 400, track=2.3)
            p.mono("10 ДОРОЖЕК", side + si, 986, 31, TEXT, 400, "r")
            p.words("С 00:12 разберём по партиям.", R, 989, 41, TEXT, 600, "r", maxw=960)
            return
        if b < 1:
            p.words("«Главное. Подъём!»", side, 989, 41, INK, 700)
            p.mono("07:36", side + si, 986, 32, TEXT, 400, "r")
        else:
            p.mono("ResuRection", side, 986, 33, TEXT, 400, track=2.3)
            p.mono("03:12 В МИКСЕ", side + si, 986, 31, TEXT, 400, "r")
        p.words("С 00:12 весь звук синтезирован.", R, 989, 41, TEXT, 600, "r", maxw=960)

    def header(self):
        p = self.p
        tag = f"{self.i:02}   /   {self.title}"
        p.words(tag, L, 76, 37, self.col, 700, maxw=640)
        p.mono("PPK    /    ResuRection", 960, 75, 31, TEXT, 400, "c", track=0.55)
        p.mono(stamp(self.t) + " / 02:54", R, 75, 33, INK, 400, "r")
        p.line(L, 116, R, 116)

    def head(self, title, sub, tag="", at=None, c=None):
        p = self.p
        col = self.col if c is None else c
        m = 1 - smooth((self.z if at is None else self.b - at) * B / 0.22)
        w = p.words(tag, R, 230, 39, col, 700, "r", maxw=422) if tag else 0
        p.words(title, L - 2, 235 + 9 * m, 77, INK, 700, maxw=R - L - w - 48, track=-1.35)
        p.words(sub, L, 317 + 7 * m, 44, TEXT, 500, maxw=R - L)

    def tip(self, text, c=None):
        p = self.p
        col = self.col if c is None else c
        p.line(L, 887, R, 887)
        p.rect(L, 930, 13, 66, col, r=6.5)
        p.words(text, L + 45, 978, 44, INK, 700, maxw=R - L - 45)

    def lanes(self, tracks, lo, hi, top=420, bottom=830, x=394, labels=None, marker=True, focus=False):
        p = self.p
        b = self.b
        n = len(tracks)
        dy = (bottom - top) / n
        if labels:
            for j, s in enumerate(labels):
                xx = x + j * (R - x) / len(labels)
                endx = x + (j + 1) * (R - x) / len(labels)
                active = lo + (hi - lo) * j / len(labels) <= b < lo + (hi - lo) * (j + 1) / len(labels)
                p.line(xx, top + 3, xx, bottom - 3, dim(INK, 0.12), 1.6)
                if active and focus:
                    p.rect(xx, top + 1, endx - xx, bottom - top - 1, dim(self.col, 0.059), 6)
                p.mono(
                    s,
                    (xx + endx) / 2,
                    top - 19,
                    28,
                    self.col if active else TEXT,
                    700 if active else 400,
                    "c",
                    maxw=endx - xx - 3,
                )
        for i, row in enumerate(tracks):
            key, title, col = row[:3]
            chan = row[3] if len(row) > 3 else -1
            y = top + (i + 0.5) * dy
            level = self.tape.level(key, lo, hi, min(hi - 0.0001, b), chan)
            p.words(title, L, y + 13, 38 if n < 5 else 34, col, 700, maxw=x - L - 78)
            p.circle(x - 39, y, 11, dim(col, 0.21))
            p.circle(x - 39, y, 6 + 10 * level, col, a=smooth(level * 3.4))
            p.line(x, y, R, y, dim(col, 0.22), 2.4)
            self.tape.wave(p, key, lo, hi, x, y, R - x, round(dy * 0.80), col, b, chan, pale=0.345)
        if marker:
            p.needle(play(b, x, R, lo, hi), top + 2, bottom, 14)

    def save(self, seconds, path, scale=0.50):
        snap(self.draw(seconds, scale), path)

    def pulse(self):
        b, p = self.b, self.p
        if b >= 9:
            self.head("Бас отвечает бочке", "Ставлю ноту между ударами.", "Через 214 мс", 9, TEAL)
            self.lanes(
                [("Kick", "Бочка", ORANGE), ("Bass", "Бас", TEAL)],
                math.floor(b),
                math.floor(b) + 1,
                451,
                812,
                338,
                ["1", "2", "3", "4"],
                focus=True,
            )
            self.tip("На «раз» бочка, на «и» бас.", TEAL)
            return
        self.head("Как звучит бочка", "От щелчка к низкому гулу за 0,2 секунды.", "140 уд/мин")
        x0 = 309
        x1 = R - 22
        y0 = 393
        y1 = 668

        def pos(t):
            return x0 + (x1 - x0) * t / 200

        def yy(f):
            return y1 - (y1 - y0) * math.log(f / 21) / math.log(1400 / 21)

        for k in [1000, 200, 50, 25]:
            y = yy(k)
            p.mono(fmtfreq(k), x0 - 36, y + 10, 29, TEXT, 400, "r")
            p.line(x0, y, x1, y, RULE, 1.75)
        for j in [0, 50, 100, 150, 200]:
            x = pos(j)
            p.mono(f"{j} мс" if j == 200 else f"{j}", x, 719, 30, TEXT, 400, "c")
        v = np.linspace(0, 200, 502)
        # Линия показывает плавный ход частоты, без локальных колебаний фазы.
        fr = np.interp(
            v,
            [0, 3, 8, 16, 26, 43, 60, 80, 94, 112, 130, 145, 162, 180, 200],
            [1440, 893, 305, 215, 163, 106, 82, 64, 49, 40, 37, 30, 27, 23, 22],
        )
        pt = [(pos(t), yy(f)) for t, f in zip(v, fr)]
        p.poly(pt + [(x1, y1), (x0, y1)], dim(ORANGE, 0.1))
        p.plot(pt, ORANGE, 6)
        ms = (beat(b) % 1) * Q * 1000.0
        if ms < 200:
            x = pos(ms)
            dot = yy(float(np.interp(ms, v, fr)))
            p.line(x, dot, x, y1, ORANGE, 2.6)
            p.circle(x, dot, 13, ORANGE)
            p.circle(x, dot, 5, WHITE)
        start = math.floor(b)
        self.tape.wave(p, "Kick", start, start + 1, L, 800, R - L, 99, ORANGE, b)
        p.needle(play(b, L, R, start, start + 1), 752, 853, 13)
        self.tip("Между ударами 429 миллисекунд.")

    def bass_page(self):
        b, p = self.b, self.p
        if b < 13:
            self.head("От синуса к басу", "К основному тону добавляю обертоны.", "Ре  ·  73 Гц")
            # В обоих окнах одна и та же нота.
            for j in [0, 1]:
                active = int(b) == 11 + j
                xx = L + 900 * j
                w = 844
                p.rect(xx, 394, w, 428, dim(TEAL, 0.113) if active else dim(INK, 0.047), 20)
                p.words(
                    ["Основной тон", "27 гармоник"][j],
                    xx + w / 2,
                    466,
                    40,
                    TEALD if active else TEXT,
                    700,
                    "c",
                )
                x = xx + 52
                q = bass(38, partials=1 if not j else 27)
                segment = q[785:3220]
                pts = [
                    (x + v * (w - 104) / (len(segment) - 1), 596 - float(a) * 167)
                    for v, a in enumerate(segment)
                    if v % 4 == 0
                ]
                col = TEAL if active else dim(TEXT, 0.45)
                p.line(x, 596, x + w - 104, 596, dim(TEXT, 0.29), 1.5)
                p.plot(pts, col, 5)
                for k, g in enumerate(AP):
                    level = g if not (k and j == 0) else 0
                    h = 4 + math.sqrt(level) * 163
                    p.rect(x + k * (w - 105) / 27, 779 - h, 16, h, col, r=3)
                if active:
                    p.rect(xx + 10, 807, (w - 20) * (b % 1), 7, TEAL, r=3.5)
                    t = (beat(b) % 1 - 0.5) * Q
                    if 0 <= t <= 0.2:
                        pos = t / 0.2
                        p.line(x + pos * (w - 104), 489, x + pos * (w - 104), 676, TEALD, 2.5, 0.53)
            self.tip("Получился более резкий звук той же высоты.")
        else:
            self.head(
                "Пять нот на четыре доли", "Перед последней нотой вставляю ещё одну.", "Посчитайте", 13
            )
            x0 = 115
            x1 = 1805

            def pos(i):
                return x0 + (x1 - x0) * i / 4.0

            for j in range(4):
                p.mono(str(j + 1), pos(j) + 14, 430, 34, TEXT, 700)
                p.line(pos(j), 464, pos(j), 805, dim(INK, 0.19), 2)
                p.dashed(pos(j + 0.5), 464, pos(j + 0.5), 805, dim(TEAL, 0.34), 2, 19)
            for ii, (t0, k, d, level) in enumerate(sorted(bassline(0))):
                x = pos(t0)
                hot = ii == 3
                c = ORANGE if hot else TEAL
                up = smooth((beat(b) - t0) * 30)
                p.rect(x, 518, pos(t0 + d) - x, 101, mix(dim(c, 0.28 if not hot else 0.65), c, up), 11)
                p.words(
                    str(ii + 1), pos(t0 + 0.5 * d), 584, 42, WHITE if up > 0.47 or hot else TEALD, 700, "c"
                )
                if hot:
                    p.line(x + 24, 451, x + 24, 503, ORANGE, 3)
                    p.circle(x + 24, 450, 7, ORANGE)
            self.tape.wave(p, "Bass", int(b), int(b) + 1, x0, 741, x1 - x0, 145, TEAL, b)
            p.needle(pos(beat(b)), 464, 817, 15)
            self.tip("Слышите два быстрых ре в конце?")

    def kit(self):
        p, b = self.p, self.b
        self.head(
            "Делю такт на 16 шагов",
            "Бочка звучит на шагах 1, 5, 9 и 13.",
            f"Такт {1 + int(self.z)} из 4",
        )
        x0 = 462
        sw = (R - x0) / 16
        y0 = 449
        h = 96
        s = int((b % 1) * 16)
        for r in range(4):
            x = x0 + 4 * r * sw
            p.mono(str(r + 1), x + sw * 0.5, 412, 36, INK, 700, "c")
            for i in [1, 2, 3]:
                p.circle(x + (i + 0.5) * sw, 401, 5, dim(INK, 0.46))
        rows = [
            ("Открытый хэт", [2, 6, 10, 14], 15),
            ("Закрытый хэт", [0, 1, 4, 5, 8, 9, 12, 13], 16),
            ("Хлопок", [4, 12], 17),
            ("Бочка", [0, 4, 8, 12], 15),
        ]
        for j, (txt, hits, t0) in enumerate(rows):
            y = y0 + h * j
            p.words(txt, L, y + 56, 39, ORANGE if b >= t0 else MID, 700, maxw=333)
            for k in range(16):
                x = x0 + sw * k
                filled = k in hits and b >= t0
                value = ORANGE if filled else dim(INK, 0.096 if k % 4 else 0.135)
                if filled and j == 1 and k % 4:
                    value = dim(ORANGE, 0.74)
                if k == s:
                    value = INK if filled else dim(ORANGE, 0.23)
                p.rect(x + 4, y, sw - 8, h - 10, value, 10)
                if k == s and filled:
                    p.circle(x + sw / 2, y + (h - 10) / 2, 9 + 6 * flare(((b % 1) * 16) % 1, 4), WHITE)
        xx = x0 + (R - x0) * (b % 1)
        p.line(xx, 433, xx, 840, INK, 3.5)
        p.poly([(xx, 443), (xx - 12, 425), (xx + 12, 425)], INK)
        self.tip(
            "Открытый хэт попадает между ударами бочки."
            if b < 17
            else "Хлопок звучит на вторую и четвёртую доли."
        )

    def beats(self):
        self.head(
            "Убираю ударные на такт",
            "Сначала играют все. В четвёртом такте остаётся бас.",
            "В миксе с 00:26",
        )
        self.lanes(
            [("Kick", "Бочка", ORANGE), ("Percussion", "Хэты и хлопок", ORANGE), ("Bass", "Бас", TEAL)],
            19,
            23,
            433,
            833,
            435,
            ["1-й такт", "2-й такт", "3-й такт", "4-й такт"],
            focus=True,
        )
        self.tip("Попробуйте удержать пульс, когда исчезнет бочка.", TEAL)

    def piano(self):
        p, b = self.p, self.b
        slow = b < 25
        self.head(
            "Четыре ноты по кругу",
            "От ре до следующего ре ровно октава. Между ними играю ля.",
            "Медленно" if slow else "В темпе записи",
        )
        seq = arp_notes(0)
        u = (b - 23) * 2 if slow else beat(b)
        idx = int(u) % 4
        cur = seq[idx] if self.tape.keys("Arpeggio", b) else -1
        x0 = 131
        x1 = 1789
        for i, k in enumerate(seq):
            step = (x1 - x0 + 20) / 4
            p.rect(x0 + i * step, 386, step - 20, 112, TEAL if i == idx else dim(TEAL, 0.085), 13)
            p.words(nh(k), x0 + i * step + (step - 20) / 2, 460, 51, WHITE if i == idx else TEXT, 700, "c")
            p.rect(
                x0 + i * step,
                488,
                (step - 20) * clamp(u - i),
                10,
                TEALD if i == idx else dim(TEAL, 0.46),
                4,
            )
        whites = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76]
        wid = (x1 - x0) / len(whites)
        y = 549
        h = 283
        p.rect(x0, y + 9, x1 - x0, h, dim(INK, 0.22), 12)
        for j, k in enumerate(whites):
            x = x0 + j * wid
            c = TEAL if k == cur else WHITE
            if k != cur and k in seq:
                c = dim(TEAL, 0.1)
            p.rect(x + 1.4, y, wid - 2.8, h, c, 10)
            if k in seq or k % 12 == 0:
                p.mono(en(k), x + wid / 2, y + h - 35, 39, WHITE if k == cur else TEXT, 700, "c")
            if k == cur:
                p.circle(x + wid / 2, y + 193, 10 + 4 * flare(u % 1), WHITE)
        for j, k in enumerate(whites[:-1]):
            if k % 12 not in (4, 11):
                x = x0 + (1 + j) * wid
                p.rect(x - wid * 0.304, y, wid * 0.608, 165, INK, 8)
        self.tip("Сначала играю вдвое медленнее, потом в темпе записи.")

    def stereo(self):
        p, b = self.p, self.b
        self.head(
            "Развожу эхо по каналам", "Ноты остаются в центре. В каждом ухе своя задержка.", "В наушниках"
        )
        a = 27 if b < 29 else 29
        # Показываем отдельно возврат эффектов, без исходных нот.
        self.lanes(
            [("Arpeggio", "Синтезатор", TEAL), ("Echo", "Левый", BLUE, 0), ("Echo", "Правый", PURPLE, 1)],
            a,
            a + 2,
            413,
            845,
            589,
        )
        p.mono(f"{round(DL * 1000 / S)} мс", 501, 641, 32, BLUE, 700, "r")
        p.mono(f"{round(DR * 1000 / S)} мс", 501, 786, 32, PURPLE, 700, "r")
        if a == 27:
            self.tip("Слева уже слышно эхо. Справа пока тихо.", BLUE)
        else:
            self.tip("Справа эхо приходит на 109 мс раньше.", PURPLE)

    def roll(
        self,
        left,
        right,
        top,
        bot,
        lo,
        hi,
        p0,
        rows,
        kind="Theme",
        accent=None,
        labels=True,
        caption=None,
        colour=None,
    ):
        p = self.p
        b = self.b
        duration = hi - lo
        rw = (bot - top) / len(rows)
        col = colour or (PURPLE if kind == "Theme" else TEAL)
        p.rect(left, top, right - left, bot - top, dim(INK, 0.019))

        def pos(t):
            return left + (t - lo) / duration * (right - left)

        def mid(k):
            return top + rw * (rows.index(k) + 0.5)

        lit = [j[0] for j in self.tape.keys(kind, b)]
        for j, k in enumerate(rows):
            y = mid(k)
            p.line(left, y - rw * 0.5, right, y - rw * 0.5, RULE, 1.7)
            active = k in lit
            c = col if active else TEXT
            if labels:
                p.words(SYL[k % 12], left - 126, y + 12, min(37, rw * 0.69), c, 700, "r")
                p.mono(en(k), left - 25, y + 10, min(28, rw * 0.54), c, 700 if active else 400, "r")
                if active:
                    p.circle(left - 103, y, 7.5, col)
            elif j == len(rows) // 2 and caption:
                p.words(caption, L, 0.5 * (bot + top) + 11, 35, col, 700, maxw=206)
        p.line(left, bot, right, bot, RULE, 1.8)
        nb = round(duration)
        n = nb * 4
        for j in range(n + 1):
            x = pos(lo + j / 4)
            p.line(x, top, x, bot, dim(INK, 0.22 if j % 4 == 0 else 0.093), 2.15 if j % 4 == 0 else 1.75)
            if j % 4 == 0 and j < n and (kind == "Theme" or labels):
                tt = lo + j / 4
                hot = tt <= b < tt + 1
                p.mono(
                    str(round(tt - self.start + 1)) + "-й такт",
                    pos(tt + 0.5),
                    top - 23,
                    29,
                    col if hot else TEXT,
                    700 if hot else 400,
                    "c",
                )
        for i in range(nb):
            bar_n = i + p0
            seq = (
                lead(bar_n)
                if kind == "Theme"
                else [(j * 4, k, 245) for j, k in enumerate(arp_notes(bar_n))]
            )
            for j, (step, k, length) in enumerate(seq):
                if k not in rows:
                    continue
                t = lo + i + step / 16
                t1 = min(t + length * 0.001 / B, hi)
                x = pos(t) + 2
                w0 = max(5, min(pos(t1) - x - 1.3, (pos(lo + 0.25) - left) * 0.91))
                ht = rw * 0.715
                y = mid(k)
                c = ORANGE if accent and (i, step) in accent else col
                ison = t <= b < t1
                fill = dim(c, 0.37) if t > b else c
                if ison:
                    p.rect(x - 5, y - ht * 0.5 - 5, w0 + 10, ht + 10, dim(c, 0.19), 9)
                    fill = INK if c != ORANGE else ORANGE
                p.rect(x, y - ht * 0.5, w0, ht, fill, round(min(8, w0 * 0.28)))
                if w0 >= 78 and ht > 30:
                    p.words(
                        nh(k),
                        x + w0 * 0.5,
                        y + 9,
                        min(27, ht * 0.58),
                        WHITE if t <= b else INK,
                        700,
                        "c",
                        maxw=w0 - 12,
                    )
        x = pos(b)
        # Рамка у текущей ноты и общий курсор связывают дорожки.
        p.rect(x - 3, top, 6, bot - top, INK, a=0.85)
        if kind == "Theme" or labels:
            p.needle(x, top + 2, bot, 14)

    def motif(self):
        b = self.b
        p = self.p
        self.head(
            "Главная мелодия",
            "Для верхнего голоса достаточно одной синусоиды.",
            "Без эха" if b < 35 else "С эхом",
        )
        a = 31 + int(self.z // 2) * 2
        self.roll(312, R, 422, 734, a, a + 2, a - 31, [89, 88, 86, 84, 81])
        key = "Theme" if b < 35 else "Echo"
        self.tape.wave(p, key, a, a + 2, 312, 804, R - 312, 82, PURPLE, b)
        p.words("Мелодия" if key == "Theme" else "Повторы", L, 816, 35, PURPLE, 700)
        p.line(play(b, 312, R, a, a + 2), 734, play(b, 312, R, a, a + 2), 857, INK, 4)
        self.tip(
            [
                "После первого ре — пауза и три короткие ноты.",
                "В третьем такте слышно по две ноты на долю.",
                "На последнем до включаю эхо.",
            ][int((a - 31) / 2)]
        )

    def duet(self):
        b, p = self.b, self.p
        self.head("Два голоса вместе", "Оба голоса начинают с ре. Между ними две октавы.", "294 и 1 175 Гц")
        a = 37 if b < 41 else 41
        to = 41 if b < 41 else 43
        self.roll(335, R, 433, 654, a, to, a - 31, [89, 88, 86, 84, 81], labels=False, caption="Мелодия")
        self.roll(
            335,
            R,
            677,
            839,
            a,
            to,
            a - 31,
            [74, 69, 62] if a == 37 else [69, 64, 57],
            "Arpeggio",
            labels=False,
            caption="Арпеджио",
        )
        p.line(play(b, 335, R, a, to), 652, play(b, 335, R, a, to), 678, INK, 4)
        self.tip(
            "Верхний голос умолкает. Арпеджио продолжается."
            if b >= 41
            else "Сравните длину нот. Арпеджио идёт ровными четвертями.",
            TEAL,
        )

    def response(self):
        p, b = self.p, self.b
        x0 = 342
        if b < 47:
            self.head(
                "Ответ начинается с си-бемоля",
                "Вверх до фа — семь полутонов, или чистая квинта.",
                "Третья фраза",
            )
            self.roll(x0, R, 445, 801, 43, 47, 12, [91, 89, 88, 86, 82], accent={(0, 0), (0, 6)})
            self.tip("Самая высокая нота здесь — соль.")
        else:
            self.head("Три ноты за одну долю", "Две шестнадцатые и восьмая.", "Фа, ми, ре", 47)
            # Мелкие длительности переходят в крупный план, правая часть показывает их хвост.
            end = 49
            p.words("фа", 177, 443, 38, PURPLE, 700, "r")
            p.words("ми", 177, 517, 38, PURPLE, 700, "r")
            p.words("ре", 177, 591, 38, PURPLE, 700, "r")
            left = 251
            right = 1045
            step = (right - left) / 4
            for i in range(5):
                x = left + i * step
                p.line(x, 395, x, 620, RULE)
            for j in range(4):
                p.line(left, 395 + j * 75, right, 395 + j * 75, RULE)
            for j, (pos, k, ms) in enumerate(lead(16)):
                y = 400 + 75 * j
                wid = [step - 9, step - 9, step * 2 - 9][j]
                hot = self.z - 4 >= pos / 16
                p.rect(left + pos * step + 4, y, wid, 65, PURPLE if hot else dim(PURPLE, 0.36), 9)
                p.mono(
                    en(k), left + pos * step + wid * 0.5 + 4, y + 44, 32, WHITE if hot else INK, 700, "c"
                )
            p.mono("107 мс", left + step * 0.5, 665, 30, TEXT, 400, "c")
            p.mono("107 мс", left + step * 1.5, 665, 30, TEXT, 400, "c")
            p.mono("214 мс", left + step * 3, 665, 30, TEXT, 400, "c")
            if b < 47.25:
                p.needle(play(b, left, right, 47, 47.25), 393, 622, 14)
            p.line(1174, 396, 1174, 667, RULE)
            p.words("429 мс", 1504, 523, 96, PURPLE, 700, "c")
            p.words("Одна четверть", 1504, 606, 39, TEXT, 600, "c")
            self.tape.wave(p, "Echo", 47, 49, 250, 776, R - 250, 135, PURPLE, b)
            p.words("Эхо", L, 789, 40, PURPLE, 700)
            p.needle(play(b, 250, R, 47, end), 706, 844, 14)
            self.tip("После ре мелодия замолкает. Слышны эхо и арпеджио.")

    def haze(self):
        self.head(
            "Что звучит за мелодией",
            "Чуть меняю настройку каждой из пяти копий одного звука.",
            "Пять голосов",
        )
        self.lanes(
            [
                ("Theme", "Мелодия", PURPLE),
                ("Backing", "Фон", BLUE),
                ("Arpeggio", "Арпеджио", TEAL),
                ("Bass", "Бас", TEALD),
            ],
            49,
            55,
            431,
            836,
            393,
            ["соль", "соль", "соль", "соль", "си♭", "ля"],
        )
        self.tip("Сверху подписаны ноты баса. В конце он спускается к ля.", TEAL)

    def spectro(self, key, start, end, lo, hi, markers, col, curve, caption, under=None):
        b, p = self.b, self.p
        x, y, w, h = 334, 397, R - 334, 303
        ymap = lambda f: y + h - h * math.log(f / lo) / math.log(hi / lo)
        xmap = lambda f: x + w * (f - start) / (end - start)
        p.cv.drawImage(self.tape.spectrogram(key, start, end, w, h, lo, hi, col), x, y)
        for fr in markers:
            yy = ymap(fr)
            p.mono(fmtfreq(fr), x - 36, yy + 9, 29, TEXT, 400, "r")
            p.line(x, yy, x + w, yy, dim(INK, 0.22), 1.3, 0.74)
        for j in range(int(end - start) + 1):
            p.line(xmap(j + start), y, xmap(j + start), y + h, dim(INK, 0.29), 1.3, 0.56)
        v = np.linspace(start, end, 370)
        f = curve(v - start)
        points = [(xmap(t), ymap(max(lo, min(hi, g)))) for t, g in zip(v, f)]
        p.plot(points, WHITE, 9, 0.81)
        p.plot(points, INK, 4.4)
        xx = xmap(b)
        yy = ymap(max(lo, min(hi, curve(b - start))))
        p.words(caption, L, 809, 35, col, 700, maxw=x - L - 51)
        self.tape.wave(p, under or key, start, end, x, 797, w, 105, col, b)
        p.needle(xx, y - 4, 855, 15)
        p.circle(xx, yy, 15, INK)
        p.circle(xx, yy, 7.7, WHITE)

    def filter(self):
        self.head(
            "Как работает фильтр",
            "Открываю фильтр за четыре такта, закрываю за два.",
            "16 шагов в такте",
        )
        self.spectro(
            "Resonance", 55, 61, 230, 4600, [300, 600, 1200, 2400, 4200], ORANGE, acid_cut, "Синтезатор"
        )
        self.tip("Чёрная линия показывает, какие частоты фильтр усиливает.")

    def build(self):
        b = self.b
        remain = max(1, math.ceil((67 - b) * 4))
        self.head(
            "Перед возвращением бочки",
            "Сначала слышны мелодия и бас. Затем нарастает барабанная дробь.",
            f"Долей до темы  {remain:02d}",
        )
        self.lanes(
            [
                ("Theme", "Мелодия", PURPLE),
                ("Bass", "Бас", TEAL),
                ("FX", "Эффекты", BLUE),
                ("Percussion", "Ударные", ORANGE),
                ("Kick", "Бочка", ORANGE),
            ],
            61,
            67,
            426,
            848,
            401,
            ["1", "2", "3", "4", "5", "6"],
            focus=True,
        )
        self.tip("Бочка вступит на шестом такте. Через четыре удара вернётся тема.")

    def full(self):
        b = self.b
        j = min(23, int(b - DROP))
        seg = j // 6
        lo = DROP + 6 * seg
        hi = lo + 6
        h = j % 6
        first = f"Такт {j + 1:02d} из 24"
        if seg == 0:
            if h < 4:
                title = "Все партии вместе"
                sub = "Четыре фразы по шесть тактов. У каждой дорожки свой масштаб."
                tip = "С первого удара слышны оба ре."
                c = PURPLE
            else:
                title = "Пауза в мелодии"
                sub = "Верхний голос заканчивает фразу на до."
                tip = "Слышите короткий ответ? Следите за синей дорожкой."
                c = BLUE
        elif seg == 1:
            if h < 3:
                title = "Короткое эхо или ответ?"
                sub = "В паузах между нотами мелодии слышна другая партия."
                tip = "Мелодия берёт ре. Синтезатор отвечает нотой соль."
                c = BLUE
            else:
                title = "Бас переходит на ля"
                sub = "Та же смена слышна и в арпеджио."
                tip = "Сравните на слух десятый такт с одиннадцатым."
                c = TEAL
        elif seg == 2:
            if h < 3:
                title = "Начинается вторая половина"
                sub = "Бас берёт соль. В мелодии слышен скачок от си-бемоля до фа."
                tip = "Снизу по-прежнему четыре ровных удара в каждом такте."
                c = PURPLE
            else:
                title = "Фа, ми, ре за один удар"
                sub = "В начале 17-го такта снова звучат фа, ми и ре."
                tip = "Все три ноты помещаются между двумя ударами бочки."
                c = PURPLE
        else:
            if h < 3:
                title = "Последняя фраза"
                sub = "Возвращаю си-бемоль. В начале фразы бас снова играет соль."
                tip = "На этот раз мелодия не остановится на ре."
                c = PURPLE
            else:
                title = "Ещё одна нота в конце"
                sub = "На первой доле 24-го такта мелодия берёт до."
                tip = "Бас спускается на полтона, с си-бемоля на ля."
                c = TEAL
        tt = lo if h < (4 if not seg else 3) else lo + (4 if not seg else 3)
        self.head(title, sub, first, tt, c)
        rows = [
            ("Theme", "Мелодия", PURPLE),
            ("Backing", "Ответ", BLUE),
            ("Arpeggio", "Арпеджио", TEAL),
            ("Bass", "Бас", TEALD),
            ("Percussion", "Ударные", ORANGE),
            ("Kick", "Бочка", ORANGE),
        ]
        self.lanes(rows, lo, hi, 415, 854, 381, [f"{k + 1 + 6 * seg:02}" for k in range(6)], focus=True)
        self.tip(tip, c)

    def vowel(self):
        self.head(
            "Голос без слов",
            "Фильтр выделяет разные обертоны одной ноты. Слышите слоги?",
            "В миксе с 04:35",
        )
        self.lanes(
            [
                ("Signal", "Голос", PURPLE),
                ("Resonance", "Фильтр", ORANGE),
                ("Backing", "Аккорды", BLUE),
                ("Arpeggio", "Арпеджио", TEAL),
                ("Bass", "Бас", TEALD),
                ("Percussion", "Ударные", ORANGE),
                ("Kick", "Бочка", ORANGE),
            ],
            91,
            97,
            415,
            853,
            377,
            [str(i) + "-й такт" for i in range(1, 7)],
            focus=True,
        )
        self.tip("В пятом такте голос повторяет первую фразу. Следите за верхней дорожкой.", PURPLE)

    def outro(self):
        p, b, cv = self.p, self.b, self.p.cv
        self.head("Последний сигнал", "Опускаю частоту фильтра с 13 000 до 144 Гц.", "Без ударных")
        self.spectro(
            "FX",
            97,
            101.5,
            90,
            14800,
            [120, 400, 1200, 4000, 12000],
            TEAL,
            lambda u: fly_freq(u * B),
            "Весь микс",
            "Film",
        )
        self.tip("Арпеджио стихает через два такта. Дальше слышен только хвост эффекта.")
        # Keep the filter graph visible until the arpeggio has faded after two bars.
        if b > 99:
            a = smooth((b - 99) * B / 0.48)
            cv.saveLayerAlpha(None, round(255 * a))
            p.fill(PAPER)
            ss = 690
            cv.drawImage(cover(ss), 129, 184)
            x = 931
            p.mono("ИССЛЕДУЕМАЯ ВЕРСИЯ", x, 226, 32, TEXT, 400, track=0.8)
            p.words("PPK — ResuRection", x - 3, 338, 88, INK, 700, maxw=871)
            p.words(MIX, x, 410, 51, TEAL, 700)
            p.line(x, 465, 1786, 465)
            for i, line in enumerate(PURPOSE):
                p.words(line, x, 548 + 57 * i, 43, INK, 600, maxw=855)
            self.tape.wave(p, "Film", 97, 101.5, x, 799, 855, 125, TEAL, b)
            p.needle(play(b, x, 1786, 97, 101.5), 728, 869, 15)
            cv.restore()


if __name__ == "__main__":
    root = Path(sys.argv[1])
    mov = Film(root)
    for a in sys.argv[2:]:
        mov.save(float(a), str(root / "scene-") + str(a) + ".png", float(os.getenv("SIZE", ".5")))
