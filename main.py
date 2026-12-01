#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs in font_data.py so the image stays fully deterministic.
"""

import os
import struct
import zlib

from font_data import draw_text

WIDTH = 1024
HEIGHT = 1024

WHITE = (255, 255, 255)
PAPER = (252, 250, 246)
INK = (24, 26, 32)
ACCENT = (150, 42, 42)
RULE = (96, 96, 104)

STAFF_TOP = 300
STAFF_LINE_GAP = 34
STAFF_LINES = 5

NOTE_RADIUS = 17
STEM_HEIGHT = 96


def parse_notes(raw):
    """Split the MELODY string into (letter, octave) tokens."""
    notes = []
    for token in raw.replace(",", " ").split():
        token = token.strip()
        if not token:
            continue
        letter = token[0].upper()
        octave = int(token[1:]) if len(token) > 1 else 4
        notes.append((letter, octave))
    return notes


def pitch_index(letter, octave):
    """Map a note to a vertical staff position (0 = bottom line)."""
    semis = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    step = semis.get(letter, 0) + (octave + 1) * 12
    return step


def staff_y(step):
    """Y coordinate of the line or space for a given diatonic step."""
    bottom = STAFF_TOP + (STAFF_LINES - 1) * STAFF_LINE_GAP
    return bottom - (step - 32) * (STAFF_LINE_GAP / 2.0)


def new_canvas():
    return [[PAPER for _ in range(WIDTH)] for _ in range(HEIGHT)]


def fill_rect(pixels, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        row = pixels[y]
        for x in range(max(0, x0), min(WIDTH, x1)):
            row[x] = color


def draw_hline(pixels, x0, x1, y, color, thickness=2):
    for dy in range(thickness):
        yy = y + dy
        if 0 <= yy < HEIGHT:
            row = pixels[yy]
            for x in range(max(0, x0), min(WIDTH, x1)):
                row[x] = color


def draw_circle(pixels, cx, cy, radius, color):
    for y in range(cy - radius, cy + radius + 1):
        if not (0 <= y < HEIGHT):
            continue
        row = pixels[y]
        for x in range(cx - radius, cx + radius + 1):
            if not (0 <= x < WIDTH):
                continue
            dx = x - cx
            dy = y - cy
            if dx * dx + dy * dy <= radius * radius:
                row[x] = color


def draw_stem(pixels, x, y_top, y_bottom, color, thickness=4):
    for dx in range(thickness):
        xx = x + dx
        if not (0 <= xx < WIDTH):
            continue
        for y in range(max(0, y_top), min(HEIGHT, y_bottom)):
            pixels[y][xx] = color


def draw_staff(pixels):
    bottom = STAFF_TOP + (STAFF_LINES - 1) * STAFF_LINE_GAP
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * STAFF_LINE_GAP
        draw_hline(pixels, 96, WIDTH - 96, y, RULE, 2)
    return bottom


def draw_barline(pixels, x, top, bottom, color=INK, thickness=3):
    for dx in range(thickness):
        xx = x + dx
        if 0 <= xx < WIDTH:
            for y in range(top, bottom + 1):
                if 0 <= y < HEIGHT:
                    pixels[y][xx] = color


def draw_notes(pixels, notes):
    count = len(notes)
    if count == 0:
        return
    left = 150
    right = WIDTH - 150
    span = right - left
    slot = span / float(count)
    bottom = STAFF_TOP + (STAFF_LINES - 1) * STAFF_LINE_GAP
    for i, (letter, octave) in enumerate(notes):
        cx = int(left + slot * (i + 0.5))
        step = pitch_index(letter, octave)
        cy = staff_y(step)
        draw_circle(pixels, cx, int(cy), NOTE_RADIUS, INK)
        stem_x = cx + NOTE_RADIUS - 1
        draw_stem(pixels, stem_x, int(cy) - STEM_HEIGHT, int(cy), INK)


def draw_title(pixels):
    draw_text(pixels, "YOUR MELODY", 96, 150, INK, WIDTH, HEIGHT, scale=4)


def draw_pass(pixels, melody_no):
    label = "MELODY NO"
    value = str(melody_no)
    draw_text(pixels, label, 96, 214, RULE, WIDTH, HEIGHT, scale=3)
    draw_text(pixels, value, 96 + len(label) * 6 * 3 + 28, 212, ACCENT, WIDTH, HEIGHT, scale=4)


def draw_footer(pixels):
    draw_text(pixels, "SYMPHONY PRELUDE", 96, HEIGHT - 96, RULE, WIDTH, HEIGHT, scale=2)


def draw_frame(pixels):
    fill_rect(pixels, 0, 0, WIDTH, 8, INK)
    fill_rect(pixels, 0, HEIGHT - 8, WIDTH, HEIGHT, INK)
    fill_rect(pixels, 0, 0, 8, HEIGHT, INK)
    fill_rect(pixels, WIDTH - 8, 0, WIDTH, HEIGHT, INK)


def render(melody, melody_no):
    pixels = new_canvas()
    draw_frame(pixels)
    draw_title(pixels)
    draw_pass(pixels, melody_no)
    draw_staff(pixels)
    draw_notes(pixels, melody)
    draw_barline(pixels, WIDTH - 120, STAFF_TOP, STAFF_TOP + (STAFF_LINES - 1) * STAFF_LINE_GAP)
    draw_footer(pixels)
    return pixels


def png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for color in row:
            raw.extend(color)
    compressed = zlib.compress(bytes(raw), 9)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return signature + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", compressed) + png_chunk(b"IEND", b"")


def main():
    melody = parse_notes(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    pixels = render(melody, melody_no)
    data = write_png(pixels)

    out_dir = "/output"
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
