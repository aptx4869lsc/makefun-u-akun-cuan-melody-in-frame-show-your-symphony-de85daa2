#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

The renderer is fully deterministic: the same environment always produces the
same bytes.  No network access, no reads of /input, and no writes to /bot are
performed; the only file written is /output/entry.png.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Embedded 5x7 bitmap glyphs (font_data.py content inlined so the entry is a
# single self-contained file with no import-time surprises).
# Each glyph is a list of 7 integers, one per row; bit 4 is the leftmost pixel.
# ---------------------------------------------------------------------------

GLYPHS = {
    " ": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x02, 0x04, 0x08, 0x10, 0x10, 0x10],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0F, 0x10, 0x10, 0x10, 0x10, 0x10, 0x0F],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0F, 0x10, 0x10, 0x10, 0x17, 0x11, 0x0F],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
    ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
    ":": [0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
    "?": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04],
    "#": [0x0A, 0x0A, 0x0A, 0x1F, 0x0A, 0x0A, 0x0A],
    "/": [0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10],
}

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024


def new_canvas():
    return bytearray(WIDTH * HEIGHT * 3)


def put_pixel(canvas, x, y, r, g, b):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        idx = (y * WIDTH + x) * 3
        canvas[idx] = r
        canvas[idx + 1] = g
        canvas[idx + 2] = b


def fill_rect(canvas, x0, y0, x1, y1, r, g, b):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(WIDTH - 1, x1)
    y1 = min(HEIGHT - 1, y1)
    for y in range(y0, y1 + 1):
        base = y * WIDTH * 3
        for x in range(x0, x1 + 1):
            i = base + x * 3
            canvas[i] = r
            canvas[i + 1] = g
            canvas[i + 2] = b


def draw_hline(canvas, x0, x1, y, r, g, b, thickness=1):
    for dy in range(thickness):
        yy = y + dy
        if 0 <= yy < HEIGHT:
            base = yy * WIDTH * 3
            for x in range(max(0, x0), min(WIDTH - 1, x1) + 1):
                i = base + x * 3
                canvas[i] = r
                canvas[i + 1] = g
                canvas[i + 2] = b


def draw_vline(canvas, x, y0, y1, r, g, b, thickness=1):
    for dx in range(thickness):
        xx = x + dx
        if 0 <= xx < WIDTH:
            for y in range(max(0, y0), min(HEIGHT - 1, y1) + 1):
                i = (y * WIDTH + xx) * 3
                canvas[i] = r
                canvas[i + 1] = g
                canvas[i + 2] = b


def draw_circle(canvas, cx, cy, radius, r, g, b, fill=True):
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            d = (x - cx) * (x - cx) + (y - cy) * (y - cy)
            if fill:
                if d <= radius * radius:
                    put_pixel(canvas, x, y, r, g, b)
            else:
                if radius * radius - 2 * radius <= d <= radius * radius + 2 * radius:
                    put_pixel(canvas, x, y, r, g, b)


def draw_line(canvas, x0, y0, x1, y1, r, g, b, thickness=1):
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        for ty in range(thickness):
            for tx in range(thickness):
                put_pixel(canvas, x + tx, y + ty, r, g, b)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


# ---------------------------------------------------------------------------
# Text rendering with the embedded 5x7 glyphs (scaled up for legibility)
# ---------------------------------------------------------------------------

def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(canvas, text, x, y, r, g, b, scale=4):
    cx = x
    for ch in text.upper():
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            put_pixel(canvas, cx + col * scale + sx,
                                      y + row * scale + sy, r, g, b)
        cx += 6 * scale
    return cx


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

# Pitch to vertical position on the staff.  Higher pitch sits higher on the
# image (smaller y).  C4 sits on the first ledger line below the treble staff.

NOTE_OFFSETS = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def pitch_to_y(note):
    letter = note[0]
    octave = int(note[1:])
    # MIDI-ish: C4 = 60.  Staff top line (F5) is y=300 in our layout.
    midi = (octave + 1) * 12 + NOTE_OFFSETS[letter]
    # F5 = 77 -> y 300; each semitone is 8 px downward.
    return 300 + (77 - midi) * 8


def draw_staff(canvas, top, bottom, left, right):
    """Five horizontal staff lines, evenly spaced."""
    spacing = (bottom - top) // 4
    for i in range(5):
        y = top + i * spacing
        draw_hline(canvas, left, right, y, 40, 40, 40, thickness=2)


def draw_note(canvas, x, y):
    """A filled note head centred on (x, y) with a stem going up-right."""
    draw_circle(canvas, x, y, 14, 25, 25, 25, fill=True)
    draw_vline(canvas, x + 12, y - 46, y, 25, 25, 25, thickness=3)


def draw_ledger(canvas, x, y, left, right):
    """A short ledger line through a note that sits outside the staff."""
    draw_hline(canvas, left, right, y, 40, 40, 40, thickness=2)


# ---------------------------------------------------------------------------
# PNG encoding (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path, canvas):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    header = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw.extend(canvas[y * stride:(y + 1) * stride])
    idat = zlib.compress(bytes(raw), 9)
    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(chunk(b"IHDR", ihdr))
        fh.write(chunk(b"IDAT", idat))
        fh.write(chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Main render
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    canvas = new_canvas()

    # Background: warm off-white.
    fill_rect(canvas, 0, 0, WIDTH - 1, HEIGHT - 1, 250, 248, 240)

    # Frame border.
    draw_rect(canvas, 40, 40, WIDTH - 41, HEIGHT - 41, 60, 50, 40, thickness=4)

    # Title.
    draw_text(canvas, "YOUR MELODY", 120, 90, 30, 30, 30, scale=6)

    # Staff geometry.
    staff_top = 300
    staff_bottom = staff_top + 4 * 22
    staff_left = 130
    staff_right = WIDTH - 130

    draw_staff(canvas, staff_top, staff_bottom, staff_left, staff_right)

    notes = melody.split()
    if len(notes) > 8:
        notes = notes[:8]
    if len(notes) < 8:
        notes = (notes + ["C4"] * 8)[:8]

    slot = (staff_right - staff_left) // 8
    for i, note in enumerate(notes):
        x = staff_left + slot * i + slot // 2
        y = pitch_to_y(note)
        # Ledger lines for notes below the staff.
        if y > staff_bottom + 6:
            for ly in range(staff_bottom + 22, y + 1, 22):
                draw_ledger(canvas, x - 22, ly, x - 26, x + 26)
        draw_note(canvas, x, y)

    # Melody No caption.
    caption = "MELODY NO. " + str(melody_no)
    draw_text(canvas, caption, 120, HEIGHT - 160, 30, 30, 30, scale=6)

    return canvas


def draw_rect(canvas, x0, y0, x1, y1, r, g, b, thickness=4):
    draw_hline(canvas, x0, x1, y0, r, g, b, thickness)
    draw_hline(canvas, x0, x1, y1, r, g, b, thickness)
    draw_vline(canvas, x0, y0, y1, r, g, b, thickness)
    draw_vline(canvas, x1, y0, y1, r, g, b, thickness)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")

    canvas = render(melody, melody_no)

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    write_png(os.path.join(out_dir, "entry.png"), canvas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
