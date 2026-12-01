#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the Pass number stays crisp at any size.
"""

import os
import struct
import zlib

from font_data import GLYPHS

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

BG = (250, 249, 246)          # warm ivory
INK = (24, 26, 32)            # near-black
ACCENT = (176, 58, 46)        # muted crimson
RULE = (198, 190, 176)        # soft grey for staff lines


def blank():
    return bytearray(bytes(BG) * (WIDTH * HEIGHT))


def put(px, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        px[i:i + 3] = bytes(colour)


def fill_rect(px, x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            put(px, x, y, colour)


def hline(px, x0, x1, y, colour, weight=2):
    for dy in range(weight):
        yy = y + dy
        if 0 <= yy < HEIGHT:
            for x in range(max(0, x0), min(WIDTH, x1)):
                put(px, x, yy, colour)


def vline(px, x, y0, y1, colour, weight=2):
    for dx in range(weight):
        xx = x + dx
        if 0 <= xx < WIDTH:
            for y in range(max(0, y0), min(HEIGHT, y1)):
                put(px, xx, y, colour)


def disc(px, cx, cy, r, colour):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r:
                put(px, x, y, colour)


def ring(px, cx, cy, r, colour, thickness=3):
    for y in range(cy - r - thickness, cy + r + thickness + 1):
        for x in range(cx - r - thickness, cx + r + thickness + 1):
            d2 = (x - cx) * (x - cx) + (y - cy) * (y - cy)
            if (r - thickness) * (r - thickness) < d2 <= r * r:
                put(px, x, y, colour)


def draw_text(px, text, x, y, colour, scale=6, tracking=1):
    """Blit 5x7 bitmap glyphs; returns the advanced x offset."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cx += 6 * scale
            continue
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(px, cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, colour)
        cx += (5 + tracking) * scale
    return cx


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

PITCH_Y = {
    "C4": 300, "D4": 284, "E4": 268, "F4": 252,
    "G4": 236, "A4": 220, "B4": 204, "C5": 188,
}


def parse_melody(raw):
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    for n in notes:
        if n not in PITCH_Y:
            raise SystemExit("unsupported note: %s" % n)
    return notes


def draw_staff(px):
    """Five hairline staff strings spanning the note area."""
    for y in (188, 204, 220, 236, 252, 268, 284, 300):
        hline(px, 96, 928, y, RULE, 2)


def draw_note(px, note, cx):
    cy = PITCH_Y[note]
    # ledger line for the low C4
    if note == "C4":
        hline(px, cx - 26, cx + 26, 300, INK, 2)
    disc(px, cx, cy, 13, INK)                       # note head
    vline(px, cx + 12, cy - 62, cy, INK, 3)        # stem
    ring(px, cx + 12, cy - 62, 6, INK, 2)          # stem flag


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path, px):
    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)                    # filter type 0
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(blob)


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    px = blank()

    # outer frame: a thin double border, tidy and secondary
    fill_rect(px, 0, 0, WIDTH, 18, INK)
    fill_rect(px, 0, HEIGHT - 18, WIDTH, HEIGHT, INK)
    fill_rect(px, 0, 0, 18, HEIGHT, INK)
    fill_rect(px, WIDTH - 18, 0, WIDTH, HEIGHT, INK)
    hline(px, 40, 984, 40, RULE, 1)
    hline(px, 40, 984, HEIGHT - 40, RULE, 1)
    vline(px, 40, 40, HEIGHT - 40, RULE, 1)
    vline(px, WIDTH - 40, 40, HEIGHT - 40, RULE, 1)

    # title
    draw_text(px, "YOUR MELODY", 96, 76, INK, scale=8, tracking=2)
    hline(px, 96, 560, 150, ACCENT, 3)

    # staff + eight notes, evenly spaced
    draw_staff(px)
    step = (928 - 96 - 52) // 7
    for i, note in enumerate(melody):
        draw_note(px, note, 122 + i * step)

    # Melody No caption, typeset large and legible
    draw_text(px, "MELODY NO", 96, 700, INK, scale=6, tracking=2)
    draw_text(px, str(melody_no), 96, 748, ACCENT, scale=14, tracking=2)
    hline(px, 96, 420, 852, RULE, 2)

    # footer annotation, small and tidy
    draw_text(px, "SYMPHONY PRELUDE", 96, 880, (120, 116, 108), scale=4, tracking=1)
    draw_text(px, "8 NOTES", 700, 880, (120, 116, 108), scale=4, tracking=1)

    return px


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    px = render(melody, melody_no)
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    write_png(out, px)


if __name__ == "__main__":
    main()
