#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
shipped 5x7 bitmap font at a size that stays legible at 1024x1024.
"""

import os
import struct
import zlib

from font_data import GLYPHS

OUTPUT_PATH = "/output/entry.png"
CANVAS_SIZE = 1024

# Staff geometry (canvas pixels). Five lines, evenly spaced.
STAFF_LEFT = 96
STAFF_RIGHT = 928
STAFF_TOP = 300
STAFF_LINE_GAP = 44
STAFF_LINES = 5

# Note head geometry.
NOTE_RADIUS = 26
NOTE_SPACING = (STAFF_RIGHT - STAFF_LEFT) // 8
STEM_HEIGHT = 96

# Caption geometry.
CAPTION_TOP = 96
CAPTION_SCALE = 6

PITCHES = {
    "C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4,
    "A4": 5, "B4": 6, "C5": 7, "D5": 8, "E5": 9,
}

# Vertical offset of each pitch from the top staff line, in line gaps.
PITCH_OFFSET = {
    "C4": 4.0, "D4": 3.5, "E4": 3.0, "F4": 2.5, "G4": 2.0,
    "A4": 1.5, "B4": 1.0, "C5": 0.5, "D5": 0.0, "E5": -0.5,
}

BG = (250, 248, 244)
INK = (24, 26, 32)
ACCENT = (150, 60, 60)


def parse_melody(raw):
    """Split the MELODY env value into a list of eight note names."""
    tokens = raw.replace(",", " ").split()
    notes = []
    for token in tokens:
        name = token.strip().upper()
        if name in PITCHES:
            notes.append(name)
    if len(notes) < 8:
        raise ValueError("MELODY must name at least eight notes")
    return notes[:8]


def pitch_y(note):
    """Canvas y of a note head's centre."""
    return STAFF_TOP + PITCH_OFFSET[note] * STAFF_LINE_GAP


def draw_line(img, x0, y0, x1, y1, colour, width=2):
    """Bresenham line into the RGB byte buffer."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= y0 < CANVAS_SIZE and 0 <= x0 < CANVAS_SIZE:
            base = (y0 * CANVAS_SIZE + x0) * 3
            img[base:base + 3] = bytes(colour)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_thick_line(img, x0, y0, x1, y1, colour, width):
    """A line with thickness, drawn as a filled polygon of parallel strokes."""
    dx = x1 - x0
    dy = y1 - y0
    length = max(1, int((dx * dx + dy * dy) ** 0.5))
    nx = -dy / length
    ny = dx / length
    half = width / 2.0
    corners = [
        (x0 + nx * half, y0 + ny * half),
        (x1 + nx * half, y1 + ny * half),
        (x1 - nx * half, y1 - ny * half),
        (x0 - nx * half, y0 - ny * half),
    ]
    min_x = max(0, int(min(p[0] for p in corners)) - 1)
    max_x = min(CANVAS_SIZE - 1, int(max(p[0] for p in corners)) + 1)
    min_y = max(0, int(min(p[1] for p in corners)) - 1)
    max_y = min(CANVAS_SIZE - 1, int(max(p[1] for p in corners)) + 1)
    for yy in range(min_y, max_y + 1):
        for xx in range(min_x, max_x + 1):
            inside = True
            for i in range(4):
                ax, ay = corners[i]
                bx, by = corners[(i + 1) % 4]
                if (xx - ax) * (by - ay) - (yy - ay) * (bx - ax) < 0:
                    inside = False
                    break
            if inside:
                base = (yy * CANVAS_SIZE + xx) * 3
                img[base:base + 3] = bytes(colour)


def draw_ellipse(img, cx, cy, rx, ry, colour):
    """Filled ellipse into the byte buffer."""
    for yy in range(cy - ry, cy + ry + 1):
        if not (0 <= yy < CANVAS_SIZE):
            continue
        for xx in range(cx - rx, cx + rx + 1):
            if not (0 <= xx < CANVAS_SIZE):
                continue
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                base = (yy * CANVAS_SIZE + xx) * 3
                img[base:base + 3] = bytes(colour)


def draw_text(img, text, origin_x, origin_y, colour, scale=CAPTION_SCALE):
    """Typeset text with the shipped 5x7 bitmap glyphs."""
    x = origin_x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            glyph = GLYPHS[" "]
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            px = x + col * scale + sx
                            py = origin_y + row * scale + sy
                            if 0 <= px < CANVAS_SIZE and 0 <= py < CANVAS_SIZE:
                                base = (py * CANVAS_SIZE + px) * 3
                                img[base:base + 3] = bytes(colour)
        x += 6 * scale
    return x


def render(melody, melody_no):
    """Render the entry image and return raw RGB bytes."""
    img = bytearray(bytes(BG) * (CANVAS_SIZE * CANVAS_SIZE))

    # Staff: five hairline rules.
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * STAFF_LINE_GAP
        draw_thick_line(img, STAFF_LEFT, y, STAFF_RIGHT, y, INK, 3)

    # Barline at the end of the staff.
    draw_thick_line(img, STAFF_RIGHT, STAFF_TOP, STAFF_RIGHT,
                    STAFF_TOP + (STAFF_LINES - 1) * STAFF_LINE_GAP, INK, 4)

    # Eight note heads, centred on their pitch line, with uniform stems.
    for index, note in enumerate(melody):
        cx = STAFF_LEFT + NOTE_SPACING * index + NOTE_SPACING // 2
        cy = pitch_y(note)
        draw_ellipse(img, cx, cy, NOTE_RADIUS, int(NOTE_RADIUS * 0.82), INK)
        stem_x = cx + NOTE_RADIUS - 2
        draw_thick_line(img, stem_x, cy, stem_x, cy - STEM_HEIGHT, INK, 3)

    # Caption: label plus the Melody No / Prelude Pass number.
    draw_text(img, "YOUR MELODY", 96, CAPTION_TOP, INK)
    caption = "Melody No. {}".format(melody_no)
    draw_text(img, caption, 96, CAPTION_TOP + 96, ACCENT)

    return img


def write_png(path, rgb):
    """Write an uncompressed-interlaced-free 8-bit RGB PNG."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = CANVAS_SIZE * 3
    for row in range(CANVAS_SIZE):
        raw.append(0)
        raw += rgb[row * stride:(row + 1) * stride]

    ihdr = struct.pack(">IIBBBBB", CANVAS_SIZE, CANVAS_SIZE, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    rgb = render(melody, melody_no)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    write_png(OUTPUT_PATH, rgb)


if __name__ == "__main__":
    main()
