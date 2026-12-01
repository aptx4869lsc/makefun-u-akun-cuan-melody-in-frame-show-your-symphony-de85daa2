#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap font shipped in font_data.py.
"""

import os
import struct
import zlib

from font_data import glyph_for

# --- canvas geometry -------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

BG = (250, 248, 242)
PAPER = (255, 255, 255)
INK = (28, 32, 40)
ACCENT = (150, 60, 60)
RULE = (60, 66, 78)

STAFF_TOP = 300
STAFF_BOTTOM = 700
STAFF_LINES = 5
NOTE_Y = {}


def pitch_to_y(note):
    """Map a note name like C4 or A5 to a staff y coordinate."""
    letter = note[0]
    octave = int(note[1:])
    step = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]
    midi = (octave + 1) * 12 + step
    return STAFF_BOTTOM - (midi - 60) * 20


def draw_staff(pixels):
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * (STAFF_BOTTOM - STAFF_TOP) / (STAFF_LINES - 1)
        y = int(round(y))
        for x in range(120, 904):
            pixels[y][x] = RULE


def draw_note(pixels, x, note):
    y = int(round(pitch_to_y(note)))
    for dy in range(-9, 10):
        for dx in range(-9, 10):
            if dx * dx + dy * dy <= 81:
                pixels[y + dy][x + dx] = INK
    for dy in range(-34, 0):
        pixels[x and y + dy or y + dy][x + 7] = INK


def draw_barline(pixels, x):
    for y in range(STAFF_TOP - 6, STAFF_BOTTOM + 7):
        pixels[y][x] = INK


def draw_text(pixels, x, y, text, scale=3):
    """Typeset text with the 5x7 bitmap font."""
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            pixels[y + row * scale + sy][cx + col * scale + sx] = INK
        cx += 6 * scale
    return cx


def render():
    pixels = [[BG for _ in range(WIDTH)] for _ in range(HEIGHT)]

    # outer frame
    for x in range(48, WIDTH - 48):
        pixels[48][x] = INK
        pixels[HEIGHT - 49][x] = INK
    for y in range(48, HEIGHT - 48):
        pixels[y][48] = INK
        pixels[y][WIDTH - 49] = INK

    # title
    draw_text(pixels, 200, 120, "YOUR MELODY", scale=6)
    draw_text(pixels, 210, 210, "SYMPHONY PRELUDE", scale=3)

    # staff and notes
    draw_staff(pixels)
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4").split()
    xs = [150 + i * 90 for i in range(8)]
    for x, note in zip(xs, melody):
        draw_note(pixels, x, note)
    draw_barline(pixels, 910)

    # melody number caption
    draw_text(pixels, 150, 780, "MELODY NO:", scale=3)
    draw_text(pixels, 420, 780, os.environ.get("MELODY_NO", "142"), scale=4)

    return pixels


def write_png(path, pixels):
    raw = b"".join(
        b"\x00" + bytes(v for v in row) for row in pixels
    )

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    pixels = render()
    write_png("/output/entry.png", pixels)


if __name__ == "__main__":
    main()
