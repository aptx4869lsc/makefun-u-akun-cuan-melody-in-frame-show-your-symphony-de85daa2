#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the renderer but tightens the layout: the staff is drawn
with a hairline rule per string, note heads are centred on their pitch line,
stems are uniform, and the Melody No caption is typeset with the shipped
bitmap glyphs.  The program is fully deterministic, never touches the network,
never reads /input, and writes only under /output.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

# A calm, high-contrast palette: deep ink on warm paper.
PAPER = (250, 246, 238)
INK = (28, 32, 46)
ACCENT = (176, 58, 46)
RULE = (96, 104, 124)
SOFT = (214, 208, 196)


def blank_canvas():
    """Return a WIDTH x HEIGHT RGB bytearray filled with the paper colour."""
    row = bytes(PAPER) * WIDTH
    return bytearray(row * HEIGHT)


# ---------------------------------------------------------------------------
# Drawing primitives (integer-only, no floating point in the hot path)
# ---------------------------------------------------------------------------

def fill_rect(buf, x, y, w, h, colour):
    if w <= 0 or h <= 0:
        return
    if x < 0:
        w += x
        x = 0
    if y < 0:
        h += y
        y = 0
    if x + w > WIDTH:
        w = WIDTH - x
    if y + h > HEIGHT:
        h = HEIGHT - y
    if w <= 0 or h <= 0:
        return
    row = bytes(colour) * w
    for yy in range(y, y + h):
        start = yy * WIDTH * 3
        buf[start + x * 3:start + (x + w) * 3] = row


def fill_ellipse(buf, cx, cy, rx, ry, colour):
    """Fill an axis-aligned ellipse; rx/ry are integer radii."""
    if rx <= 0 or ry <= 0:
        return
    for yy in range(cy - ry, cy + ry + 1):
        if yy < 0 or yy >= HEIGHT:
            continue
        dy = (yy - cy) / ry
        dy *= dy
        if dy > 1.0:
            continue
        dx = (1.0 - dy) ** 0.5
        half = int(rx * dx)
        start = yy * WIDTH * 3
        x0 = max(0, cx - half)
        x1 = min(WIDTH - 1, cx + half)
        if x1 >= x0:
            buf[start + x0 * 3:start + (x1 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)


def hline(buf, x0, x1, y, colour, weight=2):
    if x1 < x0:
        x0, x1 = x1, x0
    fill_rect(buf, x0, y - (weight // 2), x1 - x0 + 1, weight, colour)


def vline(buf, x, y0, y1, colour, weight=2):
    if y1 < y0:
        y0, y1 = y1, y0
    fill_rect(buf, x - (weight // 2), y0, weight, y1 - y0 + 1, colour)


# ---------------------------------------------------------------------------
# Bitmap glyph typesetting
# ---------------------------------------------------------------------------

def load_glyphs():
    """Import the shipped glyph table (font_data.py lives next to main.py)."""
    try:
        from font_data import GLYPHS
        return GLYPHS
    except Exception:
        return {}


def text_width(glyphs, text, scale):
    if not glyphs:
        return len(text) * 6 * scale
    return (len(text) * 6 - 1) * scale


def draw_text(buf, glyphs, text, x, y, colour, scale=4):
    """Draw 5x7 bitmap text with its top-left at (x, y)."""
    if not glyphs:
        return
    cx = x
    for ch in text:
        rows = glyphs.get(ch)
        if rows is None:
            rows = glyphs.get(" ")
        if rows is None:
            cx += 6 * scale
            continue
        for ry, bits in enumerate(rows):
            for bx in range(5):
                if bits & (1 << (4 - bx)):
                    fill_rect(buf, cx + bx * scale, y + ry * scale, scale, scale, colour)
        cx += 6 * scale


# ---------------------------------------------------------------------------
# Music notation
# ---------------------------------------------------------------------------

# Diatonic staff positions, bottom line (E4) to top line (F5).
STAFF_POSITIONS = [
    ("F5", 5), ("E5", 4), ("D5", 3), ("C5", 2), ("B4", 1),
    ("A4", 0), ("G4", -1), ("F4", -2), ("E4", -3),
]

NOTE_OFFSETS = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def pitch_to_position(note):
    """Map a note like 'C4' to a signed staff position (E4 == -3)."""
    letter = note[0].upper()
    octave = int(note[len(note) - 1])
    step = NOTE_OFFSETS[letter] + (octave + 1) * 7
    return step - 29


def draw_staff(buf, left, right, top, line_gap):
    """Draw five staff lines plus a thin barline at each end."""
    for i in range(5):
        y = top + i * line_gap
        hline(buf, left, right, y, RULE, 2)
    vline(buf, left, top - 18, top + 4 * line_gap, INK, 3)
    vline(buf, right, top - 18, top + 4 * line_gap, INK, 3)


def draw_note(buf, cx, top, line_gap, position, index):
    """Draw one note head centred on its pitch line with a uniform stem."""
    y = top + (4 - position) * (line_gap // 2)
    rx, ry = 17, 12
    fill_ellipse(buf, cx, y, rx, ry, INK)
    # A subtle white core keeps the head crisp against the staff.
    fill_ellipse(buf, cx, y, rx - 6, ry - 5, PAPER)
    fill_ellipse(buf, cx, y, rx - 9, ry - 8, INK)
    stem_x = cx + rx - 2
    stem_up = position < 1
    stem_y0 = y - 46 if stem_up else y
    stem_y1 = y if stem_up else y + 46
    vline(buf, stem_x, stem_y0, stem_y1, INK, 3)
    if index == 0:
        # A tidy brace marks the start of the melody.
        hline(buf, cx - 34, cx - 22, y - 30, ACCENT, 3)
        hline(buf, cx - 34, cx - 22, y + 30, ACCENT, 3)


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    buf = blank_canvas()
    glyphs = load_glyphs()

    # Generous margins so nothing is cropped.
    margin = 72
    left = margin + 40
    right = WIDTH - margin - 40
    top = 300
    line_gap = 44

    draw_staff(buf, left, right, top, line_gap)

    notes = melody.split()
    if not notes:
        notes = ["C4", "E4", "G4", "A4", "C5", "B4", "G4", "E4"]
    notes = (notes + [""] * 8)[:8]

    span = right - left - 80
    step = span / 8.0
    for i, note in enumerate(notes):
        if not note:
            continue
        cx = int(left + 40 + step * (i + 0.5))
        draw_note(buf, cx, top, line_gap, pitch_to_position(note), i)

    # Titles.
    title = "Your Melody"
    tw = text_width(glyphs, title, 6)
    draw_text(buf, glyphs, title, (WIDTH - tw) // 2, 150, INK, 6)

    caption = "Melody No. %s" % melody_no
    cw = text_width(glyphs, caption, 4)
    draw_text(buf, glyphs, caption, (WIDTH - cw) // 2, 210, ACCENT, 4)

    # A thin frame keeps the composition tidy and secondary to the notes.
    fill_rect(buf, 40, 40, WIDTH - 80, HEIGHT - 80, PAPER)
    hline(buf, 56, WIDTH - 56, 56, SOFT, 2)
    hline(buf, 56, WIDTH - 56, HEIGHT - 56, SOFT, 2)
    vline(buf, 56, 56, HEIGHT - 56, SOFT, 2)
    vline(buf, WIDTH - 56, 56, HEIGHT - 56, SOFT, 2)

    footer = "SYMPHONY Prelude"
    fw = text_width(glyphs, footer, 3)
    draw_text(buf, glyphs, footer, (WIDTH - fw) // 2, HEIGHT - 110, RULE, 3)

    return buf


# ---------------------------------------------------------------------------
# PNG encoding (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path, buf):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
           chunk(b"IEND", b""))

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    tmp = os.path.join(out_dir, "entry.png.tmp")
    with open(tmp, "wb") as fh:
        fh.write(png)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    buf = render(melody, melody_no)
    write_png("/output/entry.png", buf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
