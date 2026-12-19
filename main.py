#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame close-up gag, drawn deterministically with the standard
library only (no Pillow in the grader): a huge orange tabby caught
sitting on a keyboard, one paw still planted on ENTER, the other
raised in denial, wide innocent eyes glancing at the glowing screen
where it has just typed a gibberish resignation to the boss.
Writes a 1024x1024 PNG to /output/entry.png (gate: PNG/JPEG,
<= 1 MiB, <= 1024x1024).
"""

import math
import os
import struct
import zlib

W = H = 1024

# Palette: dark room, glowing screen, warm orange cat (thumbnail pop).
BG = (18, 38, 58)
SPOT = (34, 74, 99)
DESK = (24, 28, 40)
BEZEL = (10, 16, 24)
SCREEN = (196, 243, 255)
SCREEN_BAR = (64, 164, 196)
INK = (16, 42, 66)
RED = (224, 52, 64)
CAT = (245, 154, 60)
CAT_DARK = (201, 106, 30)
CREAM = (255, 236, 205)
PINK = (255, 140, 160)
OUTLINE = (46, 28, 16)
KEY = (232, 238, 246)
KEY_DARK = (150, 164, 182)
BOARD = (32, 40, 56)
WHITE = (255, 255, 255)
BLACK = (20, 16, 14)


class Canvas:
    def __init__(self, w, h, colour):
        self.w, self.h = w, h
        self.px = bytearray(bytes(colour) * (w * h))

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, colour)

    def rounded_rect(self, x0, y0, x1, y1, r, colour):
        for y in range(int(y0), int(y1) + 1):
            dy = 0
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            inset = 0
            if dy:
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self.span(y, x0 + inset, x1 - inset, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], colour)

    def thick_line(self, x1, y1, x2, y2, width, colour):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, colour)

    def outlined_ellipse(self, cx, cy, rx, ry, colour, outline=OUTLINE, ow=10):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, colour)


# Tiny 5x7 bitmap font (rows of 5 bits) for screen gibberish + labels.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17), "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    ";": (0, 12, 12, 0, 12, 4, 8), ":": (0, 12, 12, 0, 12, 12, 0),
    "!": (4, 4, 4, 4, 4, 0, 4), "?": (14, 17, 1, 2, 4, 0, 4),
    ".": (0, 0, 0, 0, 0, 12, 12), ",": (0, 0, 0, 0, 12, 4, 8),
    "'": (4, 4, 8, 0, 0, 0, 0), "-": (0, 0, 0, 31, 0, 0, 0),
    "[": (14, 8, 8, 8, 8, 8, 14), "]": (14, 2, 2, 2, 2, 2, 14),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def draw_text(c, x, y, text, scale, colour):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT["?"])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (16 >> col):
                    c.rect(cx + col * scale, y + row * scale,
                           cx + (col + 1) * scale - 1,
                           y + (row + 1) * scale - 1, colour)
        cx += 6 * scale
    return cx


def draw_monitor(c):
    # Glowing monitor, top right, behind the cat.
    c.rounded_rect(512, 52, 992, 512, 26, BEZEL)
    c.rounded_rect(534, 74, 970, 490, 16, SCREEN)
    c.rounded_rect(534, 74, 970, 128, 16, SCREEN_BAR)
    c.rect(534, 112, 970, 128, SCREEN_BAR)
    for i, col in enumerate((RED, (255, 196, 64), (80, 200, 120))):
        c.circle(566 + i * 42, 101, 13, col)
    draw_text(c, 700, 84, "MAIL", 5, WHITE)
    # The crime, in big readable type, clear of the cat's head/ear.
    draw_text(c, 692, 146, "TO: BOSS", 5, INK)
    draw_text(c, 676, 202, "I QUIT!!", 6, RED)
    draw_text(c, 668, 290, "ASDFGHJKL;", 5, INK)
    draw_text(c, 668, 342, "QWERTYUIOP", 5, INK)
    draw_text(c, 668, 394, "ZXCVBNM,,,", 5, INK)
    # Blinking cursor block after the gibberish.
    c.rect(938, 394, 960, 430, INK)
    # Stand.
    c.rect(716, 512, 788, 566, BEZEL)
    c.rounded_rect(640, 560, 864, 590, 12, BEZEL)


def draw_keyboard(c):
    # Foreground keyboard the cat is sitting on.
    c.rounded_rect(36, 788, 988, 992, 30, BOARD)
    rows = [
        "1234567890",
        "QWERTYUIOP",
        "ASDFGHJKL;",
        "ZXCVBNM,,.",
    ]
    for r, row in enumerate(rows):
        y = 812 + r * 44
        x = 64 + r * 18
        for ch in row:
            c.rounded_rect(x, y, x + 66, y + 36, 8, KEY)
            draw_text(c, x + 20, y + 8, ch, 3, INK)
            x += 76
    # Big red ENTER key under the guilty paw, label clear of the paw.
    c.rounded_rect(700, 884, 972, 976, 12, RED)
    draw_text(c, 706, 916, "ENTER", 3, WHITE)
    # Spacebar.
    c.rounded_rect(300, 944, 660, 978, 10, KEY_DARK)


def draw_cat(c):
    # Tail curling out left, striped tip.
    c.thick_line(210, 790, 96, 700, 64, OUTLINE)
    c.thick_line(210, 790, 96, 700, 46, CAT)
    c.thick_line(150, 742, 118, 716, 50, CAT_DARK)
    c.thick_line(118, 716, 96, 700, 46, CREAM)

    # Body (sitting, mostly behind the keyboard).
    c.outlined_ellipse(392, 742, 292, 238, CAT, ow=12)
    c.ellipse(392, 800, 168, 150, CREAM)  # belly

    # Raised left paw: the universal "wasn't me".
    c.thick_line(196, 690, 118, 540, 104, OUTLINE)
    c.thick_line(196, 690, 118, 540, 82, CAT)
    c.outlined_ellipse(112, 506, 66, 78, CAT, ow=10)
    for dx, dy in ((-38, -34), (0, -48), (38, -34)):
        c.ellipse(112 + dx, 506 + dy, 15, 20, PINK)  # toe beans
    c.ellipse(112, 528, 28, 24, PINK)  # main pad

    # Ears: left up, right flattened sideways (caught!).
    c.polygon([(168, 300), (196, 92), (356, 196)], OUTLINE)
    c.polygon([(186, 288), (210, 124), (336, 202)], CAT)
    c.polygon([(216, 262), (226, 168), (302, 210)], PINK)
    c.polygon([(520, 196), (706, 150), (600, 330)], OUTLINE)
    c.polygon([(524, 212), (672, 172), (592, 312)], CAT)
    c.polygon([(548, 222), (628, 196), (580, 282)], PINK)

    # Huge head: the face carries the gag.
    c.outlined_ellipse(392, 428, 262, 240, CAT, ow=12)
    # Forehead tabby stripes.
    for dx in (-92, -34, 34, 92):
        c.thick_line(392 + dx, 206, 392 + dx, 262, 22, CAT_DARK)
    c.thick_line(150, 420, 214, 436, 20, CAT_DARK)
    c.thick_line(634, 420, 570, 436, 20, CAT_DARK)

    # Cream muzzle.
    c.ellipse(392, 548, 150, 104, CREAM)

    # Raised innocent eyebrows.
    c.thick_line(226, 318, 316, 292, 18, OUTLINE)
    c.thick_line(468, 292, 558, 318, 18, OUTLINE)

    # Wide eyes, pupils glancing right at the screen (guilty glance).
    for ex in (282, 502):
        c.outlined_ellipse(ex, 410, 74, 88, WHITE, ow=9)
        c.ellipse(ex + 30, 392, 34, 48, BLACK)      # pupil, up-right
        c.circle(ex + 18, 372, 13, WHITE)            # highlight
        c.circle(ex + 44, 424, 7, WHITE)

    # Pink nose + tiny shocked "o" mouth.
    c.polygon([(356, 516), (428, 516), (392, 556)], PINK)
    c.thick_line(392, 556, 392, 578, 8, OUTLINE)
    c.outlined_ellipse(392, 606, 26, 32, (120, 40, 48), ow=7)
    c.ellipse(392, 620, 14, 12, PINK)

    # Whiskers.
    for dy, tilt in ((-18, -26), (8, 0), (34, 26)):
        c.thick_line(268, 540 + dy, 96, 540 + dy + tilt, 7, WHITE)
        c.thick_line(516, 540 + dy, 688, 540 + dy + tilt, 7, WHITE)

    # Blush of innocence.
    c.ellipse(196, 530, 44, 26, (255, 170, 150))
    c.ellipse(588, 530, 44, 26, (255, 170, 150))


def draw_guilty_paw(c):
    # Right arm reaching down onto ENTER (drawn over the keyboard).
    c.thick_line(596, 700, 848, 896, 116, OUTLINE)
    c.thick_line(596, 700, 848, 896, 92, CAT)
    c.thick_line(716, 798, 752, 838, 96, CAT_DARK)  # arm stripe
    c.outlined_ellipse(890, 928, 80, 58, CAT, ow=11)
    for dx in (-48, -16, 16, 48):  # toes pressing keys
        c.outlined_ellipse(890 + dx, 966, 22, 26, CAT, ow=7)
        c.ellipse(890 + dx, 974, 9, 11, PINK)
    # Impact starburst where paw meets ENTER.
    for ang in (200, 240, 280, 320, 350):
        rad = math.radians(ang)
        c.thick_line(890 + 84 * math.cos(rad), 912 + 62 * math.sin(rad),
                     890 + 124 * math.cos(rad), 912 + 94 * math.sin(rad),
                     12, (255, 210, 64))


def draw_bubble(c):
    # Small denial bubble: "ME?!"
    c.outlined_ellipse(150, 150, 118, 82, WHITE, ow=9)
    c.polygon([(216, 208), (282, 268), (168, 222)], WHITE)
    c.thick_line(216, 208, 282, 268, 9, OUTLINE)
    c.thick_line(282, 268, 168, 222, 9, OUTLINE)
    draw_text(c, 66, 118, "ME?!", 9, INK)


def render():
    c = Canvas(W, H, BG)
    c.ellipse(500, 470, 560, 500, SPOT)          # spotlight
    c.rect(0, 872, W - 1, H - 1, DESK)           # desk
    draw_monitor(c)
    draw_cat(c)
    draw_keyboard(c)                              # keyboard in front of body
    draw_guilty_paw(c)                            # paw planted on ENTER
    draw_bubble(c)
    return c


def png_bytes(c):
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)  # filter: none
        raw += c.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main() -> None:
    data = png_bytes(render())
    # Validate our own gate before writing: PNG, <=1 MiB, <=1024x1024.
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    width, height = struct.unpack(">II", data[16:24])
    assert width <= 1024 and height <= 1024, f"too large: {width}x{height}"
    assert len(data) <= 1_048_576, f"over 1 MiB: {len(data)} bytes"
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(data)
    print(f"wrote /output/entry.png ({width}x{height}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
