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

OUTPUT_PATH = "/output/entry.png"
CANVAS_SIZE = 1024

# Palette: deep ink background, warm ivory staff, gold accents.
BG = (18, 22, 38)
PAPER = (246, 240, 224)
INK = (28, 32, 48)
GOLD = (212, 175, 55)
SOFT = (150, 160, 180)


# -----------------------------------------------------------------------------
# PNG encoding (stdlib only)
# -----------------------------------------------------------------------------

def _png_chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def write_png(path, width, height, pixels):
    """Write an 8-bit RGB PNG. pixels is a flat list of (r, g, b)."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * stride
        raw.extend(pixels[start:start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", ihdr)
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _png_chunk(b"IEND", b"")

    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# -----------------------------------------------------------------------------
# Drawing helpers
# -----------------------------------------------------------------------------

def make_canvas(width, height, colour):
    return [colour for _ in range(width * height)]


def fill_rect(canvas, width, x, y, w, h, colour):
    if w <= 0 or h <= 0:
        return
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(width, x + w)
    y1 = min(len(canvas) // width, y + h)
    for yy in range(y0, y1):
        start = yy * width + x0
        for xx in range(x0, x1):
            canvas[start + xx] = colour


def draw_hline(canvas, width, x0, x1, y, colour, weight=1):
    fill_rect(canvas, width, x0, y, max(0, x1 - x0), weight, colour)


def draw_vline(canvas, width, x, y0, y1, colour, weight=1):
    fill_rect(canvas, width, x, y0, weight, max(0, y1 - y0), colour)


def draw_circle(canvas, width, cx, cy, radius, colour, thickness=1):
    """Filled circle outline drawn with a simple midpoint algorithm."""
    if radius <= 0:
        return
    for angle in range(0, 360):
        import math
        rad = math.radians(angle)
        px = int(round(cx + radius * math.cos(rad)))
        py = int(round(cy + radius * math.sin(rad)))
        fill_rect(canvas, width, px - thickness // 2, py - thickness // 2,
                  thickness, thickness, colour)


def draw_text(canvas, width, x, y, text, colour, scale=2, spacing=1):
    """Draw 5x7 bitmap glyphs scaled by `scale`, with `spacing` blank columns."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(canvas, width, cx + col * scale, y + row * scale,
                              scale, scale, colour)
        cx += (5 + spacing) * scale
    return cx


def text_width(text, scale=2, spacing=1):
    return len(text) * (5 + spacing) * scale


# -----------------------------------------------------------------------------
# Music notation
# -----------------------------------------------------------------------------

NOTE_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_note(token):
    """Return (letter, octave) for a token like 'C4'."""
    letter = token[0].upper()
    octave = int(token[1:])
    return letter, octave


def note_position(letter, octave):
    """Vertical staff position: 0 is the top line (F5), larger is lower."""
    semitone = NOTE_OFFSETS[letter] + 12 * (octave - 4)
    # F5 sits on the top line; each diatonic step moves one staff slot.
    steps = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}
    return steps[letter] + 7 * (4 - octave) + 6  # shift so F5 == 0


def draw_staff(canvas, width, x0, x1, y_top, line_gap, colour=PAPER):
    for i in range(5):
        y = y_top + i * line_gap
        draw_hline(canvas, width, x0, x1, y, colour, 2)


def draw_note(canvas, width, cx, y_top, line_gap, letter, octave, colour=INK):
    """Draw a whole note: hollow head plus a stem."""
    pos = note_position(letter, octave)
    head_cy = y_top + pos * (line_gap / 2.0)
    head_rx = int(line_gap * 0.95)
    head_ry = int(line_gap * 0.72)
    # Hollow head: outer ellipse filled, inner ellipse cleared.
    for yy in range(int(head_cy - head_ry), int(head_cy + head_ry) + 1):
        for xx in range(int(cx - head_rx), int(cx + head_rx) + 1):
            dx = (xx - cx) / float(head_rx)
            dy = (yy - head_cy) / float(head_ry)
            if dx * dx + dy * dy <= 1.0:
                canvas[yy * width + xx] = colour
    for yy in range(int(head_cy - head_ry * 0.45), int(head_cy + head_ry * 0.45) + 1):
        for xx in range(int(cx - head_rx * 0.45), int(cx + head_rx * 0.45) + 1):
            dx = (xx - cx) / float(head_rx * 0.45)
            dy = (yy - head_cy) / float(head_ry * 0.45)
            if dx * dx + dy * dy <= 1.0:
                canvas[yy * width + xx] = BG
    # Stem on the right side, extending upward.
    stem_x = cx + head_rx - 1
    draw_vline(canvas, width, stem_x, int(head_cy - line_gap * 3.2),
               int(head_cy), colour, 2)


def draw_brace(canvas, width, x, y_top, y_bottom, colour=PAPER):
    """A simple vertical brace bar to the left of the staff."""
    draw_vline(canvas, width, x, y_top, y_bottom, colour, 3)


# -----------------------------------------------------------------------------
# Entry rendering
# -----------------------------------------------------------------------------

def render(melody, melody_no):
    size = CANVAS_SIZE
    canvas = make_canvas(size, size, BG)

    margin = 64
    inner = size - margin * 2

    # Outer frame and inner hairline frame.
    draw_rect = lambda: None
    fill_rect(canvas, size, margin, margin, inner, inner, (28, 34, 56))
    draw_rect_frame(canvas, size, margin, margin, inner, inner, GOLD, 3)
    draw_rect_frame(canvas, size, margin + 14, margin + 14,
                    inner - 28, inner - 28, SOFT, 1)

    # Title.
    title = "YOUR MELODY"
    title_scale = 4
    title_w = text_width(title, title_scale)
    draw_text(canvas, size, (size - title_w) // 2, margin + 44, title,
              PAPER, title_scale)

    subtitle = "SYMPHONY PRELUDE"
    sub_w = text_width(subtitle, 2)
    draw_text(canvas, size, (size - sub_w) // 2, margin + 104, subtitle,
              GOLD, 2)

    # Staff geometry.
    staff_x0 = margin + 96
    staff_x1 = size - margin - 96
    staff_y_top = 300
    line_gap = 34
    draw_staff(canvas, size, staff_x0, staff_x1, staff_y_top, line_gap)

    # Clef marker (a simple brace plus a reference line).
    draw_brace(canvas, size, staff_x0 - 26, staff_y_top,
               staff_y_top + 4 * line_gap)

    # Eight notes evenly spaced across the staff.
    notes = melody.split()
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes")
    span = staff_x1 - staff_x0 - 80
    step = span / 7.0
    for i, token in enumerate(notes):
        letter, octave = parse_note(token)
        cx = int(staff_x0 + 40 + i * step)
        draw_note(canvas, size, cx, staff_y_top, line_gap, letter, octave)

    # Melody No caption under the staff.
    caption = "MELODY NO"
    cap_w = text_width(caption, 2)
    draw_text(canvas, size, (size - cap_w) // 2, staff_y_top + 4 * line_gap + 56,
              caption, SOFT, 2)

    number = str(melody_no)
    num_scale = 6
    num_w = text_width(number, num_scale)
    draw_text(canvas, size, (size - num_w) // 2,
              staff_y_top + 4 * line_gap + 96, number, GOLD, num_scale)

    # Footer note.
    footer = "EIGHT NOTES  /  PRELUDE PASS"
    foot_w = text_width(footer, 2)
    draw_text(canvas, size, (size - foot_w) // 2, size - margin - 48, footer,
              SOFT, 2)

    return canvas


def draw_rect_frame(canvas, width, x, y, w, h, colour, thickness):
    fill_rect(canvas, width, x, y, w, thickness, colour)
    fill_rect(canvas, width, x, y + h - thickness, w, thickness, colour)
    fill_rect(canvas, width, x, y, thickness, h, colour)
    fill_rect(canvas, width, x + w - thickness, y, thickness, h, colour)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    canvas = render(melody, melody_no)
    write_png(OUTPUT_PATH, CANVAS_SIZE, CANVAS_SIZE, canvas)


if __name__ == "__main__":
    main()
