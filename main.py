#!/usr/bin/env python3
"""Sum up 3 December 2026 world news in one image.

Python 3.13, standard library only. Draws a 1024x1024 newspaper front page
and writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png
outside the grader). No network, no clock, no randomness: two runs write
identical bytes.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""
import os
import struct
import sys
import zlib
from pathlib import Path

W = 1024
H = 1024

PAPER = (246, 241, 229)
INK = (25, 23, 19)
RED = (179, 35, 27)
BLUE = (31, 78, 121)
GOLD = (176, 138, 28)
SKY_TOP = (44, 54, 84)
SKY_MID = (122, 106, 138)
SKY_LOW = (224, 153, 92)
BLDG = (35, 35, 43)
BLAST = (245, 179, 1)
FIRE = (228, 87, 46)
SMOKE = (120, 118, 112)
GREY = (90, 86, 78)
LIGHT_GREY = (210, 204, 188)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def disc(self, cx, cy, r, c):
        self.circle(cx, cy, r, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 <= d <= r * r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        # Scanline fill of a simple polygon.
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[i])), min(self.w, int(xs[i + 1]) + 1)):
                    self.set(x, y, c)

    def to_png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            return out

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        return png


# 5x7 bitmap font. Each glyph is one string: 7 rows of 5 bits, rows
# separated by a space. Uppercase headlines only; lowercase maps to upper.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    ":": "00000 01100 01100 00000 01100 01100 00000",
    ";": "00000 01100 01100 00000 01100 00100 01000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "&": "01100 10010 10100 01000 10101 10010 01101",
    "%": "11001 11010 00010 00100 01000 01011 10011",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "$": "00100 01111 10100 01110 00101 11110 00100",
    "=": "00000 00000 11111 00000 11111 00000 00000",
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """Draw uppercase text; returns width used."""
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT["?"])
        rows = g.split(" ")
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return cx - x - scale


def draw_centered(cv, cx, y, s, scale, color):
    w = text_w(s, scale)
    return draw_text(cv, cx - w // 2, y, s, scale, color)


def wrap(s, scale, max_w):
    """Greedy word wrap; returns list of lines that fit max_w pixels."""
    lines = []
    for para in s.split("\n"):
        words = para.split(" ")
        cur = ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
    return lines


def para(cv, x, y, s, scale, max_w, color, leading=None):
    """Draw a wrapped paragraph; returns y after the last line."""
    lh = leading if leading is not None else 9 * scale
    for ln in wrap(s, scale, max_w):
        draw_text(cv, x, y, ln, scale, color)
        y += lh
    return y


# ---- pictograms -------------------------------------------------------

def blast(cv, cx, cy, r, core, mid, outer):
    """Starburst explosion: layered spikes + core disc."""
    import math
    for k in range(12):
        a = k * math.pi / 6
        x1 = cx + int(r * 0.45 * math.cos(a))
        y1 = cy + int(r * 0.45 * math.sin(a))
        x2 = cx + int(r * math.cos(a))
        y2 = cy + int(r * math.sin(a))
        cv.line(x1, y1, x2, y2, outer, 5)
    for k in range(12):
        a = (k + 0.5) * math.pi / 6
        x1 = cx + int(r * 0.35 * math.cos(a))
        y1 = cy + int(r * 0.35 * math.sin(a))
        x2 = cx + int(r * 0.7 * math.cos(a))
        y2 = cy + int(r * 0.7 * math.sin(a))
        cv.line(x1, y1, x2, y2, mid, 4)
    cv.circle(cx, cy, int(r * 0.42), core)
    cv.circle(cx, cy, int(r * 0.22), (255, 244, 200))


def skyline(cv, x, y, w, h):
    """Dusk sky over a city skyline, two blasts, smoke, lit windows."""
    # Sky bands.
    band = h // 3
    cv.rect(x, y, w, band, SKY_TOP)
    cv.rect(x, y + band, w, band, SKY_MID)
    cv.rect(x, y + 2 * band, w, h - 2 * band, SKY_LOW)
    # Stars.
    for sx, sy in ((40, 18), (150, 30), (260, 12), (420, 26), (560, 14),
                   (700, 30), (830, 16), (920, 34), (60, 52), (330, 48),
                   (610, 52), (880, 52)):
        cv.rect(x + sx, y + sy, 3, 3, (240, 235, 220))
    # Buildings, back row then front row.
    ground = y + h
    backs = [(0, 150, 90), (95, 120, 70), (170, 165, 80), (255, 110, 60),
             (320, 145, 95), (420, 120, 70), (495, 160, 85), (585, 105, 60),
             (650, 140, 90), (745, 115, 65), (815, 155, 80), (900, 125, 76)]
    for bx, bh, bw in backs:
        cv.rect(x + bx, ground - bh - 60, bw, bh + 60, (58, 56, 74))
    fronts = [(30, 95, 70), (120, 130, 60), (200, 90, 80), (300, 120, 55),
              (380, 85, 75), (480, 125, 60), (560, 95, 80), (660, 135, 55),
              (735, 90, 70), (825, 120, 60), (905, 100, 55)]
    for bx, bh, bw in fronts:
        cv.rect(x + bx, ground - bh - 20, bw, bh + 20, BLDG)
        # A few lit windows.
        for wy in range(ground - bh + 2, ground - 24, 16):
            for wx in range(x + bx + 8, x + bx + bw - 8, 18):
                if (wx * 7 + wy * 13) % 5 == 0:
                    cv.rect(wx, wy, 5, 7, (255, 214, 120))
    # Smoke puffs and blasts.
    cv.circle(x + 300, y + 52, 26, SMOKE)
    cv.circle(x + 330, y + 40, 20, SMOKE)
    cv.circle(x + 700, y + 60, 24, SMOKE)
    cv.circle(x + 726, y + 46, 17, SMOKE)
    blast(cv, x + 315, y + 105, 42, BLAST, FIRE, (255, 120, 40))
    blast(cv, x + 712, y + 118, 34, BLAST, FIRE, (255, 120, 40))
    # Ground band.
    cv.rect(x, ground - 14, w, 14, (20, 20, 26))


def capitol(cv, x, y, w, h):
    """Simple US Capitol dome."""
    cx = x + w // 2
    base = y + h
    cv.rect(x + 8, base - 14, w - 16, 14, INK)
    # Columns.
    for i in range(5):
        colx = x + 18 + i * ((w - 36) // 4)
        cv.rect(colx, base - 52, 8, 38, INK)
    cv.rect(x + 8, base - 58, w - 16, 7, INK)
    # Dome.
    cv.circle(cx, base - 62, 26, INK)
    cv.rect(cx - 26, base - 62, 52, 8, PAPER)
    cv.rect(cx - 3, base - 92, 6, 30, INK)
    cv.circle(cx, base - 94, 4, INK)


def chip(cv, x, y, w, h):
    """Microchip with pins."""
    cx, cy = x + w // 2, y + h // 2
    for i in range(4):
        px = x + 14 + i * ((w - 28) // 3)
        cv.rect(px, y, 6, 12, INK)
        cv.rect(px, y + h - 12, 6, 12, INK)
        py = y + 14 + i * ((h - 28) // 3)
        cv.rect(x, py, 12, 6, INK)
        cv.rect(x + w - 12, py, 12, 6, INK)
    cv.rect(x + 12, y + 12, w - 24, h - 24, INK)
    cv.rect(x + 20, y + 20, w - 40, h - 40, PAPER)
    cv.rect(cx - 16, cy - 16, 32, 32, RED)
    cv.rect(cx - 16, cy - 16, 32, 6, INK)
    draw_text(cv, cx - 9, cy + 2, "AI", 2, INK)


def portrait(cv, x, y, w, h):
    """Elderly statesman portrait: head, hair, suit, tie."""
    cx = x + w // 2
    cv.circle(cx, y + 34, 26, (232, 196, 160))
    # White hair arc.
    cv.circle(cx - 18, y + 20, 10, (240, 240, 235))
    cv.circle(cx + 18, y + 20, 10, (240, 240, 235))
    cv.circle(cx, y + 12, 12, (240, 240, 235))
    # Glasses.
    cv.ring(cx - 11, y + 34, 8, INK, 2)
    cv.ring(cx + 11, y + 34, 8, INK, 2)
    cv.line(cx - 3, y + 34, cx + 3, y + 34, INK, 2)
    # Smile.
    cv.line(cx - 8, y + 48, cx + 8, y + 48, INK, 2)
    # Suit and tie.
    cv.poly([(x + 6, y + h), (x + 6, y + 66), (cx - 26, y + 58),
             (cx, y + 78), (cx + 26, y + 58), (x + w - 6, y + 66),
             (x + w - 6, y + h)], (38, 42, 58))
    cv.poly([(cx - 7, y + 62), (cx + 7, y + 62), (cx + 4, y + h - 4),
             (cx - 4, y + h - 4)], RED)


def boat(cv, x, y, w, h):
    """Small boat on waves."""
    cy = y + h // 2 - 6
    cv.poly([(x + 10, cy), (x + w - 10, cy), (x + w - 26, cy + 22),
             (x + 26, cy + 22)], (120, 60, 30))
    cv.rect(x + w // 2 - 3, cy - 22, 6, 22, INK)
    cv.poly([(x + w // 2 + 3, cy - 22), (x + w // 2 + 3, cy - 4),
             (x + w // 2 + 34, cy - 4)], PAPER)
    cv.rect(x + w // 2 + 3, cy - 22, 34, 3, INK)
    for i, wy in enumerate((cy + 26, cy + 34)):
        for k in range(5):
            wx = x + 8 + k * 20 + (10 if i else 0)
            cv.line(wx, wy, wx + 12, wy, BLUE, 3)


def car(cv, x, y, w, h):
    """Car side view."""
    cy = y + h // 2 + 2
    cv.poly([(x + 8, cy), (x + 22, cy - 22), (x + 48, cy - 26),
             (x + 70, cy - 22), (x + w - 8, cy), (x + w - 8, cy + 10),
             (x + 8, cy + 10)], RED)
    cv.circle(x + 26, cy + 12, 9, INK)
    cv.circle(x + 26, cy + 12, 4, PAPER)
    cv.circle(x + w - 26, cy + 12, 9, INK)
    cv.circle(x + w - 26, cy + 12, 4, PAPER)
    cv.rect(x + 30, cy - 20, 16, 12, (180, 210, 230))
    cv.rect(x + 52, cy - 20, 16, 12, (180, 210, 230))


def note(cv, x, y, w, h):
    """Music note."""
    cv.circle(x + 22, y + h - 26, 12, INK)
    cv.circle(x + 22, y + h - 26, 5, PAPER)
    cv.rect(x + 32, y + 12, 5, h - 38, INK)
    cv.line(x + 37, y + 12, x + 62, y + 22, INK, 4)
    cv.circle(x + 62, y + 34, 4, INK)


def flags(cv, x, y, w, h):
    """Two crossed flags."""
    cv.line(x + 14, y + 10, x + 30, y + h - 12, INK, 4)
    cv.line(x + w - 14, y + 10, x + w - 30, y + h - 12, INK, 4)
    cv.poly([(x + 14, y + 10), (x + 52, y + 18), (x + 44, y + 40),
             (x + 14, y + 32)], RED)
    cv.poly([(x + w - 14, y + 10), (x + w - 52, y + 18), (x + w - 44, y + 40),
             (x + w - 14, y + 32)], BLUE)
    for sx, sy in ((x + 26, y + 22), (x + w - 26, y + 22)):
        for dx, dy in ((-3, -3), (3, -3), (-3, 3), (3, 3), (0, 0)):
            cv.set(sx + dx, sy + dy, GOLD)


# ---- page --------------------------------------------------------------

def draw_page():
    cv = Canvas(W, H, PAPER)
    # Double border.
    cv.rect(0, 0, W, H, INK)
    cv.rect(6, 6, W - 12, H - 12, PAPER)
    cv.rect(14, 14, W - 28, H - 28, INK)
    cv.rect(16, 16, W - 32, H - 32, PAPER)

    # Masthead.
    draw_centered(cv, W // 2, 34, "THE WORLD", 10, INK)
    cv.hline(60, 118, W - 120, INK, 3)
    draw_centered(cv, W // 2, 130, "IN ONE DAY  -  THE NEWS THAT MATTERED", 2, RED)
    draw_centered(cv, W // 2, 156, "THURSDAY, 3 DECEMBER 2026", 3, INK)
    cv.hline(60, 186, W - 120, INK, 2)

    # Lead art: Kyiv under fire.
    skyline(cv, 60, 198, W - 120, 250)

    # Lead headline.
    draw_centered(cv, W // 2, 462, "MISSILES RAIN ON KYIV", 5, RED)
    draw_centered(cv, W // 2, 500, "RUSSIAN STRIKES KILL 25 AND DAMAGE", 2, INK)
    draw_centered(cv, W // 2, 520, "THE GERMAN EMBASSY; SIX DIE AT A", 2, INK)
    draw_centered(cv, W // 2, 540, "KHARKIV BUS STATION", 2, INK)
    cv.hline(60, 566, W - 120, INK, 2)

    # Row 2: three stories. Art 96 tall, headlines, then a 2-line body.
    cols = [
        (60, ["BUFFETT DIES AT 96", "THE WORLD'S GREATEST", "INVESTOR IS GONE"],
         "Berkshire chief Warren Buffett dies at 96.",
         portrait),
        (360, ["EPSTEIN FILES BILL", "PASSES THE SENATE"],
         "Senate votes unanimously; bill goes to Trump.",
         capitol),
        (660, ["HUANG GRILLED ON", "CHIPS FOR CHINA"],
         "Nvidia chief faces Senate over chips in China.",
         chip),
    ]
    for cx0, heads, body, art in cols:
        art(cv, cx0 + 100, 580, 110, 96)
        yy = 684
        for hd in heads:
            draw_centered(cv, cx0 + 150, yy, hd, 2, INK)
            yy += 22
        para(cv, cx0 + 8, yy + 4, body, 2, 284, INK)
    cv.vline(348, 580, 212, LIGHT_GREY, 2)
    cv.vline(648, 580, 212, LIGHT_GREY, 2)
    cv.hline(60, 800, W - 120, INK, 2)

    # Row 3: four briefs. Art 56 tall, headlines, then a 2-line body.
    briefs = [
        ("XI AND KIM VOW", "CLOSER TIES",
         "China, North Korea deepen ties.",
         flags),
        ("100+ FEARED DEAD", "OFF MAURITANIA",
         "Boat sinks; 100+ feared dead.",
         boat),
        ("FORD RECALLS", "704,000 CARS",
         "CO leak feared in car cabins.",
         car),
        ("GEMINI 4 GOES LIVE", "",
         "Gemini 4 live; Bad Bunny No. 1.",
         note),
    ]
    bw = 226
    for i, (h1, h2, body, art) in enumerate(briefs):
        bx = 60 + i * (bw + 8)
        art(cv, bx + 58, 812, 110, 56)
        yy = 876
        draw_centered(cv, bx + bw // 2, yy, h1, 2, INK)
        yy += 20
        if h2:
            draw_centered(cv, bx + bw // 2, yy, h2, 2, INK)
            yy += 20
        para(cv, bx + 4, yy + 2, body, 2, bw - 8, GREY)
        if i < 3:
            cv.vline(bx + bw + 4, 812, 132, LIGHT_GREY, 2)

    # Ticker + footer.
    cv.hline(60, 958, W - 120, INK, 2)
    draw_centered(cv, W // 2, 968, "ALSO: HOUTHI MISSILE DEBRIS WOUNDS 4 IN RIYADH - BOUGAINVILLE VOTE FAILS - UAE QUITS SUDAN QUAD", 1, GREY)
    draw_centered(cv, W // 2, 986, "3 DECEMBER 2026 - SUMMED UP IN ONE IMAGE", 2, RED)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out = Path(out_dir) / "entry.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    data = draw_page().to_png()
    out.write_bytes(data)
    print(f"wrote {out} ({len(data)} bytes, 1024x1024)", file=sys.stderr)
    if len(data) > 1048576:
        print("ERROR: image over 1 MiB", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
