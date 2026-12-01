#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs so the Pass number stays crisp at any scale.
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
BG = (250, 248, 244)          # warm ivory
PAPER = (255, 255, 255)       # staff paper
INK = (24, 26, 32)            # near-black ink
ACCENT = (150, 60, 60)        # muted crimson for the pass number
RULE = (60, 64, 74)           # staff rules
STEM = (40, 44, 52)


def _new_canvas():
    return [[BG for _ in range(WIDTH)] for _ in range(HEIGHT)]


def _fill_rect(canvas, x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        row = canvas[y]
        for x in range(max(0, x0), min(WIDTH, x1)):
            row[x] = colour


def _draw_line(canvas, x0, y0, x1, y1, colour, thickness=2):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        _fill_rect(canvas, x - thickness // 2, y - thickness // 2,
                   x - thickness // 2 + thickness, y - thickness // 2 + thickness,
                   colour)


def _draw_circle(canvas, cx, cy, radius, colour):
    r2 = radius * radius
    for y in range(cy - radius, cy + radius + 1):
        dy = y - cy
        for x in range(cx - radius, cx + radius + 1):
            dx = x - cx
            if dx * dx + dy * dy <= r2:
                if 0 <= y < HEIGHT and 0 <= x < WIDTH:
                    canvas[y][x] = colour


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

PITCHES = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def pitch_index(note):
    """Map a note like 'C4' to a linear index (C4 == 0, each semitone-ish step +1)."""
    letter = note[0].upper()
    octave = int(note[1:])
    return PITCHES[letter] + (octave - 4) * 7


def parse_melody(text):
    notes = [tok for tok in text.replace(",", " ").split() if tok]
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes")
    for n in notes:
        if len(n) < 2 or n[0].upper() not in PITCHES or not n[1:].isdigit():
            raise ValueError("bad note token: %r" % n)
    return notes


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

STAFF_TOP = 300
STAFF_BOTTOM = 700
STAFF_LINES = 5
LEFT_X = 140
RIGHT_X = 900
NOTE_RADIUS = 22
STEM_HEIGHT = 90


def _staff_y_for_index(idx):
    """Y coordinate of the pitch line for a given pitch index."""
    span = STAFF_BOTTOM - STAFF_TOP
    step = span / (STAFF_LINES - 1)
    # C4 sits on the top line; each pitch index moves one step down.
    return int(round(STAFF_TOP + idx * step))


def render(melody, melody_no):
    canvas = _new_canvas()

    # Paper panel behind the staff.
    _fill_rect(canvas, 90, 250, 934, 750, PAPER)

    # Title.
    _draw_text(canvas, "YOUR MELODY", 512, 150, 64, INK, centre=True)

    # Staff rules.
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * (STAFF_BOTTOM - STAFF_TOP) // (STAFF_LINES - 1)
        _draw_line(canvas, LEFT_X, y, RIGHT_X, y, RULE, 2)

    # Notes.
    indices = [pitch_index(n) for n in melody]
    n = len(indices)
    slot = (RIGHT_X - LEFT_X) / n
    for i, idx in enumerate(indices):
        cx = int(round(LEFT_X + slot * (i + 0.5)))
        cy = _staff_y_for_index(idx)
        _draw_circle(canvas, cx, cy, NOTE_RADIUS, INK)
        _draw_line(canvas, cx + NOTE_RADIUS - 2, cy,
                   cx + NOTE_RADIUS - 2, cy - STEM_HEIGHT, STEM, 4)

    # Melody No caption.
    _draw_text(canvas, "Melody No. %s" % melody_no, 512, 830, 52, ACCENT,
               centre=True)
    _draw_text(canvas, "SYMPHONY Prelude", 512, 900, 34, INK, centre=True)

    return canvas


def _draw_text(canvas, text, x, y, size, colour, centre=False):
    """Typeset text using the 5x7 bitmap glyphs, scaled by size."""
    glyph_w = 5 * size
    glyph_h = 7 * size
    gap = size
    total_w = len(text) * (glyph_w + gap) - gap
    x0 = x - total_w // 2 if centre else x
    for ch_i, ch in enumerate(text):
        glyph = GLYPHS.get(ch.upper(), GLYPHS[" "])
        gx = x0 + ch_i * (glyph_w + gap)
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    _fill_rect(canvas, gx + col * size, y + row * size,
                               gx + (col + 1) * size, y + (row + 1) * size,
                               colour)


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, canvas):
    raw = bytearray()
    for row in canvas:
        raw.append(0)  # filter type 0
        for px in row:
            raw.extend(px)
    compressed = zlib.compress(bytes(raw), 9)

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           _png_chunk(b"IHDR", ihdr) +
           _png_chunk(b"IDAT", compressed) +
           _png_chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    canvas = render(melody, melody_no)
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), canvas)


if __name__ == "__main__":
    main()
