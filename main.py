#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs so the Pass number stays crisp at any size.
"""

import os
import struct
import zlib

from font_data import glyph

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024
BG = (255, 255, 255)
INK = (24, 26, 32)
ACCENT = (176, 58, 46)
RULE = (60, 64, 74)


def blank_canvas():
    return bytearray(bytes(BG) * (WIDTH * HEIGHT))


def put(px, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        px[i] = colour[0]
        px[i + 1] = colour[1]
        px[i + 2] = colour[2]


def fill_rect(px, x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            put(px, x, y, colour)


def hline(px, x0, x1, y, colour, weight=2):
    for dy in range(weight):
        for x in range(max(0, x0), min(WIDTH, x1)):
            put(px, x, y + dy, colour)


def vline(px, x, y0, y1, colour, weight=2):
    for dx in range(weight):
        for y in range(max(0, y0), min(HEIGHT, y1)):
            put(px, x + dx, y, colour)


def draw_text(px, text, x, y, colour, scale=4, spacing=1):
    """Draw 5x7 bitmap glyphs scaled by `scale`; returns the advanced x."""
    cx = x
    for ch in text:
        rows = glyph(ch)
        for ry, bits in enumerate(rows):
            for bx in range(5):
                if bits & (1 << (4 - bx)):
                    fill_rect(
                        px,
                        cx + bx * scale,
                        y + ry * scale,
                        cx + (bx + 1) * scale,
                        y + (ry + 1) * scale,
                        colour,
                    )
        cx += (5 + spacing) * scale
    return cx


# ---------------------------------------------------------------------------
# Music model
# ---------------------------------------------------------------------------

NOTE_OFFSETS = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def pitch_to_y(note, top, line_gap):
    """Map a note name like 'C4' to a staff y coordinate."""
    letter = note[0].upper()
    octave = int(note[1:])
    steps = NOTE_OFFSETS[letter] + (octave + 1) * 7
    # C4 sits on the first ledger line below the treble staff.
    return top + (28 - steps) * (line_gap / 2.0)


def parse_melody(raw):
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes")
    for n in notes:
        letter = n[0].upper()
        if letter not in NOTE_OFFSETS or not n[1:].isdigit():
            raise ValueError("bad note token: %r" % n)
    return notes


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def write_png(path, px):
    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    px = blank_canvas()

    # Frame: a tidy border, secondary to the notes.
    fill_rect(px, 0, 0, WIDTH, 8, INK)
    fill_rect(px, 0, HEIGHT - 8, WIDTH, HEIGHT, INK)
    fill_rect(px, 0, 0, 8, HEIGHT, INK)
    fill_rect(px, WIDTH - 8, 0, WIDTH, HEIGHT, INK)

    # Title.
    draw_text(px, "YOUR MELODY", 64, 64, INK, scale=6)
    draw_text(px, "SYMPHONY PRELUDE", 64, 128, RULE, scale=3)

    # Staff geometry.
    top = 300
    line_gap = 34
    left = 96
    right = WIDTH - 96
    for i in range(5):
        y = top + i * line_gap
        hline(px, left, right, y, RULE, weight=2)

    # Notes.
    slot = (right - left) / 8.0
    head_w = 30
    head_h = 22
    for i, note in enumerate(melody):
        cx = int(left + slot * i + slot / 2.0)
        cy = int(pitch_to_y(note, top, line_gap))
        # Note head centred on the pitch line.
        fill_rect(px, cx - head_w // 2, cy - head_h // 2,
                  cx - head_w // 2 + head_w, cy - head_h // 2 + head_h, INK)
        # Uniform stem on the right, one octave-ish length.
        vline(px, cx + head_w // 2, cy - head_h // 2 - 90,
              cy + head_h // 2, INK, weight=3)

    # Melody No caption.
    draw_text(px, "MELODY NO", 64, HEIGHT - 150, RULE, scale=3)
    draw_text(px, str(melody_no), 64, HEIGHT - 104, ACCENT, scale=8)

    return px


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), render(melody, melody_no))


if __name__ == "__main__":
    main()
