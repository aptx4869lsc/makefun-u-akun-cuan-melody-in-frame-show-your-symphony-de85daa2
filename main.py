#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
shipped 5x7 bitmap glyphs so the image stays fully deterministic.
"""

import os
import struct
import zlib

from font_data import GLYPHS

WIDTH = 1024
HEIGHT = 1024

PITCHES = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}

# Staff geometry: five horizontal lines, top line at y=300, 24px apart.
STAFF_TOP = 300
STAFF_STEP = 24
STAFF_LINES = 5

# Note head geometry.
HEAD_W = 26
HEAD_H = 20
STEM_H = 96
STEM_W = 4

# Layout margins.
LEFT = 96
RIGHT = 928
TOP_Y = 96
CAPTION_Y = 760


def parse_notes(raw):
    """Parse the MELODY string into a list of (letter, octave) pairs."""
    notes = []
    for token in raw.replace(",", " ").split():
        token = token.strip().upper()
        if len(token) < 2:
            continue
        letter = token[0]
        if letter not in PITCHES:
            continue
        octave = int(token[1:])
        notes.append((letter, octave))
    return notes


def pitch_y(letter, octave):
    """Map a note to a y coordinate on the staff.

    Middle C (C4) sits one ledger line below the bottom staff line; each
    diatonic step moves up by STAFF_STEP / 2.
    """
    steps = PITCHES[letter] + 7 * (octave - 4)
    # C4 is 10 diatonic steps below the top line (E4).
    return STAFF_TOP + (10 + steps) * (STAFF_STEP / 2)


def draw_line(img, x0, y0, x1, y1, colour):
    """Plot a one-pixel-thick line using integer Bresenham."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < WIDTH and 0 <= y0 < HEIGHT:
            img[y0 * WIDTH + x0] = colour
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_rect(img, x, y, w, h, colour):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                img[yy * WIDTH + xx] = colour


def draw_ellipse(img, cx, cy, rx, ry, colour):
    """Fill an axis-aligned ellipse with integer arithmetic."""
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            dx = (xx - cx) / rx
            dy = (yy - cy) / ry
            if dx * dx + dy * dy <= 1.0:
                if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                    img[yy * WIDTH + xx] = colour


def draw_text(img, x, y, text, colour, scale=2):
    """Typeset text with the shipped 5x7 glyphs; returns the advanced x."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            px = cx + col * scale + sx
                            py = y + row * scale + sy
                            if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                                img[py * WIDTH + px] = colour
        cx += 6 * scale
    return cx


def render(melody, melody_no):
    """Render the entry image and return raw RGB bytes."""
    img = bytearray(WIDTH * HEIGHT * 3)

    background = (250, 249, 244)
    ink = (24, 26, 32)
    accent = (150, 60, 60)
    hair = (120, 122, 130)

    # Paper background.
    for i in range(0, len(img), 3):
        img[i] = background[0]
        img[i + 1] = background[1]
        img[i + 2] = background[2]

    # Frame: a thin double border, tidy and secondary.
    draw_rect(img, 40, 40, WIDTH - 80, HEIGHT - 80, background)
    draw_rect(img, 48, 48, WIDTH - 96, HEIGHT - 96, background)
    draw_line(img, 56, 56, WIDTH - 56, 56, hair)
    draw_line(img, 56, HEIGHT - 56, WIDTH - 56, HEIGHT - 56, hair)
    draw_line(img, 56, 56, 56, HEIGHT - 56, hair)
    draw_line(img, WIDTH - 56, 56, WIDTH - 56, HEIGHT - 56, hair)

    # Title.
    draw_text(img, LEFT, TOP_Y, "YOUR MELODY", ink, scale=3)
    draw_text(img, LEFT, TOP_Y + 44, "SYMPHONY PRELUDE", accent, scale=2)

    # Staff lines.
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * STAFF_STEP
        draw_line(img, LEFT, int(y), RIGHT, int(y), ink)

    # Notes.
    notes = parse_notes(melody)
    if not notes:
        notes = [("C", 4)] * 8
    span = RIGHT - LEFT
    step = span / max(len(notes) - 1, 1)
    for index, (letter, octave) in enumerate(notes):
        cx = int(LEFT + index * step)
        cy = int(pitch_y(letter, octave))
        draw_ellipse(img, cx, cy, HEAD_W // 2, HEAD_H // 2, ink)
        draw_rect(img, cx + HEAD_W // 2 - 1, cy - STEM_H, STEM_W, STEM_H, ink)
        draw_text(img, cx - 8, cy + 28, letter + str(octave), hair, scale=1)

    # Ledger line for middle C when needed.
    for index, (letter, octave) in enumerate(notes):
        if letter == "C" and octave == 4:
            cx = int(LEFT + index * step)
            draw_line(img, cx - 22, int(pitch_y("C", 4)), cx + 22, int(pitch_y("C", 4)), ink)

    # Melody No caption.
    draw_text(img, LEFT, CAPTION_Y, "MELODY NO:", ink, scale=2)
    draw_text(img, LEFT + 220, CAPTION_Y, str(melody_no), accent, scale=3)
    draw_text(img, LEFT, CAPTION_Y + 56, "PRELUDE PASS", hair, scale=2)

    return img


def write_png(path, img):
    """Write an uncompressed 8-bit RGB PNG."""
    def chunk(tag, data):
        raw = tag + data
        return struct.pack(">I", len(data)) + raw + struct.pack(
            ">I", zlib.crc32(raw) & 0xFFFFFFFF)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    lines = []
    for y in range(HEIGHT):
        line = bytearray()
        line.append(0)  # filter type 0
        line.extend(img[y * WIDTH * 3:(y + 1) * WIDTH * 3])
        lines.append(bytes(line))
    idat = zlib.compress(b"".join(lines), 9)
    with open(path, "wb") as handle:
        handle.write(signature)
        handle.write(chunk(b"IHDR", ihdr))
        handle.write(chunk(b"IDAT", idat))
        handle.write(chunk(b"IEND", b""))


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    img = render(melody, melody_no)
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), img)


if __name__ == "__main__":
    main()
