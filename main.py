#!/usr/bin/env python3
"""Draw one image summing up the world news of Saturday 28 November 2026.

Standard library only. The image is painted entirely in code onto an
RGB canvas: a navy header naming the day in huge type, a 2x3 grid of
six news panels (each with a flat icon drawn in code, a place tag, a
short factual headline and one sub-line), and an ALSO TODAY footer
with four more stories. The result is a deterministic 1024x1024 PNG
written to /output/entry.png (and a local entry.png beside this file).

Text uses bitmap glyphs of DejaVu Sans Bold embedded in fontdata.py
(rasterized once at build time from the system font); main.py only
decodes and blits them, so it runs with nothing installed.
"""

import base64
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fontdata

W, H = 1024, 1024

# ---- palette ------------------------------------------------------------
NAVY = (10, 34, 64)        # header and footer bands
GOLD = (245, 179, 1)       # date and accents
PAGE = (232, 238, 244)     # page background between panels
WHITE = (255, 255, 255)
INK = (16, 32, 52)         # headlines
SUB = (74, 88, 104)        # sub-lines
BORDER = (205, 214, 224)   # panel outline


class Canvas:
    """A plain RGB canvas backed by one bytearray."""

    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(colour * (w * h))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def outline_rect(self, x, y, w, h, colour):
        self.fill_rect(x, y, w, 1, colour)
        self.fill_rect(x, y + h - 1, w, 1, colour)
        self.fill_rect(x, y, 1, h, colour)
        self.fill_rect(x + w - 1, y, 1, h, colour)

    def fill_circle(self, cx, cy, r, colour):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, colour)

    def fill_polygon(self, points, colour):
        """Scanline fill for a simple polygon given as [(x, y), ...]."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if y1 == y2:
                    continue
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]), 1, colour)

    def thick_line(self, x1, y1, x2, y2, width, colour):
        """A thick straight line, drawn as a filled strip of circles."""
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        r = width // 2
        for s in range(steps + 1):
            x = x1 + (x2 - x1) * s // steps
            y = y1 + (y2 - y1) * s // steps
            self.fill_circle(x, y, r, colour)


# ---- fonts ---------------------------------------------------------------
# fontdata holds, per size, one dict: char -> advance, bitmap size,
# top/left bearing and a base64 1-bit bitmap. Decoded lazily, once.
_DECODED = {}


def _font(name):
    if name in _DECODED:
        return _DECODED[name]
    raw = getattr(fontdata, name)
    out = {}
    for ch, g in raw.items():
        bits = base64.b64decode(g["d"])
        out[ch] = (g["a"], g["w"], g["h"], g["t"], g["l"], bits)
    _DECODED[name] = out
    return out


def text_width(font_name, text):
    font = _font(font_name)
    return sum(font[ch][0] for ch in text if ch in font)


def draw_text(cv, font_name, x, y, text, colour):
    """Draw text; y is the top of the ascender line. Returns width drawn."""
    font = _font(font_name)
    cx = x
    for ch in text:
        g = font.get(ch)
        if g is None:
            continue
        adv, w, h, top, left, bits = g
        if w and h:
            stride = (w + 7) // 8
            for gy in range(h):
                row = bits[gy * stride:(gy + 1) * stride]
                for gx in range(w):
                    if row[gx // 8] & (0x80 >> (gx % 8)):
                        cv.set(cx + left + gx, y + top + gy, colour)
        cx += adv
    return cx - x


def draw_text_centred(cv, font_name, cx, y, text, colour):
    return draw_text(cv, font_name, cx - text_width(font_name, text) // 2,
                     y, text, colour)


def wrap_text(font_name, text, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(font_name, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- PNG writer (stdlib only, deterministic) ------------------------------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---- flat icons (drawn in code inside a 76x76 tile) -----------------------
def _star(cv, cx, cy, r_out, r_in, points, colour):
    import math
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.pi * i / points - math.pi / 2
        pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
    cv.fill_polygon(pts, colour)


def icon_blast(cv, x, y, colour):
    # Explosion burst: orange star with a yellow core, over dark debris.
    _star(cv, x + 38, y + 36, 36, 16, 10, (230, 126, 34))
    _star(cv, x + 38, y + 36, 20, 9, 8, (241, 196, 15))
    cv.fill_circle(x + 38, y + 36, 7, (255, 255, 255))
    cv.fill_rect(x + 10, y + 66, 56, 4, (90, 90, 90))


def icon_drone(cv, x, y, colour):
    # Quadcopter drone: body, four arms, four rotor discs.
    cv.fill_rect(x + 24, y + 32, 28, 12, colour)
    cv.fill_circle(x + 38, y + 38, 4, (255, 255, 255))
    for (rx, ry) in [(14, 20), (62, 20), (14, 56), (62, 56)]:
        cv.thick_line(x + 38, y + 38, x + rx, y + ry, 3, colour)
        cv.fill_circle(x + rx, y + ry, 9, (120, 130, 140))
        cv.fill_circle(x + rx, y + ry, 4, (60, 70, 80))
    cv.fill_rect(x + 34, y + 44, 8, 6, (192, 57, 43))


def icon_missile(cv, x, y, colour):
    # Missile climbing diagonally, met by a gold intercept burst.
    cv.thick_line(x + 14, y + 62, x + 48, y + 28, 10, colour)
    cv.fill_polygon([(x + 48, y + 28), (x + 66, y + 10),
                     (x + 56, y + 34)], colour)
    cv.fill_polygon([(x + 14, y + 62), (x + 6, y + 70),
                     (x + 20, y + 70)], (230, 126, 34))
    _star(cv, x + 60, y + 16, 12, 5, 8, GOLD)


def icon_medical(cv, x, y, colour):
    # Red aid square with a white cross (clinic / MSF).
    cv.fill_rect(x + 8, y + 8, 60, 60, (192, 57, 43))
    cv.fill_rect(x + 32, y + 16, 12, 44, WHITE)
    cv.fill_rect(x + 16, y + 32, 44, 12, WHITE)


def icon_ballot(cv, x, y, colour):
    # Ballot box with a gold check mark above it.
    cv.fill_rect(x + 12, y + 34, 52, 34, colour)
    cv.fill_rect(x + 8, y + 28, 60, 8, (40, 90, 40))
    cv.fill_rect(x + 30, y + 30, 16, 3, (20, 20, 20))
    cv.thick_line(x + 22, y + 18, x + 32, y + 28, 6, GOLD)
    cv.thick_line(x + 32, y + 28, x + 56, y + 4, 6, GOLD)


def icon_scales(cv, x, y, colour):
    # Scales of justice: post, beam, two pans, base.
    cv.fill_rect(x + 36, y + 10, 4, 52, colour)
    cv.fill_rect(x + 10, y + 12, 56, 4, colour)
    cv.fill_circle(x + 38, y + 10, 5, colour)
    for px in (16, 60):
        cv.thick_line(x + px, y + 16, x + px - 6, y + 38, 2, colour)
        cv.thick_line(x + px, y + 16, x + px + 6, y + 38, 2, colour)
        cv.fill_polygon([(x + px - 12, y + 38), (x + px + 12, y + 38),
                         (x + px, y + 50)], colour)
    cv.fill_rect(x + 22, y + 62, 32, 5, colour)


# ---- content: Saturday 28 November 2026 ----------------------------------
# Six main panels, in reading order. Headlines stay short and factual;
# sub-lines add the reported detail. No hype, no speculation.
PANELS = [
    ("AFGHANISTAN", (192, 57, 43), icon_blast,
     "Blast at depot kills 7 pupils",
     "Nearly 100 hurt beside a school in Asadabad, Kunar"),
    ("UKRAINE WAR", (31, 97, 141), icon_drone,
     "Russia says it downed 1,246 drones",
     "Kyiv offers a Black Sea ceasefire for food exports"),
    ("SAUDI ARABIA", (17, 120, 100), icon_missile,
     "Saudi defences stop Houthi missile",
     "Third weapon aimed at Riyadh in 72 hours"),
    ("GAZA", (146, 43, 33), icon_medical,
     "Strike kills two MSF staff in Gaza",
     "17 MSF staff now killed in Gaza, the charity says"),
    ("AUSTRALIA", (125, 102, 8), icon_ballot,
     "Conservatives sweep Victoria election",
     "Jess Wilson set to be the first elected female premier"),
    ("KENYA", (91, 44, 111), icon_scales,
     "Cult leader guilty over 123 deaths",
     "Followers fasted to death in Shakahola forest"),
]

# Footer stories: two columns, two stories each.
FOOTER_LEFT = [
    "TAIWAN votes in local polls and a nuclear referendum",
    "GERMANY passes a record \u20ac556bn budget for 2027",
]
FOOTER_RIGHT = [
    "UGANDA begins Africa's first mRNA Ebola vaccine trial",
    "US disables the ship Pacific Archer in the Gulf of Oman",
]


def _tint(colour):
    """A pale tint of an accent colour for the icon tile."""
    return tuple(235 + (c - 235) // 8 for c in colour)


def draw_panel(cv, px, py, tag, accent, icon_fn, headline, sub):
    pw, ph = 490, 222
    cv.fill_rect(px, py, pw, ph, WHITE)
    cv.outline_rect(px, py, pw, ph, BORDER)
    cv.fill_rect(px, py, pw, 8, accent)
    # Icon tile, top left.
    cv.fill_rect(px + 16, py + 16, 76, 76, _tint(accent))
    icon_fn(cv, px + 16, py + 16, accent)
    # Place tag, vertically centred against the tile.
    draw_text(cv, "S24", px + 108, py + 44, tag, accent)
    # Headline across the full panel width, up to two lines.
    lines = wrap_text("S34", headline, pw - 32)[:2]
    hy = py + 100
    for line in lines:
        draw_text(cv, "S34", px + 16, hy, line, INK)
        hy += 36
    # Sub-line across the full panel width, up to two lines.
    sub_lines = wrap_text("S24", sub, pw - 32)[:2]
    sy = py + 170
    for line in sub_lines:
        draw_text(cv, "S24", px + 16, sy, line, SUB)
        sy += 26


def draw_footer_column(cv, x, stories):
    y = 912
    for story in stories:
        for line in wrap_text("S20", story, 484):
            draw_text(cv, "S20", x, y, line, WHITE)
            y += 25
        y += 2  # small gap between the two stories


def build():
    cv = Canvas(W, H, PAGE)

    # ---- header: the day, named huge ------------------------------------
    cv.fill_rect(0, 0, W, 150, NAVY)
    draw_text_centred(cv, "S48", W // 2, 14, "THE WORLD IN ONE DAY", WHITE)
    draw_text_centred(cv, "S54", W // 2, 72, "SATURDAY 28 NOVEMBER 2026", GOLD)
    cv.fill_rect(0, 150, W, 4, GOLD)

    # ---- grid: 2 columns x 3 rows of panels ------------------------------
    for i, (tag, accent, icon_fn, headline, sub) in enumerate(PANELS):
        col, row = i % 2, i // 2
        px = 16 + col * (490 + 12)
        py = 166 + row * (222 + 12)
        draw_panel(cv, px, py, tag, accent, icon_fn, headline, sub)

    # ---- footer: four more stories ---------------------------------------
    cv.fill_rect(0, 870, W, H - 870, NAVY)
    draw_text(cv, "S24", 16, 882, "ALSO TODAY", GOLD)
    draw_footer_column(cv, 16, FOOTER_LEFT)
    draw_footer_column(cv, 524, FOOTER_RIGHT)
    return cv


# The picture is written twice on purpose: once to the harness output
# directory (MAKEFUN_OUTPUT_DIR, default /output) because that is where
# the competition reads the entry from, and once to entry.png beside this
# script so the image can be previewed and verified locally without the
# harness. Both files get the exact same bytes, so the two runs the
# grader performs still produce identical output.
def main():
    cv = build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(cv, os.path.join(out_dir, "entry.png"))
    here = os.path.dirname(os.path.abspath(__file__))
    write_png(cv, os.path.join(here, "entry.png"))


if __name__ == "__main__":
    main()
