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
PAPER = (255, 255, 255)
INK = (24, 26, 32)
ACCENT = (176, 58, 46)
RULE = (96, 96, 104)

# Five-line staff geometry (treble clef region, drawn as plain rules).
STAFF_TOP = 300
STAFF_GAP = 34
STAFF_LINES = 5
STAFF_LEFT = 96
STAFF_RIGHT = 928

# Vertical positions of each pitch letter on the staff, in half-line units
# above the bottom line.  C4 sits below the staff, so we extend the staff
# drawing range to cover the full melody.
PITCH_OFFSET = {
    "C": -2,
    "D": -1,
    "E": 0,
    "F": 1,
    "G": 2,
    "A": 3,
    "B": 4,
}

NOTE_RADIUS = 17
STEM_HEIGHT = 74


def pitch_to_y(note):
    """Map a note like 'C4' to a pixel y on the staff."""
    letter = note[0]
    octave = int(note[1])
    # Treble staff: E4 is the bottom line.  Each letter step is half a line.
    steps = PITCH_OFFSET[letter] + (octave - 4) * 7
    bottom_line_y = STAFF_TOP + (STAFF_LINES - 1) * STAFF_GAP
    return bottom_line_y - steps * (STAFF_GAP / 2.0)


def draw_line(buf, w, x0, y0, x1, y1, color):
    """Bresenham line into the RGB byte buffer."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= y0 < CANVAS_H and 0 <= x0 < CANVAS_W:
            base = (y0 * CANVAS_W + x0) * 3
            buf[base] = color[0]
            buf[base + 1] = color[1]
            buf[base + 2] = color[2]
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_rect(buf, x, y, w, h, color):
    for yy in range(max(0, y), min(CANVAS_H, y + h)):
        for xx in range(max(0, x), min(CANVAS_W, x + w)):
            base = (yy * CANVAS_W + xx) * 3
            buf[base] = color[0]
            buf[base + 1] = color[1]
            buf[base + 2] = color[2]


def fill_ellipse(buf, cx, cy, rx, ry, color):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        for xx in range(int(cx - rx), int(cx + rx) + 1):
            dx = (xx - cx) / rx
            dy = (yy - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                if 0 <= yy < CANVAS_H and 0 <= xx < CANVAS_W:
                    base = (yy * CANVAS_W + xx) * 3
                    buf[base] = color[0]
                    buf[base + 1] = color[1]
                    buf[base + 2] = color[2]


def draw_glyph(buf, text, x, y, scale, color):
    """Draw 5x7 bitmap text; returns the width used."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            px = cx + col * scale + sx
                            py = y + row * scale + sy
                            if 0 <= px < CANVAS_W and 0 <= py < CANVAS_H:
                                base = (py * CANVAS_W + px) * 3
                                buf[base] = color[0]
                                buf[base + 1] = color[1]
                                buf[base + 2] = color[2]
        cx += 6 * scale
    return cx - x


def write_png(path, buf):
    """Write an RGB PNG using only zlib and struct."""
    def chunk(tag, data):
        raw = tag + data
        return struct.pack(">I", len(data)) + raw + struct.pack(
            ">I", zlib.crc32(raw) & 0xFFFFFFFF
        )

    header = struct.pack(">IIBBBBB", CANVAS_W, CANVAS_H, 8, 2, 0, 0, 0)
    ihdr = chunk(b"IHDR", header)

    raw = bytearray()
    stride = CANVAS_W * 3
    for row in range(CANVAS_H):
        raw.append(0)
        raw += buf[row * stride:(row + 1) * stride]
    idat = chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    iend = chunk(b"IEND", b"")

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(ihdr)
        fh.write(idat)
        fh.write(iend)


def render(melody, melody_no):
    buf = bytearray(CANVAS_W * CANVAS_H * 3)
    fill_rect(buf, 0, 0, CANVAS_W, CANVAS_H, BG)

    # Paper panel with a tidy border.
    panel = (64, 96, CANVAS_W - 64, CANVAS_H - 96)
    fill_rect(buf, panel[0], panel[1], panel[2] - panel[0], panel[3] - panel[1], PAPER)
    draw_line(buf, CANVAS_W, panel[0], panel[1], panel[0], panel[3], INK)
    draw_line(buf, CANVAS_W, panel[0], panel[3], panel[2], panel[3], INK)
    draw_line(buf, CANVAS_W, panel[2], panel[1], panel[2], panel[3], INK)
    draw_line(buf, CANVAS_W, panel[0], panel[1], panel[2], panel[1], INK)

    # Title.
    draw_glyph(buf, "YOUR MELODY", 120, 150, 6, INK)
    draw_glyph(buf, "SYMPHONY PRELUDE", 120, 210, 3, RULE)

    # Staff rules.
    bottom_line_y = STAFF_TOP + (STAFF_LINES - 1) * STAFF_GAP
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * STAFF_GAP
        draw_line(buf, CANVAS_W, STAFF_LEFT, y, STAFF_RIGHT, y, RULE)

    # Ledger lines for notes that fall outside the staff.
    notes = melody.split()
    slot_w = (STAFF_RIGHT - STAFF_LEFT - 40) / float(len(notes))
    for idx, note in enumerate(notes):
        cx = STAFF_LEFT + 20 + slot_w * idx + slot_w / 2.0
        y = pitch_to_y(note)
        if y > bottom_line_y + STAFF_GAP * 0.5:
            for ly in [bottom_line_y + STAFF_GAP, bottom_line_y + 2 * STAFF_GAP]:
                if ly <= y + NOTE_RADIUS:
                    draw_line(buf, CANVAS_W, cx - NOTE_RADIUS - 6, ly,
                              cx + NOTE_RADIUS + 6, ly, RULE)
        if y < STAFF_TOP - STAFF_GAP * 0.5:
            for ly in [STAFF_TOP - STAFF_GAP, STAFF_TOP - 2 * STAFF_GAP]:
                if ly >= y - NOTE_RADIUS:
                    draw_line(buf, CANVAS_W, cx - NOTE_RADIUS - 6, ly,
                              cx + NOTE_RADIUS + 6, ly, RULE)

    # Note heads, stems and letters.
    for idx, note in enumerate(notes):
        cx = STAFF_LEFT + 20 + slot_w * idx + slot_w / 2.0
        y = pitch_to_y(note)
        fill_ellipse(buf, cx, y, NOTE_RADIUS, NOTE_RADIUS * 0.82, INK)
        stem_x = cx + NOTE_RADIUS - 2
        draw_line(buf, CANVAS_W, stem_x, y - 2, stem_x, y - STEM_HEIGHT, INK)
        draw_glyph(buf, note, int(cx - 9), int(y - NOTE_RADIUS - 34), 2, ACCENT)

    # Melody No caption.
    draw_glyph(buf, "MELODY NO", 120, 700, 4, INK)
    draw_glyph(buf, str(melody_no), 120, 760, 8, ACCENT)

    # Footer note.
    draw_glyph(buf, "EIGHT NOTES", 120, 880, 3, RULE)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    write_png(OUTPUT_PATH, buf)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    render(melody, melody_no)


if __name__ == "__main__":
    main()
