#!/usr/bin/env python3
"""One poster that sums up Saturday 28 November 2026 in a single picture.

The poster is painted from scratch by this file alone, using nothing
but the Python standard library. A dark blue masthead carries the date
in oversized gold letters, six story cards fill a two-by-three grid
below it, and a dark footer lists four further stories under the
heading ALSO TODAY. Every picture element — the flat pictograms, the
rules, the lettering — is drawn by hand in code: there are no photos,
no downloaded assets and no network calls while the program runs.

Letter shapes come from fontdata.py, which stores the glyphs of DejaVu
Sans Bold as tiny one-bit bitmaps; this file only unpacks those bitmaps
and stamps them onto the page. Because the layout is fixed and every
step is deterministic, running the program twice yields two identical
PNG files.
"""

import base64
import math
import os
import struct
import sys
import zlib

# fontdata lives next to this script, so make sure the script's own
# folder is on the import path no matter where the program is launched.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fontdata

PAGE_W, PAGE_H = 1024, 1024

# Colours used across the poster.
DEEP_BLUE = (10, 34, 64)      # masthead and footer bands
MUSTARD = (245, 179, 1)       # date line and small accents
PAPER = (232, 238, 244)       # the pale ground the cards sit on
SNOW = (255, 255, 255)        # card faces
HEADLINE_INK = (16, 32, 52)   # story headlines
DECK_GREY = (74, 88, 104)     # the smaller detail lines
HAIRLINE = (205, 214, 224)    # thin card outline


class Sheet:
    """An RGB picture held as one long byte string of pixels."""

    def __init__(self, width, height, ground):
        self.w = width
        self.h = height
        self.buf = bytearray(ground * (width * height))

    def put(self, x, y, rgb):
        """Colour a single pixel, ignoring anything off the page."""
        if 0 <= x < self.w and 0 <= y < self.h:
            at = (y * self.w + x) * 3
            self.buf[at:at + 3] = bytes(rgb)

    def block(self, x, y, w, h, rgb):
        """Fill a solid rectangle, clipped to the edges of the page."""
        left = max(0, x)
        top = max(0, y)
        right = min(self.w, x + w)
        bottom = min(self.h, y + h)
        if right <= left or bottom <= top:
            return
        run = bytes(rgb) * (right - left)
        for yy in range(top, bottom):
            at = (yy * self.w + left) * 3
            self.buf[at:at + len(run)] = run

    def border(self, x, y, w, h, rgb):
        """Draw a one-pixel outline around a rectangle."""
        self.block(x, y, w, 1, rgb)
        self.block(x, y + h - 1, w, 1, rgb)
        self.block(x, y, 1, h, rgb)
        self.block(x + w - 1, y, 1, h, rgb)

    def disk(self, cx, cy, r, rgb):
        """Fill a solid circle by stacking horizontal runs."""
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.block(cx - half, cy + dy, 2 * half + 1, 1, rgb)

    def shape(self, corners, rgb):
        """Fill a simple polygon with a scanline sweep."""
        if len(corners) < 3:
            return
        heights = [p[1] for p in corners]
        top = max(0, min(heights))
        bottom = min(self.h, max(heights) + 1)
        for y in range(top, bottom):
            cuts = []
            total = len(corners)
            for i in range(total):
                x1, y1 = corners[i]
                x2, y2 = corners[(i + 1) % total]
                if y1 == y2:
                    continue
                if (y1 <= y < y2) or (y2 <= y < y1):
                    cuts.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            cuts.sort()
            for j in range(0, len(cuts) - 1, 2):
                start = int(cuts[j])
                stop = int(cuts[j + 1])
                self.block(start, y, stop - start, 1, rgb)

    def stroke(self, x1, y1, x2, y2, thick, rgb):
        """Draw a thick straight segment as a trail of discs."""
        span = max(abs(x2 - x1), abs(y2 - y1), 1)
        radius = thick // 2
        for step in range(span + 1):
            x = x1 + (x2 - x1) * step // span
            y = y1 + (y2 - y1) * step // span
            self.disk(x, y, radius, rgb)


# --- lettering ------------------------------------------------------------
# Each face in fontdata is a mapping from a character to its advance,
# bitmap size, bearings and a base64 one-bit bitmap. Faces are decoded
# once and kept in this cache.
_faces = {}


def face(name):
    if name not in _faces:
        table = getattr(fontdata, name)
        ready = {}
        for ch, g in table.items():
            ready[ch] = (g["a"], g["w"], g["h"], g["t"], g["l"],
                         base64.b64decode(g["d"]))
        _faces[name] = ready
    return _faces[name]


def measure(name, text):
    """How wide a string is in a face, counting advances only."""
    glyphs = face(name)
    return sum(glyphs[ch][0] for ch in text if ch in glyphs)


def stamp(sheet, name, x, y, text, rgb):
    """Stamp a string; y is the top of the ascender. Returns its width."""
    glyphs = face(name)
    pen = x
    for ch in text:
        g = glyphs.get(ch)
        if g is None:
            continue
        advance, gw, gh, top, left, bits = g
        if gw and gh:
            stride = (gw + 7) // 8
            for row in range(gh):
                chunk = bits[row * stride:(row + 1) * stride]
                for col in range(gw):
                    if chunk[col // 8] & (0x80 >> (col % 8)):
                        sheet.put(pen + left + col, y + top + row, rgb)
        pen += advance
    return pen - x


def stamp_middle(sheet, name, centre, y, text, rgb):
    """Stamp a string centred on a horizontal position."""
    return stamp(sheet, name, centre - measure(name, text) // 2,
                 y, text, rgb)


def fold_lines(name, text, limit):
    """Split a string into lines that fit a width, word by word."""
    lines = []
    current = ""
    for word in text.split(" "):
        attempt = word if not current else current + " " + word
        if measure(name, attempt) <= limit or not current:
            current = attempt
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# --- PNG output -----------------------------------------------------------
def _pack_chunk(tag, payload):
    size = struct.pack(">I", len(payload))
    crc = struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
    return size + tag + payload + crc


def png_bytes(sheet):
    """Encode the sheet as a deterministic PNG byte string."""
    raw = bytearray()
    for y in range(sheet.h):
        raw.append(0)  # no filter on any scanline
        raw += sheet.buf[y * sheet.w * 3:(y + 1) * sheet.w * 3]
    header = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    out = b"\x89PNG\r\n\x1a\n"
    out += _pack_chunk(b"IHDR", header)
    out += _pack_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    out += _pack_chunk(b"IEND", b"")
    return out


def save_png(sheet, path):
    data = png_bytes(sheet)
    with open(path, "wb") as handle:
        handle.write(data)
    return len(data)


# --- pictograms -----------------------------------------------------------
def star_points(cx, cy, outer, inner, count):
    """Vertices of a star, alternating outer and inner radius."""
    points = []
    for i in range(count * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.pi * i / count - math.pi / 2
        points.append((int(cx + radius * math.cos(angle)),
                       int(cy + radius * math.sin(angle))))
    return points


def paint_burst(sheet, x, y, hue):
    """An explosion: an orange burst, a yellow core, a white flash."""
    sheet.shape(star_points(x + 38, y + 36, 36, 16, 10), (230, 126, 34))
    sheet.shape(star_points(x + 38, y + 36, 20, 9, 8), (241, 196, 15))
    sheet.disk(x + 38, y + 36, 7, SNOW)
    sheet.block(x + 10, y + 66, 56, 4, (90, 90, 90))


def paint_quadcopter(sheet, x, y, hue):
    """A four-rotor drone seen from the side."""
    sheet.block(x + 24, y + 32, 28, 12, hue)
    sheet.disk(x + 38, y + 38, 4, SNOW)
    for rx, ry in [(14, 20), (62, 20), (14, 56), (62, 56)]:
        sheet.stroke(x + 38, y + 38, x + rx, y + ry, 3, hue)
        sheet.disk(x + rx, y + ry, 9, (120, 130, 140))
        sheet.disk(x + rx, y + ry, 4, (60, 70, 80))
    sheet.block(x + 34, y + 44, 8, 6, (192, 57, 43))


def paint_intercept(sheet, x, y, hue):
    """A missile climbing away, caught by a gold burst."""
    sheet.stroke(x + 14, y + 62, x + 48, y + 28, 10, hue)
    sheet.shape([(x + 48, y + 28), (x + 66, y + 10),
                 (x + 56, y + 34)], hue)
    sheet.shape([(x + 14, y + 62), (x + 6, y + 70),
                 (x + 20, y + 70)], (230, 126, 34))
    sheet.shape(star_points(x + 60, y + 16, 12, 5, 8), MUSTARD)


def paint_clinic(sheet, x, y, hue):
    """A red aid square carrying a white cross."""
    sheet.block(x + 8, y + 8, 60, 60, (192, 57, 43))
    sheet.block(x + 32, y + 16, 12, 44, SNOW)
    sheet.block(x + 16, y + 32, 44, 12, SNOW)


def paint_ballot(sheet, x, y, hue):
    """A ballot box with a gold tick above it."""
    sheet.block(x + 12, y + 34, 52, 34, hue)
    sheet.block(x + 8, y + 28, 60, 8, (40, 90, 40))
    sheet.block(x + 30, y + 30, 16, 3, (20, 20, 20))
    sheet.stroke(x + 22, y + 18, x + 32, y + 28, 6, MUSTARD)
    sheet.stroke(x + 32, y + 28, x + 56, y + 4, 6, MUSTARD)


def paint_balance(sheet, x, y, hue):
    """Scales of justice: post, beam, two hanging pans, base."""
    sheet.block(x + 36, y + 10, 4, 52, hue)
    sheet.block(x + 10, y + 12, 56, 4, hue)
    sheet.disk(x + 38, y + 10, 5, hue)
    for pan in (16, 60):
        sheet.stroke(x + pan, y + 16, x + pan - 6, y + 38, 2, hue)
        sheet.stroke(x + pan, y + 16, x + pan + 6, y + 38, 2, hue)
        sheet.shape([(x + pan - 12, y + 38), (x + pan + 12, y + 38),
                     (x + pan, y + 50)], hue)
    sheet.block(x + 22, y + 62, 32, 5, hue)


# --- the day's stories ----------------------------------------------------
# Six cards in reading order. Headlines are short and factual; the second
# line under each adds the detail that was reported. Nothing here is
# hyped up or guessed at.
STORIES = [
    {"place": "AFGHANISTAN", "hue": (192, 57, 43), "art": paint_burst,
     "head": "Blast at depot kills 7 pupils",
     "deck": "Nearly 100 hurt beside a school in Asadabad, Kunar"},
    {"place": "UKRAINE WAR", "hue": (31, 97, 141), "art": paint_quadcopter,
     "head": "Russia says it downed 1,246 drones",
     "deck": "Kyiv offers a Black Sea ceasefire for food exports"},
    {"place": "SAUDI ARABIA", "hue": (17, 120, 100), "art": paint_intercept,
     "head": "Saudi defences stop Houthi missile",
     "deck": "Third weapon aimed at Riyadh in 72 hours"},
    {"place": "GAZA", "hue": (146, 43, 33), "art": paint_clinic,
     "head": "Strike kills two MSF staff in Gaza",
     "deck": "17 MSF staff now killed in Gaza, the charity says"},
    {"place": "AUSTRALIA", "hue": (125, 102, 8), "art": paint_ballot,
     "head": "Conservatives sweep Victoria election",
     "deck": "Jess Wilson set to be the first elected female premier"},
    {"place": "KENYA", "hue": (91, 44, 111), "art": paint_balance,
     "head": "Cult leader guilty over 123 deaths",
     "deck": "Followers fasted to death in Shakahola forest"},
]

# The footer carries four more stories, two per column.
ALSO_LEFT = [
    "TAIWAN votes in local polls and a nuclear referendum",
    "GERMANY passes a record \u20ac556bn budget for 2027",
]
ALSO_RIGHT = [
    "UGANDA begins Africa's first mRNA Ebola vaccine trial",
    "US disables the ship Pacific Archer in the Gulf of Oman",
]


def pale(hue):
    """A washed-out version of an accent colour for the icon tile."""
    return tuple(235 + (c - 235) // 8 for c in hue)


def paint_card(sheet, left, top, story):
    """One story card: accent bar, pictogram tile, tag, headline, deck."""
    card_w, card_h = 490, 222
    hue = story["hue"]
    sheet.block(left, top, card_w, card_h, SNOW)
    sheet.border(left, top, card_w, card_h, HAIRLINE)
    sheet.block(left, top, card_w, 8, hue)
    sheet.block(left + 16, top + 16, 76, 76, pale(hue))
    story["art"](sheet, left + 16, top + 16, hue)
    stamp(sheet, "S24", left + 108, top + 44, story["place"], hue)
    line_y = top + 100
    for line in fold_lines("S34", story["head"], card_w - 32)[:2]:
        stamp(sheet, "S34", left + 16, line_y, line, HEADLINE_INK)
        line_y += 36
    line_y = top + 170
    for line in fold_lines("S24", story["deck"], card_w - 32)[:2]:
        stamp(sheet, "S24", left + 16, line_y, line, DECK_GREY)
        line_y += 26


def paint_column(sheet, x, items):
    """One footer column: each story wrapped, with a gap after it."""
    y = 912
    for item in items:
        for line in fold_lines("S20", item, 484):
            stamp(sheet, "S20", x, y, line, SNOW)
            y += 25
        y += 2


def compose():
    """Lay out the whole poster and hand back the finished sheet."""
    sheet = Sheet(PAGE_W, PAGE_H, PAPER)

    # Masthead: the day named in oversized type, then a gold rule.
    sheet.block(0, 0, PAGE_W, 150, DEEP_BLUE)
    stamp_middle(sheet, "S48", PAGE_W // 2, 14, "THE WORLD IN ONE DAY", SNOW)
    stamp_middle(sheet, "S54", PAGE_W // 2, 72,
                 "SATURDAY 28 NOVEMBER 2026", MUSTARD)
    sheet.block(0, 150, PAGE_W, 4, MUSTARD)

    # The grid: two columns, three rows of story cards.
    for idx, story in enumerate(STORIES):
        col, row = idx % 2, idx // 2
        left = 16 + col * (490 + 12)
        top = 166 + row * (222 + 12)
        paint_card(sheet, left, top, story)

    # Footer: four more stories from the same day.
    sheet.block(0, 870, PAGE_W, PAGE_H - 870, DEEP_BLUE)
    stamp(sheet, "S24", 16, 882, "ALSO TODAY", MUSTARD)
    paint_column(sheet, 16, ALSO_LEFT)
    paint_column(sheet, 524, ALSO_RIGHT)
    return sheet


# The finished picture is saved in two places at once: the harness
# output folder (MAKEFUN_OUTPUT_DIR, or /output when that variable is
# not set), which is where the competition picks the entry up from,
# and entry.png next to this script, so the image can be opened and
# checked locally. Both copies hold exactly the same bytes.
def main():
    sheet = compose()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    destinations = (os.path.join(out_dir, "entry.png"),
                    os.path.join(here, "entry.png"))
    for path in destinations:
        save_png(sheet, path)


if __name__ == "__main__":
    main()
