#!/usr/bin/env python3
"""news-image-20261129 — THE WORLD IN ONE DAY, Sunday 29 November 2026.

A high-contrast newspaper broadsheet drawn with pure Python 3 standard
library: 46 dated stories, 10 regions, 19 fields. Lead: Spain's snap
election (PP + Vox majority, Sanchez concedes). Heroes: Pakistan troops
to Saudi Arabia; Taiwan final count + nuclear referendum passes; Russia
says 1,246 drones downed, strikes kill 10+. 12 mid cards, a 30-item
also-list, UTC timeline, day-in-numbers strip, region bar, pin map and
a date-check box naming the big stories left out because they belong to
another day. Deterministic: two runs write identical bytes. No network,
no files read.
"""
import os
import random
import struct
import zlib

W, H = 1024, 1024
PAPER = (253, 252, 247)
INK = (18, 18, 20)
RED = (178, 32, 44)
BLUE = (29, 78, 137)
GREY = (110, 108, 100)
LGREY = (228, 226, 218)
GOLD = (176, 132, 32)
GREEN = (46, 110, 62)

# ---------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, px, w, h):
    raw = b"".join(
        b"\x00" + bytes(px[y * w * 3:(y + 1) * w * 3]) for y in range(h)
    )
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(raw, 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))
        self.clip = (0, 0, w, h)

    def set_clip(self, x0, y0, x1, y1):
        self.clip = (max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1))

    def reset_clip(self):
        self.clip = (0, 0, self.w, self.h)

    def _put(self, x, y, c):
        cx0, cy0, cx1, cy1 = self.clip
        if cx0 <= x < cx1 and cy0 <= y < cy1:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        cx0, cy0, cx1, cy1 = self.clip
        x0, y0 = max(x0, cx0), max(y0, cy0)
        x1, y1 = min(x1, cx1), min(y1, cy1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = row

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def frame(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self._put(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, filled=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if filled:
                    if d <= r * r:
                        self._put(xx, yy, c)
                elif r * r - 2 * r <= d <= r * r:
                    self._put(xx, yy, c)

    def poly(self, pts, c, filled=True):
        if not pts:
            return
        if filled:
            ys = [p[1] for p in pts]
            for y in range(min(ys), max(ys) + 1):
                xs = []
                n = len(pts)
                for i in range(n):
                    x0, y0 = pts[i]
                    x1, y1 = pts[(i + 1) % n]
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                        self._put(x, y, c)
        else:
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                self.line(x0, y0, x1, y1, c)


# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 bits (bit 4 = leftmost column). ALL-CAPS text.
FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ',': (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '-': (0, 0, 0, 0x1F, 0, 0, 0),
    '/': (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '+': (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '#': (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    '@': (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    '_': (0, 0, 0, 0, 0, 0, 0x1F),
    '[': (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    ']': (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
    '<': (0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02),
    '>': (0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08),
    'X2': (0, 0, 0, 0, 0, 0, 0),  # unused placeholder
}
BULLET = (0, 0, 0x04, 0x0E, 0x0E, 0x04, 0)


def text_w(s, scale=1):
    return len(s) * 6 * scale - scale


def draw_text(c, x, y, s, scale=1, col=INK, align="l"):
    s = s.upper()
    if align == "c":
        x -= text_w(s, scale) // 2
    elif align == "r":
        x -= text_w(s, scale)
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            if ch == '\u2022':
                g = BULLET
            else:
                x += 6 * scale
                continue
        for r, row in enumerate(g):
            for bit in range(5):
                if row & (1 << (4 - bit)):
                    c.fill(x + bit * scale, y + r * scale, scale, scale, col)
        x += 6 * scale


def wrap(c, x, y, s, maxw, scale=1, col=INK, lh=None):
    """Word-wrap text; returns y after the last line."""
    if lh is None:
        lh = 9 * scale
    words = s.upper().split()
    line = ""
    for w in words:
        trial = (line + " " + w).strip()
        if text_w(trial, scale) <= maxw or not line:
            line = trial
        else:
            draw_text(c, x, y, line, scale, col)
            y += lh
            line = w
    if line:
        draw_text(c, x, y, line, scale, col)
        y += lh
    return y

# ---------------------------------------------------------------- scenes
# Every scene draws inside (x, y, w, h); caller sets the clip first.
def _sc(c, x, y, w, h):
    return x, y, w / 100.0, h / 100.0


def sc_ballot(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 18 * u), int(y + 45 * v), int(64 * u), int(45 * v), INK)
    c.fill(int(x + 18 * u), int(y + 45 * v), int(64 * u), int(6 * v), RED)
    c.fill(int(x + 38 * u), int(y + 8 * v), int(24 * u), int(40 * v), PAPER)
    c.frame(int(x + 38 * u), int(y + 8 * v), int(24 * u), int(40 * v), INK)
    c.line(int(x + 42 * u), int(y + 30 * v), int(x + 48 * u), int(y + 40 * v), RED)
    c.line(int(x + 48 * u), int(y + 40 * v), int(x + 58 * u), int(y + 16 * v), RED)
    c.line(int(x + 30 * u), int(y + 48 * v), int(x + 70 * u), int(y + 48 * v), PAPER)


def sc_convoy(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 8 * u), int(y + 55 * v), int(52 * u), int(28 * v), INK)
    c.fill(int(x + 60 * u), int(y + 62 * v), int(26 * u), int(21 * v), INK)
    c.poly([(int(x + 60 * u), int(y + 62 * v)), (int(x + 72 * u), int(y + 48 * v)),
            (int(x + 86 * u), int(y + 48 * v)), (int(x + 86 * u), int(y + 62 * v))], INK)
    c.fill(int(x + 14 * u), int(y + 60 * v), int(10 * u), int(12 * v), PAPER)
    c.fill(int(x + 66 * u), int(y + 54 * v), int(12 * u), int(10 * v), PAPER)
    for wx in (22, 44, 74):
        c.circle(int(x + wx * u), int(y + 86 * v), int(7 * u), PAPER)
        c.circle(int(x + wx * u), int(y + 86 * v), int(3 * u), INK)
    c.vline(int(x + 90 * u), int(y + 20 * v), int(30 * v), RED, 2)
    c.poly([(int(x + 90 * u), int(y + 20 * v)), (int(x + 90 * u), int(y + 34 * v)),
            (int(x + 78 * u), int(y + 27 * v))], RED)


def sc_referendum(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 12 * u), int(y + 10 * v), int(40 * u), int(80 * v), PAPER)
    c.frame(int(x + 12 * u), int(y + 10 * v), int(40 * u), int(80 * v), INK)
    c.fill(int(x + 18 * u), int(y + 18 * v), int(28 * u), int(6 * v), INK)
    c.fill(int(x + 18 * u), int(y + 30 * v), int(28 * u), int(6 * v), INK)
    c.line(int(x + 20 * u), int(y + 62 * v), int(x + 28 * u), int(y + 74 * v), RED)
    c.line(int(x + 28 * u), int(y + 74 * v), int(x + 44 * u), int(y + 46 * v), RED)
    for i, bh in enumerate((34, 52, 70)):
        bx = int(x + (58 + i * 13) * u)
        c.fill(bx, int(y + (88 - bh) * v), int(9 * u), int(bh * v), BLUE if i < 2 else RED)


def sc_drone(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 38 * u), int(y + 42 * v), int(24 * u), int(18 * v), INK)
    c.circle(int(x + 50 * u), int(y + 51 * v), int(5 * u), RED)
    for (rx, ry) in ((14, 26), (86, 26), (14, 74), (86, 74)):
        c.line(int(x + 50 * u), int(y + 51 * v), int(x + rx * u), int(y + ry * v), INK)
        c.circle(int(x + rx * u), int(y + ry * v), int(6 * u), INK)
        c.fill(int(x + (rx - 14) * u), int(y + ry * v) - 2, int(28 * u), 3, GREY)


def sc_ship_mine(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 10 * u), int(y + 52 * v), int(60 * u), int(18 * v), INK)
    c.fill(int(x + 52 * u), int(y + 34 * v), int(10 * u), int(18 * v), INK)
    c.fill(int(x + 66 * u), int(y + 44 * v), int(8 * u), int(8 * v), RED)
    c.circle(int(x + 82 * u), int(y + 78 * v), int(7 * u), INK)
    for a in range(0, 360, 45):
        import math
        dx = int(13 * u * math.cos(math.radians(a)))
        dy = int(13 * v * math.sin(math.radians(a)))
        c.line(int(x + 82 * u), int(y + 78 * v), int(x + 82 * u) + dx, int(y + 78 * v) + dy, INK)
    for wy in (76, 86):
        for wx in range(4, 96, 12):
            c.line(int(x + wx * u), int(y + wy * v), int(x + (wx + 7) * u), int(y + wy * v), BLUE)


def sc_gaza(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 20 * u), int(y + 30 * v), int(56 * u), int(58 * v), LGREY)
    c.frame(int(x + 20 * u), int(y + 30 * v), int(56 * u), int(58 * v), INK)
    for wx in (30, 46, 62):
        c.fill(int(x + wx * u), int(y + 42 * v), int(8 * u), int(14 * v), INK)
    c.fill(int(x + 44 * u), int(y + 66 * v), int(12 * u), int(22 * v), INK)
    c.vline(int(x + 84 * u), int(y + 12 * v), int(76 * v), INK, 2)
    c.poly([(int(x + 84 * u), int(y + 12 * v)), (int(x + 84 * u), int(y + 30 * v)),
            (int(x + 66 * u), int(y + 21 * v))], GREEN)


def sc_talks(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.circle(int(x + 30 * u), int(y + 30 * v), int(13 * u), INK)
    c.circle(int(x + 70 * u), int(y + 30 * v), int(13 * u), BLUE)
    c.poly([(int(x + 16 * u), int(y + 88 * v)), (int(x + 30 * u), int(y + 48 * v)),
            (int(x + 44 * u), int(y + 88 * v))], INK)
    c.poly([(int(x + 56 * u), int(y + 88 * v)), (int(x + 70 * u), int(y + 48 * v)),
            (int(x + 84 * u), int(y + 88 * v))], BLUE)
    c.fill(int(x + 42 * u), int(y + 58 * v), int(16 * u), int(6 * v), RED)
    c.fill(int(x + 44 * u), int(y + 64 * v), int(12 * u), int(4 * v), RED)


def sc_flood(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.poly([(int(x + 20 * u), int(y + 34 * v)), (int(x + 50 * u), int(y + 10 * v)),
            (int(x + 80 * u), int(y + 34 * v))], RED)
    c.fill(int(x + 28 * u), int(y + 34 * v), int(44 * u), int(26 * v), INK)
    c.fill(int(x + 44 * u), int(y + 44 * v), int(12 * u), int(16 * v), PAPER)
    for wy in (64, 76, 88):
        for wx in range(2, 96, 14):
            c.line(int(x + wx * u), int(y + wy * v), int(x + (wx + 9) * u), int(y + wy * v), BLUE)


def sc_syringe(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.line(int(x + 18 * u), int(y + 82 * v), int(x + 62 * u), int(y + 38 * v), INK)
    c.fill(int(x + 58 * u), int(y + 30 * v), int(20 * u), int(20 * v), BLUE)
    c.frame(int(x + 58 * u), int(y + 30 * v), int(20 * u), int(20 * v), INK)
    c.line(int(x + 74 * u), int(y + 24 * v), int(x + 90 * u), int(y + 8 * v), INK)
    c.fill(int(x + 22 * u), int(y + 62 * v), int(12 * u), int(12 * v), RED)
    c.line(int(x + 10 * u), int(y + 90 * v), int(x + 22 * u), int(y + 78 * v), INK)


def sc_chart(c, x, y, w, h, up=True):
    x, y, u, v = _sc(c, x, y, w, h)
    c.vline(int(x + 12 * u), int(y + 10 * v), int(76 * v), INK, 2)
    c.hline(int(x + 12 * u), int(y + 86 * v), int(80 * u), INK, 2)
    pts = [(16, 70), (32, 62), (48, 66), (64, 44), (80, 30)] if up else \
          [(16, 26), (32, 34), (48, 30), (64, 56), (80, 72)]
    col = GREEN if up else RED
    for i in range(len(pts) - 1):
        c.line(int(x + pts[i][0] * u), int(y + pts[i][1] * v),
               int(x + pts[i + 1][0] * u), int(y + pts[i + 1][1] * v), col)
        c.circle(int(x + pts[i][0] * u), int(y + pts[i][1] * v), int(3 * u), col)
    c.circle(int(x + pts[-1][0] * u), int(y + pts[-1][1] * v), int(3 * u), col)
    c.line(int(x + 80 * u), int(y + pts[-1][1] * v), int(x + 88 * u), int(y + (pts[-1][1] - 8 if up else pts[-1][1] + 8) * v), col)


def sc_court(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.poly([(int(x + 10 * u), int(y + 26 * v)), (int(x + 50 * u), int(y + 6 * v)),
            (int(x + 90 * u), int(y + 26 * v))], INK)
    c.fill(int(x + 12 * u), int(y + 26 * v), int(76 * u), int(6 * v), INK)
    for cx in (22, 40, 58, 76):
        c.fill(int(x + cx * u), int(y + 32 * v), int(7 * u), int(48 * v), INK)
    c.fill(int(x + 10 * u), int(y + 80 * v), int(80 * u), int(8 * v), INK)


def sc_blast(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    import math
    cx, cy = int(x + 50 * u), int(y + 50 * v)
    for k in range(12):
        a = math.radians(k * 30)
        r1 = 12 if k % 2 == 0 else 26
        r2 = 42 if k % 2 == 0 else 30
        c.line(cx + int(r1 * u * math.cos(a)), cy + int(r1 * v * math.sin(a)),
               cx + int(r2 * u * math.cos(a)), cy + int(r2 * v * math.sin(a)), RED)
    c.circle(cx, cy, int(14 * u), GOLD)
    c.circle(cx, cy, int(7 * u), RED)


def sc_oilrig(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.line(int(x + 30 * u), int(y + 88 * v), int(x + 46 * u), int(y + 12 * v), INK)
    c.line(int(x + 70 * u), int(y + 88 * v), int(x + 54 * u), int(y + 12 * v), INK)
    for wy in (30, 50, 70):
        c.line(int(x + (38 + (88 - wy) * 0.12) * u), int(y + wy * v),
               int(x + (62 - (88 - wy) * 0.12) * u), int(y + wy * v), INK)
    c.fill(int(x + 44 * u), int(y + 6 * v), int(12 * u), int(8 * v), RED)
    c.circle(int(x + 50 * u), int(y + 4 * v), int(4 * u), GOLD)


def sc_quake(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 18 * u), int(y + 18 * v), int(30 * u), int(58 * v), INK)
    c.poly([(int(x + 52 * u), int(y + 30 * v)), (int(x + 60 * u), int(y + 76 * v)),
            (int(x + 86 * u), int(y + 76 * v)), (int(x + 78 * u), int(y + 30 * v))], LGREY)
    c.frame(int(x + 52 * u), int(y + 30 * v), int(34 * u), int(46 * v), INK)
    c.line(int(x + 10 * u), int(y + 78 * v), int(x + 34 * u), int(y + 88 * v), RED)
    c.line(int(x + 34 * u), int(y + 88 * v), int(x + 52 * u), int(y + 80 * v), RED)
    c.line(int(x + 52 * u), int(y + 80 * v), int(x + 74 * u), int(y + 90 * v), RED)
    c.line(int(x + 74 * u), int(y + 90 * v), int(x + 92 * u), int(y + 82 * v), RED)


def sc_market(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    for i, bh in enumerate((26, 40, 34, 56, 70)):
        bx = int(x + (12 + i * 16) * u)
        c.fill(bx, int(y + (86 - bh) * v), int(11 * u), int(bh * v), BLUE if i < 4 else GREEN)
    c.line(int(x + 10 * u), int(y + 60 * v), int(x + 90 * u), int(y + 16 * v), RED)
    c.poly([(int(x + 90 * u), int(y + 16 * v)), (int(x + 78 * u), int(y + 16 * v)),
            (int(x + 90 * u), int(y + 28 * v))], RED)


def sc_sport(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.circle(int(x + 38 * u), int(y + 52 * v), int(26 * u), PAPER)
    c.circle(int(x + 38 * u), int(y + 52 * v), int(26 * u), INK, filled=False)
    c.poly([(int(x + 38 * u), int(y + 40 * v)), (int(x + 50 * u), int(y + 48 * v)),
            (int(x + 46 * u), int(y + 62 * v)), (int(x + 30 * u), int(y + 62 * v)),
            (int(x + 26 * u), int(y + 48 * v))], INK)
    c.line(int(x + 66 * u), int(y + 30 * v), int(x + 66 * u), int(y + 62 * v), GOLD)
    c.line(int(x + 66 * u), int(y + 62 * v), int(x + 92 * u), int(y + 62 * v), GOLD)
    c.poly([(int(x + 62 * u), int(y + 30 * v)), (int(x + 70 * u), int(y + 30 * v)),
            (int(x + 70 * u), int(y + 52 * v)), (int(x + 62 * u), int(y + 52 * v))], GOLD)


def sc_f1(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 12 * u), int(y + 52 * v), int(76 * u), int(16 * v), RED)
    c.poly([(int(x + 34 * u), int(y + 52 * v)), (int(x + 44 * u), int(y + 34 * v)),
            (int(x + 62 * u), int(y + 34 * v)), (int(x + 70 * u), int(y + 52 * v))], RED)
    c.fill(int(x + 46 * u), int(y + 38 * v), int(14 * u), int(12 * v), PAPER)
    c.circle(int(x + 26 * u), int(y + 70 * v), int(9 * u), INK)
    c.circle(int(x + 74 * u), int(y + 70 * v), int(9 * u), INK)
    c.circle(int(x + 26 * u), int(y + 70 * v), int(4 * u), PAPER)
    c.circle(int(x + 74 * u), int(y + 70 * v), int(4 * u), PAPER)
    c.fill(int(x + 84 * u), int(y + 30 * v), int(10 * u), int(22 * v), INK)


def sc_music(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.circle(int(x + 30 * u), int(y + 70 * v), int(12 * u), INK)
    c.circle(int(x + 68 * u), int(y + 58 * v), int(12 * u), INK)
    c.vline(int(x + 40 * u), int(y + 18 * v), int(54 * v), INK, 3)
    c.vline(int(x + 78 * u), int(y + 10 * v), int(50 * v), INK, 3)
    c.line(int(x + 40 * u), int(y + 18 * v), int(x + 78 * u), int(y + 10 * v), INK)


def sc_chip(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 28 * u), int(y + 28 * v), int(44 * u), int(44 * v), BLUE)
    c.frame(int(x + 28 * u), int(y + 28 * v), int(44 * u), int(44 * v), INK)
    c.fill(int(x + 40 * u), int(y + 40 * v), int(20 * u), int(20 * v), GOLD)
    for px in (32, 44, 56, 68):
        c.fill(int(x + px * u), int(y + 16 * v), int(4 * u), int(12 * v), INK)
        c.fill(int(x + px * u), int(y + 72 * v), int(4 * u), int(12 * v), INK)
        c.fill(int(x + 16 * u), int(y + px * v), int(12 * u), int(4 * v), INK)
        c.fill(int(x + 72 * u), int(y + px * v), int(12 * u), int(4 * v), INK)


def sc_protest(c, x, y, w, h):
    x, y, u, v = _sc(c, x, y, w, h)
    c.fill(int(x + 30 * u), int(y + 12 * v), int(40 * u), int(26 * v), PAPER)
    c.frame(int(x + 30 * u), int(y + 12 * v), int(40 * u), int(26 * v), RED)
    c.fill(int(x + 36 * u), int(y + 20 * v), int(28 * u), int(4 * v), RED)
    c.fill(int(x + 36 * u), int(y + 28 * v), int(18 * u), int(4 * v), RED)
    c.vline(int(x + 50 * u), int(y + 38 * v), int(20 * v), INK, 2)
    for hx in (18, 38, 62, 82):
        c.circle(int(x + hx * u), int(y + 72 * v), int(9 * u), INK)
        c.poly([(int(x + (hx - 12) * u), int(y + 90 * v)), (int(x + hx * u), int(y + 80 * v)),
                (int(x + (hx + 12) * u), int(y + 90 * v))], INK)

# ---------------------------------------------------------------- data
REGIONS = [
    ("W EUROPE", INK), ("E EUROPE", BLUE), ("MID EAST", RED),
    ("E ASIA", GOLD), ("S ASIA", GREEN), ("SE ASIA", (120, 70, 140)),
    ("AFRICA", (200, 110, 30)), ("N AMERICA", (30, 130, 130)),
    ("LAT AMERICA", (90, 160, 60)), ("OCEANIA", (150, 90, 160)),
]
REGION_NAMES = [r[0] for r in REGIONS]

LEAD = ("SPAIN SWINGS RIGHT: PP AND VOX WIN MAJORITY, SANCHEZ CONCEDES",
        "SPAIN'S CONSERVATIVE PEOPLE'S PARTY AND THE FAR-RIGHT VOX WON A "
        "MAJORITY IN SUNDAY'S SNAP ELECTION, ENDING PEDRO SANCHEZ'S EIGHT "
        "YEARS AS PRIME MINISTER. PP 133 SEATS, SOCIALISTS 115, VOX 52.",
        "ballot", "W EUROPE", "CONFIRMED")

HEROES = [
    ("PAKISTAN SENDS TROOPS TO SAUDI ARABIA",
     "ISLAMABAD SENDS TROOPS TO DEFEND THE KINGDOM AFTER HOUTHI ATTACKS "
     "ON JEDDAH AND GAS SITES, THE FIRST BIG MOVE UNDER THE AUGUST PACT "
     "WITH RIYADH AND ANKARA.",
     "convoy", "MID EAST", "CONFIRMED"),
    ("TAIWAN: FINAL COUNT, NUCLEAR VOTE PASSES",
     "KMT TAKES 11 OF 22 MAYORAL SEATS, DPP 10. THE NUCLEAR REFERENDUM "
     "PASSES: 7.43M YES (62%) TO 4.56M NO. BEIJING RENEWS ITS CALL FOR "
     "REUNIFICATION.",
     "referendum", "E ASIA", "CONFIRMED"),
    ("RUSSIA: 1,246 DRONES DOWNED, STRIKES KILL 10+",
     "MOSCOW SAYS IT SHOT DOWN 1,246 UKRAINIAN DRONES OVERNIGHT. STRIKES "
     "ACROSS UKRAINE KILL AT LEAST 10. KYIV HITS A REFINERY AND TWO SITES "
     "DEEP INSIDE RUSSIA.",
     "drone", "E EUROPE", "REPORTED"),
]

MIDS = [
    ("US CALLS IRAN HORMUZ CLAIMS FABRICATED",
     "WASHINGTON DISMISSES TEHRAN'S CLAIM THAT TWO TANKERS HIT NAVAL MINES "
     "IN THE STRAIT. THE TANKERS WERE HIT NEAR OMAN ON SATURDAY.",
     "ship_mine", "MID EAST", "CLAIM"),
    ("US DOWNS 6 DRONES OVER UK BASE",
     "US FORCES DEFEND AGAINST SIX DRONES ABOVE A BRITISH MILITARY BASE. "
     "AN IRAN LINK IS BEING EXAMINED, THE FT REPORTS.",
     "drone", "W EUROPE", "REPORTED"),
    ("GAZA FORCE APPROVED; STRIKES KILL 8",
     "ISRAEL'S CARETAKER GOVERNMENT APPROVES A PILOT DEPLOYMENT OF THE "
     "INTERNATIONAL STABILIZATION FORCE. EIGHT EU STATES URGE PA POLLS.",
     "gaza", "MID EAST", "CONFIRMED"),
    ("NETANYAHU ROTATION TALKS COLLAPSE",
     "EISENKOT ENDS TALKS WITH NETANYAHU AND REJECTS THE UNITY-GOVERNMENT "
     "ROTATION DEAL HOURS AFTER IT WAS OFFERED.",
     "talks", "MID EAST", "CONFIRMED"),
    ("EL NINO FLOODS KILL 34 IN ECUADOR",
     "HEAVY RAIN FLOODS COASTAL CITIES FROM ECUADOR INTO NORTHERN PERU. "
     "34 DEATHS REPORTED IN ECUADOR.",
     "flood", "LAT AMERICA", "CONFIRMED"),
    ("UGANDA STARTS FIRST AFRICA MRNA EBOLA TRIAL",
     "AFRICA'S FIRST TRIAL OF AN MRNA VACCINE AGAINST THE BUNDIBUGYO "
     "EBOLA STRAIN BEGINS IN UGANDA.",
     "syringe", "AFRICA", "CONFIRMED"),
    ("MEASLES DEATHS AT HISTORIC LOW",
     "THE WHO SAYS MEASLES DEATHS WORLDWIDE HAVE FALLEN TO A HISTORIC "
     "LOW, A RARE BRIGHT SPOT IN GLOBAL HEALTH.",
     "chart", "W EUROPE", "OFFICIAL"),
    ("DUTERTE ICC TRIAL BEGINS",
     "THE FORMER PHILIPPINE PRESIDENT'S TRIAL OPENS AT THE HAGUE OVER "
     "HIS DEADLY DRUG WAR.",
     "court", "W EUROPE", "CONFIRMED"),
    ("MYANMAR STRIKES KILL NEARLY 50",
     "AIR STRIKES HIT A WEDDING VENUE AND WESTERN COMMUNITIES. MORE THAN "
     "70 CIVILIANS KILLED IN THREE DAYS, THE AP REPORTS.",
     "blast", "SE ASIA", "REPORTED"),
    ("FALKLANDS OIL DRILLING GOES AHEAD",
     "A SEA-LAW TRIBUNAL REJECTS ARGENTINA'S BID TO HALT THE SEA LION "
     "OIL PROJECT OFF THE FALKLANDS.",
     "oilrig", "LAT AMERICA", "CONFIRMED"),
    ("5.0 QUAKE SHAKES LOS ANGELES",
     "A MAGNITUDE 5.0 EARTHQUAKE SHAKES THE LOS ANGELES AREA. NO MAJOR "
     "DAMAGE REPORTED AT FIRST CHECK.",
     "quake", "N AMERICA", "CONFIRMED"),
    ("STOCKS RALLY; FRANCE SLIPS INTO RECESSION",
     "S&P 500 UP 1.6%, SHANGHAI UP 3.73%, GOLD UP 2.91% AS OIL SLIDES. "
     "BRENT $90.84. FRANCE SLIPS INTO RECESSION.",
     "market", "W EUROPE", "CONFIRMED"),
]

ALSO = [
    ("CRETE: 2,000 MIGRANTS BY BOAT SINCE FRIDAY; 1,000 RESCUED", "W EUROPE"),
    ("BALOCHISTAN: 11 COAL MINERS ABDUCTED AND KILLED", "S ASIA"),
    ("SUDAN: 14 CIVILIANS KILLED IN WEST KORDOFAN DRONE ATTACKS", "AFRICA"),
    ("TIRANA: STUDENT-LED PROTESTS TURN VIOLENT", "E EUROPE"),
    ("TBILISI: THOUSANDS RALLY FOR A PRO-EUROPEAN COURSE", "E EUROPE"),
    ("IRAQ: 7 FRENCH ISIS MEMBERS SENTENCED TO LIFE", "MID EAST"),
    ("SHEINBAUM: DEA TIPLINES IN MEXICO ARE CLEARLY MEDDLING", "N AMERICA"),
    ("SPACEX: STARLINK-IRAN REPORT IS PATENTLY FALSE", "N AMERICA"),
    ("AMAZON WORKERS STRIKE IN 20 COUNTRIES", "N AMERICA"),
    ("SWISS VOTERS EASE STRICT ARMS EXPORT RULES", "W EUROPE"),
    ("MIKE LOVE, BEACH BOYS CO-FOUNDER, DIES AT 85", "N AMERICA"),
    ("OPENAI COUNTER-SUES APPLE IN CALIFORNIA", "N AMERICA"),
    ("OPEC+ TO SET 2027 OUTPUT TARGETS; BRENT $95.44", "MID EAST"),
    ("DRC EBOLA: 12,000+ CASES, 5,900 DEATHS, WHO SAYS", "AFRICA"),
    ("SAUDI INTERCEPTS MISSILES AIMED AT RIYADH, AL-SHUQAIQ", "MID EAST"),
    ("EUROPE TO VOTE ON FIRST HUMAN SPACEFLIGHT PROGRAM", "W EUROPE"),
    ("UN WARNS HUNGER IS WORSENING IN 16 COUNTRIES", "AFRICA"),
    ("NEW ZEALAND VOTE DEADLOCKED; CENTRIST IS DECIDER", "OCEANIA"),
    ("F1 QATAR: ANTONELLI WINS; RUSSELL LOSES WIN TO DEBRIS", "MID EAST"),
    ("DAVIS CUP: ITALY BEAT SPAIN FOR 4TH STRAIGHT TITLE", "W EUROPE"),
    ("SHIFFRIN: 100TH WORLD CUP SLALOM PODIUM", "N AMERICA"),
    ("NFL: 49ERS RALLY PAST SEAHAWKS; TEXANS BEAT RAVENS IN OT", "N AMERICA"),
    ("PREMIER LEAGUE: ARSENAL 2-2 CITY; LIVERPOOL 1-1 EVERTON", "W EUROPE"),
    ("WIZARDS FIRE COACH BRIAN KEEFE AFTER BLOWOUT LOSS", "N AMERICA"),
    ("YANKEES SIGN LUIS ARRAEZ IN $45M DEAL", "N AMERICA"),
    ("NHS BLOOD TEST TO CRACK MYSTERY CANCERS", "W EUROPE"),
    ("EARLY HUMANS COLLECTED STONES 500,000 YEARS AGO", "AFRICA"),
    ("UKRAINE'S 1.3-TON ROBOT FIREFIGHTER FIGHTS FIRES AT 50M", "E EUROPE"),
    ("NVIDIA: HUANG TO TESTIFY DEC 1; WHITE HOUSE DOWNPLAYS RISK", "N AMERICA"),
    ("WORLD LIBERTY CRYPTO TOKEN CRASHES 50%", "N AMERICA"),
]

TIMELINE = [
    ("02:00", "TAIWAN FINAL COUNT OUT"),
    ("06:30", "PAKISTAN TROOPS SEND-OFF"),
    ("10:00", "US REJECTS HORMUZ CLAIMS"),
    ("14:00", "DUTERTE TRIAL OPENS"),
    ("19:00", "SPAIN POLLS CLOSE"),
    ("21:30", "SANCHEZ CONCEDES"),
]

NUMBERS = [
    ("1,246", "DRONES DOWNED"),
    ("133", "PP SEATS IN SPAIN"),
    ("62%", "YES IN NUCLEAR VOTE"),
    ("34", "FLOOD DEATHS"),
    ("$90.84", "BRENT CRUDE"),
    ("2,000", "MIGRANTS TO CRETE"),
]

LEFT_OUT = ("PALMEIRAS 1-0 ESTUDIANTES (28 NOV) - AFGHANISTAN SCHOOL BLAST "
            "(28 NOV) - HORMUZ TANKER STRIKES (28 NOV) - ZAPORIZHZHIA "
            "STRIKE (24 NOV) - SHENZHOU-24 LAUNCH (25 NOV)")

FIELDS = ("POLITICS ELECTIONS CONFLICT ENERGY MARKETS HEALTH CLIMATE "
          "JUSTICE MIGRATION DISASTER TECHNOLOGY SPACE SPORT CULTURE "
          "DIPLOMACY TRADE SCIENCE SOCIETY ENVIRONMENT")

# World map: rough continent polygons in a 0-100 x 0-25 grid (flat strip).
CONTINENTS = [
    [(4, 3), (20, 1), (34, 2), (30, 5), (26, 8), (18, 9), (10, 7), (4, 5)],
    [(36, 1), (42, 1), (42, 3), (36, 3)],
    [(28, 12), (36, 12), (40, 16), (36, 21), (30, 19), (26, 15)],
    [(46, 3), (54, 2), (56, 5), (50, 6), (46, 5)],
    [(46, 9), (58, 8), (60, 12), (54, 16), (48, 14)],
    [(58, 2), (92, 1), (96, 5), (88, 8), (76, 9), (66, 6), (58, 4)],
    [(76, 11), (84, 11), (84, 13), (76, 13)],
    [(82, 16), (94, 16), (94, 19), (82, 19)],
]
# (number, map-x, map-y) — spread so no two pins collide on the flat strip.
PINS = [
    (1, 45, 7), (2, 63, 11), (3, 88, 7), (4, 57, 2), (5, 66, 8),
    (6, 43, 3), (7, 59, 6), (8, 50, 2), (9, 29, 15), (10, 56, 13),
    (11, 9, 6), (12, 31, 22),
]

SCENES = {
    "ballot": sc_ballot, "convoy": sc_convoy, "referendum": sc_referendum,
    "drone": sc_drone, "ship_mine": sc_ship_mine, "gaza": sc_gaza,
    "talks": sc_talks, "flood": sc_flood, "syringe": sc_syringe,
    "chart": lambda c, x, y, w, h: sc_chart(c, x, y, w, h, up=False),
    "court": sc_court, "blast": sc_blast, "oilrig": sc_oilrig,
    "quake": sc_quake, "market": sc_market, "sport": sc_sport,
    "f1": sc_f1, "music": sc_music, "chip": sc_chip, "protest": sc_protest,
}

# ---------------------------------------------------------------- layout
def chip(c, x, y, s, col=RED):
    w = text_w(s, 1) + 10
    c.fill(x, y, w, 12, col)
    draw_text(c, x + 5, y + 2, s, 1, PAPER)
    return w


def region_counts():
    counts = {name: 0 for name in REGION_NAMES}
    for st in [LEAD] + HEROES + MIDS:
        counts[st[3]] += 1
    for _, rg in ALSO:
        counts[rg] += 1
    return counts


def trunc(s, maxw, scale=1):
    while s and text_w(s, scale) > maxw:
        s = s.rsplit(" ", 1)[0] if " " in s else s[:-1]
    return s


def wrap_lines(s, maxw, scale=1, n=2):
    """Split s into at most n wrapped lines that fit maxw."""
    words = s.upper().split()
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if text_w(trial, scale) <= maxw or not line:
            line = trial
        else:
            lines.append(line)
            line = w
            if len(lines) == n:
                break
    if line and len(lines) < n:
        lines.append(line)
    if len(lines) == n and words and lines[-1] != words[-1]:
        lines[-1] = trunc(lines[-1] + " ...", maxw, scale)
    return lines


def draw_map(c, x, y, w, h):
    c.fill(x, y, w, h, (240, 244, 248))
    c.frame(x, y, w, h, INK)
    mx, my = w / 100.0, h / 25.0
    for poly_pts in CONTINENTS:
        pts = [(int(x + px * mx), int(y + py * my)) for px, py in poly_pts]
        c.poly(pts, LGREY)
        c.poly(pts, INK, filled=False)
    for num, px, py in PINS:
        cx, cy = int(x + px * mx), int(y + py * my)
        c.circle(cx, cy, 6, RED)
        c.circle(cx, cy, 6, INK, filled=False)
        lab = str(num)
        draw_text(c, cx - text_w(lab, 1) // 2, cy - 3, lab, 1, PAPER)


def build():
    c = Canvas(W, H, PAPER)
    # masthead
    c.hline(0, 4, W, INK, 3)
    draw_text(c, W // 2, 14, "THE WORLD IN ONE DAY", 3, INK, "c")
    draw_text(c, W // 2, 44, "SUNDAY 29 NOVEMBER 2026", 2, RED, "c")
    draw_text(c, W // 2, 72,
              "46 DATED STORIES - 10 REGIONS - 19 FIELDS - EVERY ONE DATED 29 NOV 2026",
              1, INK, "c")
    c.hline(24, 92, W - 48, INK, 3)
    c.hline(24, 97, W - 48, INK, 1)

    # lead strip
    lx, lw = 24, 736
    chip(c, lx, 106, LEAD[4])
    draw_text(c, lx, 122, trunc(LEAD[0], lw, 2), 2, INK)
    wrap(c, lx, 146, LEAD[1], lw, 1, INK, lh=9)
    c.set_clip(780, 104, 1000, 164)
    c.fill(780, 104, 220, 60, LGREY)
    SCENES[LEAD[2]](c, 788, 108, 204, 52)
    c.reset_clip()
    c.frame(780, 104, 220, 60, INK)
    c.hline(24, 170, W - 48, INK, 1)

    # timeline strip
    tw = (W - 48) // 6
    for i, (t, txt) in enumerate(TIMELINE):
        tx = 24 + i * tw
        draw_text(c, tx, 176, t, 1, RED)
        wrap(c, tx, 186, txt, tw - 10, 1, INK, lh=8)
    c.hline(24, 206, W - 48, INK, 1)

    # numbers strip
    nw = (W - 48) // 6
    for i, (num, lab) in enumerate(NUMBERS):
        nx = 24 + i * nw
        draw_text(c, nx, 212, num, 2, INK)
        wrap(c, nx, 234, lab, nw - 10, 1, GREY, lh=8)
    c.hline(24, 250, W - 48, INK, 1)

    # region bar
    counts = region_counts()
    total = sum(counts.values())
    bx, bw, by = 24, W - 48, 258
    for name, col in REGIONS:
        seg = max(4, int(bw * counts[name] / total))
        c.fill(bx, by, seg, 12, col)
        bx += seg
    leg = "  ".join("%s %d" % (n, counts[n]) for n in REGION_NAMES)
    draw_text(c, W // 2, 274, leg, 1, INK, "c")

    # heroes
    hy, hh = 290, 158
    for i, (title, body, scene, region, tag) in enumerate(HEROES):
        hx = 24 + i * 328
        hw = 320
        c.frame(hx, hy, hw, hh, INK)
        c.set_clip(hx + 2, hy + 2, hx + hw - 2, hy + 86)
        c.fill(hx + 2, hy + 2, hw - 4, 84, LGREY)
        SCENES[scene](c, hx + 90, hy + 6, 140, 76)
        c.reset_clip()
        chip(c, hx + 8, hy + 92, tag)
        draw_text(c, hx + 8, hy + 92, "", 1)
        y = wrap(c, hx + 8, hy + 108, title, hw - 16, 1, INK, lh=9)
        wrap(c, hx + 8, y + 2, body, hw - 16, 1, GREY, lh=9)
        draw_text(c, hx + hw - 8, hy + 92, region, 1, RED, "r")

    # mid cards
    my, mh = 456, 40
    for i, (title, body, scene, region, tag) in enumerate(MIDS):
        row, col = divmod(i, 2)
        mx = 24 + col * 496
        myy = my + row * 42
        c.frame(mx, myy, 488, mh, INK)
        c.set_clip(mx + 2, myy + 2, mx + 58, myy + mh - 2)
        c.fill(mx + 2, myy + 2, 56, mh - 4, LGREY)
        SCENES[scene](c, mx + 6, myy + 4, 48, mh - 8)
        c.reset_clip()
        draw_text(c, mx + 64, myy + 3, trunc(title, 416, 1), 1, INK)
        for j, ln in enumerate(wrap_lines(body, 416, 1, 2)):
            draw_text(c, mx + 64, myy + 13 + j * 10, ln, 1, GREY)
        draw_text(c, mx + 480, myy + 3, tag, 1, RED, "r")

    # ALSO list
    draw_text(c, 24, 712, "ALSO ON SUNDAY 29 NOVEMBER", 2, INK)
    c.hline(24, 734, W - 48, INK, 2)
    for i, (txt, region) in enumerate(ALSO):
        col = i // 15
        row = i % 15
        ax = 24 + col * 496
        ay = 742 + row * 11
        draw_text(c, ax, ay, "%02d" % (i + 1), 1, RED)
        draw_text(c, ax + 22, ay, trunc(txt, 452, 1), 1, INK)

    # date check + map
    dy = 912
    c.fill(24, dy, 470, 78, (255, 238, 238))
    c.frame(24, dy, 470, 78, RED, 2)
    draw_text(c, 36, dy + 8, "DATE CHECK", 2, RED)
    wrap(c, 36, dy + 32,
         "EVERY STORY ABOVE HAPPENED OR WAS FIRST REPORTED ON SUNDAY "
         "29 NOVEMBER 2026. LEFT OUT ON PURPOSE:", 446, 1, INK, lh=9)
    wrap(c, 36, dy + 52, LEFT_OUT, 446, 1, GREY, lh=9)
    draw_text(c, 512, dy - 2, "WHERE IT HAPPENED - NUMBERED PINS", 1, INK)
    draw_map(c, 512, dy + 10, 464, 68)

    # footer
    c.hline(24, 996, W - 48, INK, 1)
    draw_text(c, W // 2, 1002,
              "SOURCES: AP REUTERS BBC AL JAZEERA AFP CNA/CEC EL PAIS - "
              "DRAWN BY CODE, NO PHOTOGRAPHS", 1, GREY, "c")
    draw_text(c, W // 2, 1013, FIELDS, 1, GREY, "c")
    return c


def grain(c, density=0.05):
    rnd = random.Random(20261129)
    for _ in range(int(W * H * density)):
        x = rnd.randrange(W)
        y = rnd.randrange(H)
        i = (y * W + x) * 3
        d = 1 if rnd.random() < 0.5 else -1
        for k in range(3):
            v = c.px[i + k] + d
            c.px[i + k] = 255 if v > 255 else (0 if v < 0 else v)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    c = build()
    grain(c, density=0.16)
    path = os.path.join(outdir, "entry.png")
    write_png(path, c.px, W, H)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
