#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the number stays crisp at any size.
"""

import os
import struct
import zlib

from font_data import draw_text, text_width

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

IMAGE_W = 1024
IMAGE_H = 1024

BG = (250, 249, 245)
PAPER = (255, 255, 255)
INK = (26, 26, 28)
ACCENT = (176, 58, 46)
RULE = (198, 190, 176)

STAFF_TOP = 300
STAFF_BOTTOM = 724
STAFF_LINES = 5
NOTE_RADIUS = 17
STEM_LEN = 74


def read_env():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    notes = melody.replace(",", " ").split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    return notes, melody_no


def pitch_to_y(note):
    letter = note[0].upper()
    octave = int(note[1:])
    semitone = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]
    midi = (octave + 1) * 12 + semitone
    top_line_midi = 74
    step = (STAFF_BOTTOM - STAFF_TOP) / (STAFF_LINES - 1)
    return STAFF_BOTTOM - (midi - top_line_midi) * step / 2


def new_canvas():
    return [[BG for _ in range(IMAGE_W)] for _ in range(IMAGE_H)]


def fill_rect(pixels, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(IMAGE_H, y1)):
        row = pixels[y]
        for x in range(max(0, x0), min(IMAGE_W, x1)):
            row[x] = color


def draw_line(pixels, x0, y0, x1, y1, color, thickness=2):
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
    for i in range(steps + 1):
        t = i / steps if steps else 0.0
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        for dy in range(thickness):
            for dx in range(thickness):
                px, py = x + dx, y + dy
                if 0 <= px < IMAGE_W and 0 <= py < IMAGE_H:
                    pixels[py][px] = color


def draw_circle(pixels, cx, cy, radius, color):
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y <= radius * radius:
                px, py = cx + x, cy + y
                if 0 <= px < IMAGE_W and 0 <= py < IMAGE_H:
                    pixels[py][px] = color


PITCH_ORDER = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}


def draw_staff(pixels):
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * ((STAFF_BOTTOM - STAFF_TOP) / (STAFF_LINES - 1))
        draw_line(pixels, 96, int(round(y)), 928, int(round(y)), RULE, 2)


def draw_notes(pixels, notes):
    slot = (928 - 96) / 8
    for index, note in enumerate(notes):
        cx = int(round(96 + slot * index + slot / 2))
        cy = int(round(pitch_to_y(note)))
        draw_circle(pixels, cx, cy, NOTE_RADIUS, INK)
        stem_x = cx + NOTE_RADIUS
        draw_line(pixels, stem_x, cy, stem_x, cy - STEM_LEN, INK, 3)


def draw_caption(pixels, melody_no):
    label = "Melody No"
    value = str(melody_no)
    label_x = 96
    value_x = label_x + text_width(label) + 18
    y = 812
    draw_text(pixels, label_x, y, label, INK)
    draw_text(pixels, value_x, y, value, ACCENT)
    draw_line(pixels, 96, 790, 928, 790, RULE, 2)


def draw_title(pixels):
    draw_text(pixels, 96, 168, "Your Melody", INK)
    draw_text(pixels, 96, 226, "SYMPHONY Prelude", ACCENT)


def render(notes, melody_no):
    pixels = new_canvas()
    fill_rect(pixels, 48, 48, 976, 976, PAPER)
    draw_title(pixels)
    draw_staff(pixels)
    draw_notes(pixels, notes)
    draw_caption(pixels, melody_no)
    return pixels


def write_png(path, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", IMAGE_W, IMAGE_H, 8, 2, 0, 0, 0)
    png = PNG_SIGNATURE + chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    notes, melody_no = read_env()
    pixels = render(notes, melody_no)
    write_png("/output/entry.png", pixels)


if __name__ == "__main__":
    main()
