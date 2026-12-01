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

from font_data import GLYPHS

WIDTH = 1024
HEIGHT = 1024

WHITE = (255, 255, 255)
PAPER = (250, 248, 244)
INK = (24, 26, 32)
ACCENT = (150, 60, 60)
RULE = (210, 205, 196)


def parse_melody(raw):
    """Parse the MELODY env value into a list of (letter, octave) pairs."""
    notes = []
    for token in raw.replace(",", " ").split():
        token = token.strip()
        if not token:
            continue
        letter = token[0].upper()
        octave = token[1:]
        if octave.isdigit():
            notes.append((letter, int(octave)))
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    return notes


def draw_text(canvas, text, x, y, scale, color):
    """Blit 5x7 bitmap glyphs onto the canvas; returns the next x offset."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            glyph = GLYPHS[" "]
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    px = cx + col * scale
                    py = y + row * scale
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        canvas[py * WIDTH + px] = color
        cx += 6 * scale
    return cx


def draw_line(canvas, x0, y0, x1, y1, color):
    """Bresenham line on the canvas."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < WIDTH and 0 <= y0 < HEIGHT:
            canvas[y0 * WIDTH + x0] = color
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_rect(canvas, x0, y0, x1, y1, color):
    draw_line(canvas, x0, y0, x1, y0, color)
    draw_line(canvas, x1, y0, x1, y1, color)
    draw_line(canvas, x1, y1, x0, y1, color)
    draw_line(canvas, x0, y1, x0, y0, color)


def draw_note(canvas, cx, base_y, letter, octave, scale, color):
    """Draw one note: a filled notehead, a stem, and an accidental if needed."""
    head_w = 7 * scale
    head_h = 5 * scale
    head_x = cx - head_w // 2
    head_y = base_y - head_h // 2
    for py in range(head_y, head_y + head_h):
        for px in range(head_x, head_x + head_w):
            if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                canvas[py * WIDTH + px] = color
    stem_x = head_x + head_w - 2 * scale
    draw_line(canvas, stem_x, head_y, stem_x, head_y - 22 * scale, color)
    if letter == "F":
        draw_line(canvas, stem_x, head_y - 22 * scale, stem_x + 8 * scale, head_y - 22 * scale, color)
    if letter in ("C",) and octave >= 4:
        draw_line(canvas, head_x - 2 * scale, head_y, head_x - 2 * scale, head_y - 14 * scale, color)
        draw_line(canvas, head_x - 2 * scale, head_y - 14 * scale, head_x + 2 * scale, head_y - 14 * scale, color)


def render(melody, melody_no):
    """Render the full 1024x1024 canvas as a flat RGB bytearray."""
    canvas = bytearray(WIDTH * HEIGHT * 3)
    for i in range(WIDTH * HEIGHT):
        canvas[i * 3] = PAPER[0]
        canvas[i * 3 + 1] = PAPER[1]
        canvas[i * 3 + 2] = PAPER[2]

    draw_rect(canvas, 48, 48, WIDTH - 48, HEIGHT - 48, RULE)
    draw_rect(canvas, 56, 56, WIDTH - 56, HEIGHT - 56, RULE)

    draw_text(canvas, "YOUR MELODY", 96, 120, 6, INK)
    draw_text(canvas, "SYMPHONY PRELUDE", 96, 176, 4, ACCENT)

    draw_text(canvas, "Melody No", 96, 300, 5, INK)
    draw_text(canvas, str(melody_no), 300, 296, 8, ACCENT)

    staff_y = 520
    for i in range(5):
        draw_line(canvas, 120, staff_y + i * 28, WIDTH - 120, staff_y + i * 28, INK)

    scale = 3
    spacing = 100
    start_x = 150
    for index, (letter, octave) in enumerate(melody):
        cx = start_x + index * spacing
        draw_note(canvas, cx, staff_y + 2 * 28, letter, octave, scale, INK)

    draw_text(canvas, "eight notes", 96, 760, 4, RULE)
    draw_text(canvas, "Prelude Pass %s" % melody_no, 96, 900, 4, ACCENT)
    return canvas


def write_png(path, canvas):
    """Write an uncompressed-ish RGB PNG using zlib for the IDAT stream."""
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
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = int(os.environ.get("MELODY_NO", "142"))
    canvas = render(melody, melody_no)
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), canvas)


if __name__ == "__main__":
    main()
