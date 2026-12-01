#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.
"""

import os
import struct
import zlib

from font_data import glyph_for

WIDTH = 1024
HEIGHT = 1024

PAPER = (250, 248, 242)
INK = (28, 32, 44)
ACCENT = (150, 42, 42)
RULE = (196, 188, 172)
NOTE_HEAD = (24, 28, 40)
NOTE_STEM = (24, 28, 40)


def parse_melody(raw):
    """Parse the MELODY env value into a list of (letter, octave) tuples."""
    notes = []
    for token in raw.replace(",", " ").split():
        token = token.strip().upper()
        if not token:
            continue
        letter = token[0]
        octave = int(token[1:]) if len(token) > 1 else 4
        notes.append((letter, octave))
    return notes


def pitch_y(letter, octave):
    """Map a note to a vertical staff position (row index, top to bottom)."""
    semitone = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]
    diatonic = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}[letter]
    midi = 12 * (octave + 1) + semitone
    base = 12 * (4 + 1) + 0
    steps = (midi - base) * 7 // 12 + (0 - diatonic)
    return steps


def draw_text(canvas, text, x, y, scale=4, color=INK):
    """Blit 5x7 bitmap text onto the canvas."""
    for i, ch in enumerate(text):
        glyph = glyph_for(ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    px = x + i * 6 * scale + col * scale
                    py = y + row * scale
                    fill_rect(canvas, px, py, scale, scale, color)


def fill_rect(canvas, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(WIDTH, x + w)
    y1 = min(HEIGHT, y + h)
    for yy in range(y0, y1):
        row_start = yy * WIDTH
        for xx in range(x0, x1):
            canvas[row_start + xx] = color


def fill_ellipse(canvas, cx, cy, rx, ry, color):
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                dx = (xx - cx) / rx
                dy = (yy - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    canvas[yy * WIDTH + xx] = color


def draw_hline(canvas, x0, x1, y, color, weight=3):
    fill_rect(canvas, x0, y, x1 - x0, weight, color)


def draw_vline(canvas, x, y0, y1, color, weight=3):
    fill_rect(canvas, x, y0, weight, y1 - y0, color)


def render(notes, melody_no):
    canvas = bytearray(WIDTH * HEIGHT * 3)
    for i in range(WIDTH * HEIGHT):
        canvas[i * 3] = PAPER[0]
        canvas[i * 3 + 1] = PAPER[1]
        canvas[i * 3 + 2] = PAPER[2]

    margin = 72
    title_y = 96
    draw_text(canvas, "YOUR MELODY", margin, title_y, scale=6, color=INK)
    draw_text(canvas, "SYMPHONY PRELUDE", margin, title_y + 64, scale=3, color=ACCENT)

    label_y = 288
    draw_text(canvas, "MELODY NO", margin, label_y, scale=3, color=INK)
    draw_text(canvas, str(melody_no), margin, label_y + 48, scale=8, color=ACCENT)

    staff_top = 520
    line_gap = 26
    staff_left = margin
    staff_right = WIDTH - margin
    for i in range(5):
        y = staff_top + i * line_gap
        draw_hline(canvas, staff_left, staff_right, y, RULE, weight=3)

    draw_vline(canvas, staff_left, staff_top, staff_top + 4 * line_gap, RULE, weight=3)
    draw_vline(canvas, staff_right - 3, staff_top, staff_top + 4 * line_gap, RULE, weight=3)

    note_count = len(notes)
    if note_count == 0:
        note_count = 8
    span = staff_right - staff_left - 80
    step = span // max(1, note_count - 1) if note_count > 1 else 0
    if step == 0:
        step = span // note_count

    for idx, (letter, octave) in enumerate(notes[:8]):
        if idx == 0:
            cx = staff_left + 40
        elif idx == note_count - 1:
            cx = staff_right - 40
        else:
            cx = staff_left + 40 + idx * step
        steps = pitch_y(letter, octave)
        cy = staff_top + 2 * line_gap - steps * (line_gap // 2)

        if letter in ("C", "D", "E", "F", "G", "A", "B"):
            pass
        if letter == "C" and octave == 4:
            pass
        fill_ellipse(canvas, cx, cy, 22, 16, NOTE_HEAD)
        stem_up = steps < 4
        if stem_up:
            draw_vline(canvas, cx + 18, cy - 78, cy, NOTE_STEM, weight=5)
        else:
            draw_vline(canvas, cx - 22, cy, cy + 78, NOTE_STEM, weight=5)

        label_x = cx - 12
        label_y_note = staff_top + 5 * line_gap + 24
        draw_text(canvas, letter + str(octave), label_x, label_y_note, scale=3, color=INK)

    footer_y = HEIGHT - 96
    draw_hline(canvas, margin, WIDTH - margin, footer_y - 28, RULE, weight=2)
    draw_text(canvas, "EIGHT NOTES  |  MELODY NO " + str(melody_no), margin, footer_y, scale=3, color=INK)

    return canvas


def write_png(path, canvas):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw.extend(canvas[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    melody_raw = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    notes = parse_melody(melody_raw)
    canvas = render(notes, melody_no)
    write_png("/output/entry.png", canvas)


if __name__ == "__main__":
    main()
