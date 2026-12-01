#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the number stays crisp at any scale.
"""

import os
import struct
import zlib

from font_data import glyph_for

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

CANVAS_W = 1024
CANVAS_H = 1024

BG_TOP = (250, 248, 242)
BG_BOTTOM = (238, 234, 224)
PAPER = (255, 255, 255)
INK = (28, 30, 38)
ACCENT = (150, 60, 60)
RULE = (70, 74, 86)

STAFF_TOP = 300
STAFF_BOTTOM = 620
STAFF_LINES = 5
NOTE_COUNT = 8


def read_env():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    return melody.strip(), melody_no.strip()


def parse_notes(melody):
    notes = []
    for token in melody.split():
        token = token.strip().upper()
        if not token:
            continue
        pitch = token[:-1] if token[-1].isdigit() else token
        octave = token[-1:] if token[-1].isdigit() else "4"
        notes.append((pitch, int(octave)))
    return notes


def pitch_index(pitch, octave):
    base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    return base.get(pitch, 0) + (octave - 4) * 12


def note_y(pitch, octave):
    idx = pitch_index(pitch, octave)
    top = STAFF_TOP
    bottom = STAFF_BOTTOM
    span = (STAFF_LINES - 1) * 2
    step = (bottom - top) / float(span)
    return top + idx * step


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_canvas():
    rows = []
    for y in range(CANVAS_H):
        t = y / float(CANVAS_H - 1)
        rows.append(lerp(BG_TOP, BG_BOTTOM, t))
    return rows


def put(buf, x, y, color):
    if 0 <= x < CANVAS_W and 0 <= y < CANVAS_H:
        buf[y][x] = color


def fill_rect(buf, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(CANVAS_H, y1)):
        for x in range(max(0, x0), min(CANVAS_W, x1)):
            buf[y][x] = color


def draw_line(buf, x0, y0, x1, y1, color, width=2):
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2
    for i in range(steps + 1):
        t = i / float(steps)
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        for dx in range(-(width // 2), width // 2 + 1):
            for dy in range(-(width // 2), width // 2 + 1):
                put(buf, x + dx, y + dy, color)


def draw_staff(buf):
    left = 90
    right = CANVAS_W - 90
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * ((STAFF_BOTTOM - STAFF_TOP) / (STAFF_LINES - 1))
        draw_line(buf, left, int(y), right, int(y), RULE, 2)
    draw_line(buf, left, STAFF_TOP - 60, left, STAFF_BOTTOM + 60, RULE, 2)
    draw_line(buf, right, STAFF_TOP - 60, right, STAFF_BOTTOM + 60, RULE, 2)


def draw_note(buf, x, pitch, octave):
    y = note_y(pitch, octave)
    ry = 17
    rx = 21
    for dy in range(-ry, ry + 1):
        for dx in range(-rx, rx + 1):
            if (dx / float(rx)) ** 2 + (dy / float(ry)) ** 2 <= 1.0:
                put(buf, x + dx, int(y) + dy, INK)
    draw_line(buf, x + rx - 2, int(y) - 4, x + rx - 2, int(y) - 74, INK, 3)


def draw_notes(buf, notes):
    left = 150
    right = CANVAS_W - 150
    gap = (right - left) / float(max(1, len(notes) - 1))
    for i, (pitch, octave) in enumerate(notes):
        x = int(round(left + i * gap))
        draw_note(buf, x, pitch, octave)


def draw_text(buf, text, x, y, color, scale=4):
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(buf, cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, color)
        cx += 6 * scale
    return cx


def draw_title(buf):
    draw_text(buf, "YOUR MELODY", 96, 150, INK, scale=6)
    draw_text(buf, "MELODY NO", 96, 210, RULE, scale=4)


def draw_caption(buf, melody_no):
    draw_text(buf, melody_no, 96, 250, ACCENT, scale=6)
    draw_text(buf, "PRELUDE PASS", 96, 700, RULE, scale=4)


def render(melody, melody_no):
    buf = [[BG_TOP for _ in range(CANVAS_W)] for _ in range(CANVAS_H)]
    for y in range(CANVAS_H):
        t = y / float(CANVAS_H - 1)
        for x in range(CANVAS_W):
            buf[y][x] = lerp(BG_TOP, BG_BOTTOM, t)
    fill_rect(buf, 60, 110, CANVAS_W - 60, 780, PAPER)
    draw_staff(buf)
    notes = parse_notes(melody)
    draw_notes(buf, notes)
    draw_title(buf)
    draw_caption(buf, melody_no)
    return buf


def write_png(path, buf):
    raw = bytearray()
    for y in range(CANVAS_H):
        raw.append(0)
        for x in range(CANVAS_W):
            raw.extend(buf[y][x])
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out
    ihdr = struct.pack(">IIBBBBB", CANVAS_W, CANVAS_H, 8, 2, 0, 0, 0)
    png = PNG_SIGNATURE
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    melody, melody_no = read_env()
    os.makedirs("/output", exist_ok=True)
    buf = render(melody, melody_no)
    write_png("/output/entry.png", buf)


if __name__ == "__main__":
    main()
