#!/usr/bin/env python3
"""World news of 5 December 2026, summed up in one image.

Pure-stdlib infographic generator (no network, no third-party libs).
Reads nothing from disk: every fact is embedded below, so the program
runs identically in make.fun's offline grading sandbox.

Run:  python3 main.py
Out:  /output/entry.png  (1024x1024 PNG, well under 1 MiB)

Facts verified 6 Dec 2026 against Reuters/AP/BBC-based round-ups of
5 Dec 2026 (Open Chronicle evening brief, Augerton Digest, Horizon,
News Observatory, Wisdom General).
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024

PAPER = (250, 247, 240)   # warm off-white
INK = (26, 26, 26)        # near-black body text
NAVY = (18, 40, 75)       # header band
NAVY_LT = (30, 58, 102)
RED = (192, 57, 43)       # accent rule
GREY = (110, 110, 105)    # footer / dividers
WHITE = (255, 255, 255)

canvas = bytearray(PAPER * W * H)  # flat RGB buffer, row-major


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i:i + 3] = bytes(color)


def rect(x, y, w, h, color):
    for yy in range(y, y + h):
        base = (yy * W + x) * 3
        canvas[base:base + w * 3] = bytes(color) * w


# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows, each a 5-bit value (bit 4 = leftmost column).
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
    '-': (0, 0, 0, 0x0E, 0, 0, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '+': (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '#': (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
}

ADV = 6  # glyph advance in font units (5 px glyph + 1 px gap)


def text_width(text, scale):
    return len(text) * ADV * scale - scale  # no trailing gap


def draw_text(x, y, text, scale, color):
    """Draw upper-case text; unknown chars render as space."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    rect(cx + col * scale, y + row * scale,
                         scale, scale, color)
        cx += ADV * scale
    return cx


def draw_centered(y, text, scale, color):
    draw_text((W - text_width(text, scale)) // 2, y, text, scale, color)


def wrap(text, scale, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ content
# (kicker, accent colour, headline, summary) -- facts of 5 Dec 2026.
# Summaries are kept short on purpose: at scale 3 each wraps to at most
# two lines inside the 848 px text column, so no sentence is ever cut off.
STORIES = [
    ("CHINA", (176, 58, 46),
     "TUNNEL FIRE KILLS 26 IN FUJIAN",
     "A truck fire in a highway tunnel killed 26 people, most of them "
     "bus passengers."),
    ("UKRAINE", (31, 97, 141),
     "RUSSIAN STRIKES KILL AT LEAST 12",
     "Overnight missiles and drones hit Kyiv and a dam on the Dnipro. "
     "Four died in the capital."),
    ("PAKISTAN", (30, 132, 73),
     "MINE SIEGE ENDS: 8 HOSTAGES DEAD",
     "Gunmen stormed the Reko Diq mine; 1,000 staff were evacuated. "
     "All 7 attackers died."),
    ("STRAIT OF HORMUZ", (125, 60, 152),
     "US F-16 CRASHES NEAR HORMUZ",
     "A US fighter jet went down near the Strait of Hormuz; the pilot "
     "was rescued."),
    ("UNITED STATES", (46, 64, 83),
     "FORT HOOD SHOOTER EXECUTED",
     "Nidal Hasan was executed by firing squad, the US military's first "
     "execution in decades."),
]

FOOTER = "SOURCES: REUTERS / AP / BBC  -  COMPILED 6 DEC 2026"


# ------------------------------------------------------------------ drawing
def draw():
    # Header band
    rect(0, 0, W, 148, NAVY)
    rect(0, 148, W, 6, RED)
    draw_centered(26, "THE WORLD TODAY", 7, WHITE)
    draw_centered(96, "SATURDAY  -  5 DECEMBER 2026", 3, (200, 210, 225))

    # Story blocks
    y = 176
    block_h = 152
    text_x = 128
    text_w = W - 48 - text_x
    for i, (kicker, accent, headline, summary) in enumerate(STORIES):
        # number badge
        rect(48, y + 6, 52, 52, accent)
        num = str(i + 1)
        draw_text(48 + (52 - text_width(num, 3)) // 2, y + 6 + 15, num, 3, WHITE)
        # kicker + headline + summary
        draw_text(text_x, y + 2, kicker, 3, accent)
        draw_text(text_x, y + 32, headline, 4, INK)
        lines = wrap(summary, 3, text_w)
        if len(lines) > 2:  # never silently cut a sentence mid-way
            raise ValueError(f"summary too long for 2 lines: {kicker}: {lines}")
        ly = y + 74
        for line in lines:
            draw_text(text_x, ly, line, 3, (70, 70, 66))
            ly += 30
        # divider (not after the last block)
        if i < len(STORIES) - 1:
            rect(48, y + block_h - 14, W - 96, 2, (220, 216, 208))
        y += block_h

    # Footer
    rect(48, 952, W - 96, 2, (220, 216, 208))
    draw_centered(968, FOOTER, 2, GREY)


# ------------------------------------------------------------- PNG encoding
def png_chunk(kind, data):
    chunk = struct.pack(">I", len(data)) + kind + data
    return chunk + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    raw = bytearray()
    for row in range(H):
        raw.append(0)  # filter: none
        raw += canvas[row * W * 3:(row + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n"
           + png_chunk(b"IHDR", ihdr)
           + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + png_chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    size = write_png(out)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
