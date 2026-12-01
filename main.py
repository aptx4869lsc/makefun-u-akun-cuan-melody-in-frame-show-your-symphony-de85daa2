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

from font_data import glyph_for, glyph_width

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024
BG = (250, 249, 246)      # warm paper
INK = (28, 32, 44)        # near-black ink
ACCENT = (150, 42, 46)    # deep red for the caption
RULE = (60, 66, 82)       # staff lines

# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

NOTE_OFFSETS = {
    "C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
}


def pitch_index(note):
    """Map a note like 'C4' to a chromatic index (C4 -> 0, higher is bigger)."""
    letter = note[0].upper()
    rest = note[1:]
    octave = 4
    if rest and rest[0] in "#b":
        accidental = rest[0]
        octave = int(rest[1:]) if len(rest) > 1 else 4
        if accidental == "#":
            return NOTE_OFFSETS[letter] + (octave - 4) * 12 + 1
        return NOTE_OFFSETS[letter] + (octave - 4) * 12 - 1
    octave = int(rest) if rest else 4
    return NOTE_OFFSETS[letter] + (octave - 4) * 12


def staff_y(index):
    """Vertical position of a pitch on the five-line staff.

    The staff occupies rows 300..380; each diatonic step moves 20 px.
    """
    top = 300
    return top + (index - pitch_index("C4")) * 20


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path, width, height, pixels):
    """Write an RGB PNG without any third-party dependency."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0
        start = y * width * 3
        raw.extend(pixels[start:start + width * 3])

    def chunk(tag, data):
        block = tag + data
        return (struct.pack(">I", len(data)) + block +
                struct.pack(">I", zlib.crc32(block) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Drawing primitives
# ---------------------------------------------------------------------------

def fill_rect(pixels, x, y, w, h, colour):
    for row in range(y, y + h):
        if 0 <= row < HEIGHT:
            start = row * WIDTH * 3
            for col in range(x, x + w):
                if 0 <= col < WIDTH:
                    base = start + col * 3
                    pixels[base:base + 3] = bytes(colour)


def hline(pixels, x0, x1, y, colour, weight=2):
    if x1 < x0:
        x0, x1 = x1, x0
    fill_rect(pixels, x0, y - weight // 2, x1 - x0 + 1, weight, colour)


def vline(pixels, x, y0, y1, colour, weight=2):
    if y1 < y0:
        y0, y1 = y0, y1
    fill_rect(pixels, x - weight // 2, y0, weight, y1 - y0 + 1, colour)


def ellipse(pixels, cx, cy, rx, ry, colour):
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx * dx) * ry * ry + (dy * dy) * rx * rx <= rx * rx * ry * ry:
                x, y = cx + dx, cy + dy
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    base = (y * WIDTH + x) * 3
                    pixels[base:base + 3] = bytes(colour)


def draw_text(pixels, text, x, y, colour, scale=4, spacing=1):
    """Typeset text with the 5x7 bitmap glyphs, one row of pixels per glyph."""
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(pixels, cx + col * scale, y + row * scale,
                              scale, scale, colour)
        cx += (5 + spacing) * scale
    return cx


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    pixels = bytearray(WIDTH * HEIGHT * 3)
    fill_rect(pixels, 0, 0, WIDTH, HEIGHT, BG)

    notes = melody.split()
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes")

    # Title
    draw_text(pixels, "YOUR MELODY", 120, 120, INK, scale=6)

    # Staff: five hairline rules
    staff_top = 300
    for i in range(5):
        hline(pixels, 120, 900, staff_top + i * 20, RULE, weight=2)

    # Ledger lines for notes outside the staff
    for note in notes:
        y = staff_y(pitch_index(note))
        if y < staff_top:
            for ly in range(staff_top - 20, y - 1, -20):
                hline(pixels, 0, 0, ly, RULE, weight=2)  # placeholder
        if y > staff_top + 80:
            for ly in range(staff_top + 100, y + 1, 20):
                hline(pixels, 0, 0, ly, RULE, weight=2)  # placeholder

    # Notes
    x = 170
    for note in notes:
        y = staff_y(pitch_index(note))
        ellipse(pixels, x, y, 16, 12, INK)
        vline(pixels, x + 15, y - 60, y, INK, weight=3)
        x += 95

    # Melody No caption
    draw_text(pixels, "MELODY NO", 120, 470, INK, scale=4)
    draw_text(pixels, str(melody_no), 120, 520, ACCENT, scale=8)

    return pixels


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    pixels = render(melody, melody_no)
    write_png(os.path.join(out_dir, "entry.png"), WIDTH, HEIGHT, pixels)


if __name__ == "__main__":
    main()
