#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap font from font_data.py so the Pass number stays crisp at any size.
"""

import os
import struct
import zlib

from font_data import GLYPHS

OUTPUT_PATH = "/output/entry.png"

CANVAS_W = 1024
CANVAS_H = 1024

BG = (250, 249, 244)
PAPER = (255, 255, 255)
INK = (26, 26, 28)
ACCENT = (148, 60, 40)
RULE = (120, 112, 100)

STAFF_TOP = 300
STAFF_BOTTOM = 620
STAFF_LINES = 5
NOTE_SPACING = 96
NOTE_RADIUS = 17

PITCHES = {
    "C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4, "A4": 5, "B4": 6,
    "C5": 7, "D5": 8, "E5": 9, "F5": 10, "G5": 11, "A5": 12, "B5": 13,
    "C6": 14,
}


def parse_melody(raw):
    """Split the MELODY env value into a list of note names."""
    if not raw:
        raise SystemExit("MELODY is not set")
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    for note in notes:
        if note not in PITCHES:
            raise SystemExit("unknown note name: %s" % note)
    return notes


def pitch_line(note):
    """Vertical centre of the staff line (or space) a note sits on."""
    step = PITCHES[note]
    top = STAFF_TOP
    bottom = STAFF_BOTTOM
    span = (bottom - top) / (STAFF_LINES - 1)
    return bottom - step * (span / 2.0)


def draw_staff(px):
    """Draw the five hairline staff rules across the melody area."""
    for i in range(STAFF_LINES):
        y = int(round(STAFF_TOP + i * ((STAFF_BOTTOM - STAFF_TOP) / (STAFF_LINES - 1))))
        for x in range(140, 900):
            px[y][x] = RULE


def draw_notes(px, notes):
    """Draw each note head centred on its pitch line with a uniform stem."""
    x0 = 200
    for index, note in enumerate(notes):
        cx = x0 + index * NOTE_SPACING
        cy = int(round(pitch_line(note)))
        for dy in range(-NOTE_RADIUS, NOTE_RADIUS + 1):
            for dx in range(-NOTE_RADIUS, NOTE_RADIUS + 1):
                if dx * dx + dy * dy <= NOTE_RADIUS * NOTE_RADIUS:
                    px[cy + dy][cx + dx] = INK
        stem_x = cx + NOTE_RADIUS - 1
        for sy in range(cy - NOTE_RADIUS - 46, cy):
            if 0 <= sy < CANVAS_H and 0 <= stem_x < CANVAS_W:
                px[sy][stem_x] = INK


def draw_text(px, text, x, y, scale, color):
    """Typeset text with the 5x7 bitmap font from font_data.py."""
    for ch in text:
        rows = GLYPHS.get(ch, GLYPHS[" "])
        for ry, bits in enumerate(rows):
            for rx in range(5):
                if bits & (1 << (4 - rx)):
                    for sy in range(scale):
                        for sx in range(scale):
                            px[y + ry * scale + sy][x + rx * scale + sx] = color
        x += 6 * scale
    return x


def render(melody, melody_no):
    """Build the canvas as a 2-D list of RGB triples."""
    px = [[BG for _ in range(CANVAS_W)] for _ in range(CANVAS_H)]

    margin = 48
    for y in range(margin):
        for x in range(CANVAS_W):
            px[y][x] = PAPER
    for y in range(CANVAS_H - margin, CANVAS_H):
        for x in range(CANVAS_W):
            px[y][x] = PAPER

    draw_text(px, "YOUR MELODY", 140, 150, 6, INK)
    draw_text(px, "Melody No", 140, 210, 4, RULE)
    draw_text(px, str(melody_no), 300, 210, 4, ACCENT)

    draw_staff(px)
    draw_notes(px, melody)

    draw_text(px, "SYMPHONY PRELUDE", 140, 700, 3, RULE)
    return px


def write_png(path, px):
    """Write an RGB PNG using only the standard library."""
    height = len(px)
    width = len(px[0]) if px else 0
    raw = bytearray()
    for row in px:
        raw.append(0)
        for triple in row:
            raw.extend(triple)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    melody = parse_melody(os.environ.get("MELODY", ""))
    melody_no = os.environ.get("MELODY_NO", "")
    if not melody_no:
        raise SystemExit("MELODY_NO is not set")
    px = render(melody, melody_no)
    write_png(OUTPUT_PATH, px)


if __name__ == "__main__":
    main()
