#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs in font_data.py so the Pass number is crisp at any size.
"""

import os
import struct
import zlib

from font_data import GLYPHS

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

BG = (250, 248, 244)          # warm paper
INK = (28, 32, 40)            # near-black ink
ACCENT = (150, 60, 50)        # muted crimson for the Pass number
RULE = (60, 66, 78)           # staff lines
NOTE_FILL = (24, 28, 36)
NOTE_EDGE = (10, 12, 16)


def _blank():
    return bytearray(bytes(BG) * (WIDTH * HEIGHT))


def _put(px, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        px[i:i + 3] = bytes(color)


def _fill_rect(px, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        base = y * WIDTH * 3
        for x in range(max(0, x0), min(WIDTH, x1)):
            px[base + x * 3:base + x * 3 + 3] = bytes(color)


def _hline(px, x0, x1, y, color, weight=2):
    for dy in range(weight):
        _fill_rect(px, x0, y + dy, x1, y + dy + 1, color)


def _vline(px, x, y0, y1, color, weight=2):
    for dx in range(weight):
        _fill_rect(px, x + dx, y0, x + dx + 1, y1, color)


def _disc(px, cx, cy, r, fill, edge=None, edge_w=2):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= r * r:
                if edge and d2 > (r - edge_w) ** 2:
                    _put(px, x, y, edge)
                else:
                    _put(px, x, y, fill)


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

# Diatonic staff positions: index 0 is the top line, increasing downward.
# We map a note name to a vertical offset in pixels from the top staff line.

NOTE_OFFSETS = {
    "C4": 9, "D4": 8, "E4": 7, "F4": 6, "G4": 5,
    "A4": 4, "B4": 3, "C5": 2, "D5": 1, "E5": 0,
}


def note_offset(name):
    """Vertical pixel offset of a note head centre from the top staff line."""
    if name in NOTE_OFFSETS:
        return NOTE_OFFSETS[name]
    # Fall back: derive from letter + octave for unknown spellings.
    letter = name[0].upper() if name else "C"
    scale = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
    step = scale.get(letter, 2)
    octave = 4
    for ch in name:
        if ch.isdigit():
            octave = int(ch)
            break
    return 9 - (step + (octave - 4) * 7)


# ---------------------------------------------------------------------------
# Text rendering with the 5x7 bitmap glyphs
# ---------------------------------------------------------------------------

def _glyph(ch):
    return GLYPHS.get(ch, GLYPHS[" "])


def draw_text(px, x, y, text, scale=4, color=INK, spacing=1):
    """Draw text at pixel (x, y) top-left using 5x7 glyphs."""
    cx = x
    for ch in text:
        rows = _glyph(ch)
        for ry, row in enumerate(rows):
            for bx in range(5):
                if row & (1 << (4 - bx)):
                    _fill_rect(
                        px,
                        cx + bx * scale,
                        y + ry * scale,
                        cx + (bx + 1) * scale,
                        y + (ry + 1) * scale,
                        color,
                    )
        cx += (5 + spacing) * scale
    return cx - x


def text_width(text, scale=4, spacing=1):
    return len(text) * (5 + spacing) * scale


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    chunk = tag + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(
        ">I", zlib.crc32(chunk) & 0xFFFFFFFF
    )


def write_png(path, px):
    raw = bytearray()
    stride = WIDTH * 3
    for y in range(HEIGHT):
        raw.append(0)  # filter type 0
        raw += px[y * stride:(y + 1) * stride]

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    px = _blank()

    # Outer frame: a thin double border for a composed, deliberate look.
    _fill_rect(px, 0, 0, WIDTH, 6, INK)
    _fill_rect(px, 0, HEIGHT - 6, WIDTH, HEIGHT, INK)
    _fill_rect(px, 0, 0, 6, HEIGHT, INK)
    _fill_rect(px, WIDTH - 6, 0, WIDTH, HEIGHT, INK)
    _fill_rect(px, 22, 22, WIDTH - 22, HEIGHT - 22, (238, 234, 226))

    # Title block.
    title = "YOUR MELODY"
    tw = text_width(title, scale=6)
    draw_text(px, (WIDTH - tw) // 2, 64, title, scale=6, color=INK)

    subtitle = "SYMPHONY PRELUDE"
    sw = text_width(subtitle, scale=3)
    draw_text(px, (WIDTH - sw) // 2, 118, subtitle, scale=3, color=(90, 96, 108))

    # Staff geometry.
    staff_left = 96
    staff_right = WIDTH - 96
    staff_top = 300
    line_gap = 34
    line_count = 5

    # Five staff lines.
    for i in range(line_count):
        y = staff_top + i * line_gap
        _hline(px, staff_left, staff_right, y, RULE, weight=2)

    # Barline at the start and end of the melody.
    _vline(px, staff_left, staff_top, staff_top + 4 * line_gap, INK, weight=3)
    _vline(px, staff_right, staff_top, staff_top + 4 * line_gap, INK, weight=3)

    # Eight notes, evenly spaced across the staff.
    notes = melody.split()
    if not notes:
        notes = ["C4"] * 8
    notes = notes[:8]
    while len(notes) < 8:
        notes.append(notes[-1])

    span = staff_right - staff_left - 80
    step = span / 7.0
    head_r = 17
    stem_h = 74

    for i, name in enumerate(notes):
        cx = int(staff_left + 40 + i * step)
        cy = staff_top + note_offset(name) * (line_gap / 2.0)

        # Ledger lines for notes outside the staff.
        top_line = staff_top
        bottom_line = staff_top + 4 * line_gap
        if cy < top_line - 2:
            for ly in range(int(top_line - line_gap), int(top_line) + 1, int(line_gap)):
                if ly < cy:
                    _hline(px, cx - head_r - 6, cx + head_r + 6, ly, RULE, weight=2)
        if cy > bottom_line + 2:
            for ly in range(int(bottom_line + line_gap), int(bottom_line) + 1, -int(line_gap)):
                if ly > cy:
                    _hline(px, cx - head_r - 6, cx + head_r + 6, ly, RULE, weight=2)

        # Note head: an ellipse-ish disc centred on the pitch.
        _disc(px, cx, cy, head_r, NOTE_FILL, edge=NOTE_EDGE, edge_w=2)
        # Hollow centre for a printed-note look.
        _disc(px, cx, cy, head_r - 6, BG)

        # Stem: uniform length, on the right side, going up.
        stem_x = cx + head_r - 1
        _vline(px, stem_x, cy - stem_h, cy, INK, weight=3)

        # Small pitch label under the staff for legibility.
        label = name
        lw = text_width(label, scale=2)
        draw_text(px, cx - lw // 2, staff_top + 4 * line_gap + 40, label,
                  scale=2, color=(96, 102, 114))

    # Melody No caption: the Prelude Pass number, prominent and legible.
    caption = "Melody No"
    cap_w = text_width(caption, scale=4)
    draw_text(px, (WIDTH - cap_w) // 2, staff_top + 4 * line_gap + 108,
              caption, scale=4, color=INK)

    no_text = str(melody_no)
    no_w = text_width(no_text, scale=8)
    draw_text(px, (WIDTH - no_w) // 2, staff_top + 4 * line_gap + 150,
              no_text, scale=8, color=ACCENT)

    # Footer rule and credit line.
    _hline(px, 96, WIDTH - 96, HEIGHT - 96, (190, 186, 178), weight=1)
    footer = "SYMPHONY PRELUDE  ·  YOUR MELODY SECTION"
    fw = text_width(footer, scale=2)
    draw_text(px, (WIDTH - fw) // 2, HEIGHT - 76, footer, scale=2,
              color=(120, 124, 134))

    return px


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")

    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    px = render(melody, melody_no)
    write_png(out_path, px)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
