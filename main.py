#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone - make.fun entry.

Renders one picture to /output/entry.png: a WhatsApp family-group chat
screenshot in which Dad accidentally sends a romantic message meant for
Mom into the whole family group, and everyone reacts.

Three concepts were weighed before this one was picked:
  A. Wrong-send in a family WhatsApp group (CHOSEN). The joke lands on
     the first look: a flirty line, then "Dad... this is the FAMILY
     group", then the kids pile on and Aunt Linda starts typing. The
     humour is the situation itself, and a chat screen is the most
     recognisable "captured, not composed" phone screenshot there is.
  B. Autocorrect fail texted to the boss. Funny, but the joke is one
     line that needs careful reading, so it lands slower than A.
  C. A pile of absurd 3am notifications on a lock screen. Eye-catching,
     but the humour is spread thin across many lines and there is no
     single punchline, so it reads slower than A.

Everything is drawn pixel by pixel with the Python standard library
only (struct + zlib for the PNG, a hand-written 5x7 bitmap font for
the text). No network, no randomness: the same input always gives
the same bytes out.
"""

import binascii
import os
import struct
import zlib

W, H = 720, 1024

# ---------------------------------------------------------------- palette
STATUS_BG = (5, 76, 68)        # dark teal status bar
HEADER_BG = (7, 94, 84)        # WhatsApp header green
HEADER_SUB = (191, 227, 220)   # pale subtitle text on the header
CHAT_BG = (236, 229, 221)      # WhatsApp chat beige
BUBBLE_IN = (255, 255, 255)    # incoming message bubble
BUBBLE_OUT = (220, 248, 198)   # outgoing message bubble
INK = (30, 30, 30)             # message text
TIME_GREY = (125, 125, 125)    # timestamps on white bubbles
TIME_OUT = (96, 138, 104)      # timestamps on green bubbles
TICK_BLUE = (83, 189, 235)     # read double-tick blue
NAME_DAD = (46, 125, 233)
NAME_MOM = (230, 126, 34)
NAME_EMMA = (30, 158, 106)
NAME_JAKE = (142, 68, 173)
CHIP_BG = (210, 225, 235)      # "Today" date chip
CHIP_INK = (70, 90, 105)
NOTICE_BG = (253, 243, 200)    # end-to-end encryption notice
NOTICE_INK = (96, 84, 42)
TYPING_GREY = (110, 110, 110)
INPUT_BG = (240, 242, 245)
MIC_GREEN = (0, 168, 132)
WHITE = (255, 255, 255)
RED_HEART = (219, 48, 48)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def fill_rect(x, y, w, h, c):
    x0 = max(x, 0)
    y0 = max(y, 0)
    x1 = min(x + w, W)
    y1 = min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        buf[i:i + len(row)] = row


def fill_circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def circle_outline(cx, cy, r, c, thick=1):
    for dy in range(-r - 1, r + 2):
        for dx in range(-r - 1, r + 2):
            d = (dx * dx + dy * dy) ** 0.5
            if abs(d - r) <= thick * 0.6:
                set_px(cx + dx, cy + dy, c)


def fill_round_rect(x, y, w, h, r, c):
    fill_rect(x + r, y, w - 2 * r, h, c)
    fill_rect(x, y + r, w, h - 2 * r, c)
    fill_circle(x + r, y + r, r, c)
    fill_circle(x + w - r - 1, y + r, r, c)
    fill_circle(x + r, y + h - r - 1, r, c)
    fill_circle(x + w - r - 1, y + h - r - 1, r, c)


def fill_triangle(x0, y0, x1, y1, x2, y2, c):
    pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
    (ax, ay), (bx, by), (cx, cy) = pts
    if ay == cy:
        return
    for y in range(ay, cy + 1):
        if y < by:
            t1 = (y - ay) / (by - ay) if by != ay else 0.0
            xa = ax + (bx - ax) * t1
        else:
            t1 = (y - by) / (cy - by) if cy != by else 0.0
            xa = bx + (cx - bx) * t1
        t2 = (y - ay) / (cy - ay)
        xb = ax + (cx - ax) * t2
        lo, hi = sorted((int(xa), int(xb)))
        fill_rect(lo, y, hi - lo + 1, 1, c)


def draw_line(x0, y0, x1, y1, c, thick=1):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    half = thick // 2
    while True:
        fill_rect(x - half, y - half, thick, thick, c)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def draw_arc(cx, cy, r, a0, a1, c, thick=1):
    import math
    a = a0
    while a <= a1:
        rad = math.radians(a)
        px = int(cx + r * math.cos(rad))
        py = int(cy + r * math.sin(rad))
        fill_rect(px - thick // 2, py - thick // 2, thick, thick, c)
        a += 2

# ------------------------------------------------- hand-written 5x7 font
# Each glyph is 7 rows of 5 characters: '#' is ink, '.' is empty.
# Written by hand, one glyph at a time; '\x01' is a small red heart.
FONT = {
    "A": ("..#..", ".#.#.", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".###."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", "##..."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".....", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    ":": (".....", ".....", ".##..", ".....", ".....", ".##..", "....."),
    ";": (".....", ".....", ".##..", ".....", ".....", ".##..", ".#..."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    "&": (".###.", "#...#", "#...#", ".#...", "#.#.#", "#..#.", ".##.#"),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "\\": ("#....", "#....", ".#...", "..#..", "...#.", "....#", "....#"),
    "|": ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "\x01": (".....", "##.##", "#####", "#####", ".###.", "..#..", "....."),
}


def draw_glyph(ch, x, y, scale, color):
    rows = FONT[ch]
    for r, row in enumerate(rows):
        for c, bit in enumerate(row):
            if bit == "#":
                fill_rect(x + c * scale, y + r * scale, scale, scale, color)


def char_w(ch, scale):
    if ch == "\x02":  # laughing face, drawn, not a glyph
        return 22
    return 6 * scale


def text_w(s, scale):
    total = sum(char_w(ch, scale) for ch in s)
    return max(total - scale, 0) if s else 0


def draw_laugh(cx, cy, r):
    """A small yellow laughing-with-tears face, drawn with pixels."""
    fill_circle(cx, cy, r, (255, 214, 64))
    fill_circle(cx - 4, cy - 2, 1, (70, 45, 0))
    fill_circle(cx + 4, cy - 2, 1, (70, 45, 0))
    fill_circle(cx, cy + 4, 3, (120, 60, 20))
    fill_circle(cx - r, cy + 1, 2, (80, 170, 255))
    fill_circle(cx + r, cy + 1, 2, (80, 170, 255))


def draw_text(x, y, s, scale, color):
    cx = x
    for ch in s:
        if ch == "\x02":
            draw_laugh(cx + 10, y + 7 * scale // 2, 9)
            cx += 22
        elif ch == "\x01":
            draw_glyph(ch, cx, y, scale, RED_HEART)
            cx += 6 * scale
        elif ch in FONT:
            draw_glyph(ch, cx, y, scale, color)
            cx += 6 * scale
        else:
            cx += 6 * scale
    return cx - x


def wrap(text, max_w, scale):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- png out


def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", binascii.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    data = (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)

# ------------------------------------------------------------- the screen


def status_bar():
    fill_rect(0, 0, W, 32, STATUS_BG)
    draw_text(24, 9, "21:47", 2, WHITE)
    # signal bars
    for i, h in enumerate((5, 8, 11, 14)):
        fill_rect(556 + i * 6, 26 - h, 4, h, WHITE)
    draw_text(586, 12, "5G", 1, WHITE)
    # wifi fan: three arcs + a dot
    draw_arc(618, 26, 6, 225, 315, WHITE, 2)
    draw_arc(618, 26, 10, 225, 315, WHITE, 2)
    draw_arc(618, 26, 14, 225, 315, WHITE, 2)
    fill_circle(618, 25, 2, WHITE)
    # battery, 78% full
    fill_rect(640, 10, 42, 12, WHITE)
    fill_rect(642, 12, 38, 8, STATUS_BG)
    fill_rect(642, 12, 29, 8, WHITE)
    fill_rect(683, 13, 3, 6, WHITE)


def header():
    fill_rect(0, 32, W, 68, HEADER_BG)
    # back chevron
    draw_line(18, 66, 30, 54, WHITE, 3)
    draw_line(18, 66, 30, 78, WHITE, 3)
    # group avatar: orange circle, two little people
    fill_circle(78, 66, 24, (255, 138, 61))
    fill_circle(70, 58, 6, WHITE)
    fill_round_rect(60, 66, 20, 12, 6, WHITE)
    fill_circle(88, 60, 5, (255, 220, 180))
    fill_round_rect(80, 68, 16, 10, 5, (255, 220, 180))
    # group name + heart, subtitle
    nx = draw_text(112, 46, "FAMILY GROUP", 2, WHITE)
    draw_glyph("\x01", 112 + nx + 6, 46, 2, RED_HEART)
    draw_text(112, 70, "Dad, Mom, Emma, Jake + 8 more", 1, HEADER_SUB)
    # video camera icon
    draw_line(600, 56, 626, 56, WHITE, 2)
    draw_line(600, 76, 626, 76, WHITE, 2)
    draw_line(600, 56, 600, 76, WHITE, 2)
    draw_line(626, 56, 626, 76, WHITE, 2)
    fill_triangle(630, 58, 630, 74, 642, 66, WHITE)
    # phone icon: a tilted handset (two earpieces joined by a bar)
    fill_circle(658, 58, 4, WHITE)
    fill_circle(672, 74, 4, WHITE)
    draw_line(658, 58, 672, 74, WHITE, 5)
    draw_line(654, 62, 668, 78, WHITE, 2)
    # overflow dots
    for dy in (56, 66, 76):
        fill_circle(700, dy, 3, WHITE)


def date_chip(y):
    text = "Today"
    w = text_w(text, 2) + 30
    x = (W - w) // 2
    fill_round_rect(x, y, w, 32, 16, CHIP_BG)
    draw_text(x + 15, y + 9, text, 2, CHIP_INK)
    return y + 32


def encryption_notice(y):
    w, h = 600, 46
    x = (W - w) // 2
    fill_round_rect(x, y, w, h, 8, NOTICE_BG)
    l1 = "Messages are end-to-end encrypted. No one outside"
    l2 = "of this chat, not even WhatsApp, can read them."
    draw_text(x + (w - text_w(l1, 1)) // 2, y + 8, l1, 1, NOTICE_INK)
    draw_text(x + (w - text_w(l2, 1)) // 2, y + 24, l2, 1, NOTICE_INK)
    return y + h


def bubble(y, name, name_color, text, time, outgoing=False):
    lines = wrap(text, 500, 2)
    inner = max(text_w(line, 2) for line in lines)
    if name:
        inner = max(inner, text_w(name, 2))
    last_w = text_w(lines[-1], 2) + 10 + text_w(time, 1)
    inner = max(inner, last_w)
    w = inner + 24
    name_h = 20 if name else 0
    h = 10 + name_h + len(lines) * 20 + 10
    x = W - 16 - w if outgoing else 16
    color = BUBBLE_OUT if outgoing else BUBBLE_IN
    # little tail at the top corner
    if outgoing:
        fill_triangle(x + w - 2, y + 8, x + w + 7, y + 16, x + w - 2, y + 26,
                      color)
    else:
        fill_triangle(x + 2, y + 8, x - 7, y + 16, x + 2, y + 26, color)
    fill_round_rect(x, y, w, h, 12, color)
    ty = y + 10
    if name:
        draw_text(x + 12, ty, name, 2, name_color)
        ty += name_h
    for line in lines:
        draw_text(x + 12, ty, line, 2, INK)
        ty += 20
    # timestamp tucked after the last line, plus blue ticks if outgoing
    tx = x + 12 + text_w(lines[-1], 2) + 10
    tcol = TIME_OUT if outgoing else TIME_GREY
    draw_text(tx, ty - 20 + 4, time, 1, tcol)
    if outgoing:
        cx = tx + text_w(time, 1) + 8
        cy = ty - 20 + 7
        draw_line(cx, cy + 2, cx + 3, cy + 5, TICK_BLUE, 2)
        draw_line(cx + 3, cy + 5, cx + 8, cy - 2, TICK_BLUE, 2)
        draw_line(cx + 5, cy + 2, cx + 8, cy + 5, TICK_BLUE, 2)
        draw_line(cx + 8, cy + 5, cx + 13, cy - 2, TICK_BLUE, 2)
    return y + h


def typing_indicator(y):
    text = "Aunt Linda is typing..."
    draw_text(24, y, text, 2, TYPING_GREY)
    bx = 24 + text_w(text, 2) + 10
    for i in range(3):
        fill_circle(bx + i * 12, y + 7, 3, TYPING_GREY)
    return y + 20


def input_bar():
    fill_rect(0, 936, W, 88, INPUT_BG)
    fill_round_rect(12, 948, 624, 60, 30, WHITE)
    # smiley icon
    circle_outline(42, 978, 11, (140, 140, 140), 2)
    fill_circle(38, 974, 1, (140, 140, 140))
    fill_circle(46, 974, 1, (140, 140, 140))
    draw_arc(42, 976, 6, 20, 160, (140, 140, 140), 2)
    draw_text(64, 970, "Message", 2, (150, 150, 150))
    # camera icon
    draw_line(566, 966, 600, 966, (140, 140, 140), 2)
    draw_line(566, 990, 600, 990, (140, 140, 140), 2)
    draw_line(566, 966, 566, 990, (140, 140, 140), 2)
    draw_line(600, 966, 600, 990, (140, 140, 140), 2)
    circle_outline(583, 978, 6, (140, 140, 140), 2)
    # green mic button
    fill_circle(676, 978, 26, MIC_GREEN)
    fill_round_rect(670, 962, 12, 20, 6, WHITE)
    draw_arc(676, 980, 9, 0, 180, WHITE, 2)
    draw_line(676, 989, 676, 996, WHITE, 2)
    draw_line(670, 996, 682, 996, WHITE, 2)


def main():
    fill_rect(0, 100, W, 836, CHAT_BG)
    status_bar()
    header()
    y = date_chip(112)
    y = encryption_notice(y + 12)
    y += 14
    y = bubble(y, "Dad", NAME_DAD,
               "Honey, wear the red dress tonight \x01", "21:41")
    y = bubble(y + 10, "Mom", NAME_MOM,
               "Dad... this is the FAMILY group.", "21:41")
    y = bubble(y + 10, "Emma", NAME_EMMA,
               "DAD NO \x02\x02\x02", "21:42")
    y = bubble(y + 10, "Jake", NAME_JAKE,
               "Screenshotted. This is going in the family album.",
               "21:42")
    y = bubble(y + 10, "Dad", NAME_DAD,
               "I meant to send that to your mother.", "21:43")
    y = bubble(y + 10, "Mom", NAME_MOM,
               "Too late. Your aunt already saw it.", "21:43")
    y = bubble(y + 10, None, None,
               "Dad I am begging you to stop typing", "21:44",
               outgoing=True)
    y = bubble(y + 10, "Dad", NAME_DAD,
               "Your mother is going to kill me.", "21:45")
    y = bubble(y + 10, "Mom", NAME_MOM,
               "I already told your aunt.", "21:45")
    typing_indicator(y + 16)
    input_bar()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png")
    os.chmod("/output/entry.png", 0o644)


if __name__ == "__main__":
    main()
