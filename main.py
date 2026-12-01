#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the Pass number stays crisp at any scale.
"""

import os
import struct
import zlib

from font_data import GLYPHS

OUTPUT_PATH = "/output/entry.png"

CANVAS_W = 1024
CANVAS_H = 1024

BG = (250, 248, 244)
PAPER = (255, 253, 250)\nSTAFF = (38, 42, 54)
NOTE = (24, 28, 38)
ACCENT = (150, 60, 60)
CAPTION = (70, 74, 86)

NOTE_NAMES = {"C", "D", "E", "F", "G", "A", "B"}


def parse_melody(raw):
    """Parse the MELODY env value into a list of (name, octave) tokens."""
    tokens = raw.replace(",", " ").split()
    notes = []
    for token in tokens:
        name = token[:-1] if token[-1].isdigit() else token
        octave = int(token[-1]) if token[-1].isdigit() else 4
        if name not in NOTE_NAMES:
            raise ValueError("unknown note name: %r" % token)
        notes.append((name, octave))
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly 8 notes, got %d" % len(notes))
    return notes


def pitch_index(name, octave):
    """Map a note to a staff position: 0 = bottom line, 6 = top line."""
    base = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
    return base[name] + (octave - 4) * 7


def write_png(path, width, height, pixels):
    """Write an RGB PNG (one byte per channel per pixel) with no deps."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter type 0 for every scanline
        raw.extend(row)

    def chunk(tag, data):
        block = tag + data
        return struct.pack(">I", len(data)) + block + struct.pack(">I", zlib.crc32(block) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    payload = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", header)
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(payload)


def blank_canvas():
    row = bytes(BG) * CANVAS_W
    return [bytearray(row) for _ in range(CANVAS_H)]


def fill_rect(canvas, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(CANVAS_H, y1)):
        canvas[y][x0:x1] = bytes(color) * (x1 - x0)


def draw_line(canvas, x0, y0, x1, y1, color, thickness=2):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    half = thickness // 2
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i // steps
        y = y0 + (y1 - y0) * i // steps
        fill_rect(canvas, x - half, y - half, x - half + thickness, y - half + thickness, color)


def draw_glyph(canvas, glyph, x, y, color, scale=4):
    for row_index, bits in enumerate(glyph):
        for col_index in range(5):
            if bits & (1 << (4 - col_index)):
                fill_rect(canvas,
                          x + col_index * scale,
                          y + row_index * scale,
                          x + (col_index + 1) * scale,
                          y + (row_index + 1) * scale,
                          color)


def draw_text(canvas, text, x, y, color, scale=4):
    cursor = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cursor += 6 * scale
            continue
        draw_glyph(canvas, glyph, cursor, y, color, scale)
        cursor += 6 * scale
    return cursor


def draw_note_head(canvas, cx, cy, color):
    rx, ry = 16, 11
    for y in range(-ry, ry + 1):
        span = int(rx * (1.0 - (y / ry) ** 2) ** 0.5)
        if span <= 0:
            continue
        row = canvas[cy + y]
        row[cx - span:cx + span + 1] = bytes(color) * (2 * span + 1)


def draw_stem(canvas, x, y0, y1, color):
    fill_rect(canvas, x, y0, x + 3, y1, color)


def render(notes, melody_no):
    canvas = blank_canvas()

    margin_x = 96
    staff_left = margin_x
    staff_right = CANVAS_W - margin_x
    staff_top = 300
    line_gap = 26
    line_y = [staff_top + i * line_gap for i in range(5)]

    fill_rect(canvas, staff_left - 16, line_y[0] - 60,
              staff_right + 16, line_y[4] + 60, PAPER)

    for y in line_y:
        draw_line(canvas, staff_left, y, staff_right, y, STAFF, 2)

    draw_line(canvas, staff_left, line_y[0], staff_left, line_y[4], STAFF, 3)
    draw_line(canvas, staff_right, line_y[0], staff_right, line_y[4], STAFF, 3)

    slot = (staff_right - staff_left) // 8
    head_cx = [staff_left + slot * i + slot // 2 for i in range(8)]

    for i, (name, octave) in enumerate(notes):
        idx = pitch_index(name, octave)
        cy = line_y[4] - idx * (line_gap // 2)
        cx = head_cx[i]
        draw_note_head(canvas, cx, cy, NOTE)
        stem_x = cx + 14
        draw_stem(canvas, stem_x, cy - 46, cy, NOTE)
        label = "%s%d" % (name, octave)
        draw_text(canvas, label, cx - 12, line_y[4] + 70, CAPTION, scale=3)

    caption_y = 150
    draw_text(canvas, "YOUR MELODY", margin_x, caption_y, STAFF, scale=6)
    draw_text(canvas, "Melody No", margin_x, caption_y + 90, CAPTION, scale=4)
    draw_text(canvas, str(melody_no), margin_x + 220, caption_y + 84, ACCENT, scale=6)

    footer = "SYMPHONY PRELUDE"
    width = len(footer) * 6 * 3
    draw_text(canvas, footer, (CANVAS_W - width) // 2, CANVAS_H - 110, CAPTION, scale=3)

    return canvas


def main():
    melody_raw = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    notes = parse_melody(melody_raw)
    canvas = render(notes, melody_no)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    write_png(OUTPUT_PATH, CANVAS_W, CANVAS_H, canvas)
    print("wrote %s" % OUTPUT_PATH)


if __name__ == "__main__":
    main()
