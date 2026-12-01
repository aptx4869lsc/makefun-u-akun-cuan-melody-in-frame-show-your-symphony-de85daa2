#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
shipped 5x7 bitmap glyphs so the Pass number stays crisp at any size.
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
BG = (250, 248, 244)          # warm ivory
INK = (28, 32, 43)            # near-black ink
ACCENT = (176, 58, 46)        # deep red for the Pass number
RULE = (120, 116, 108)       # muted grey for staff lines

PITCHES = ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]


def _new_canvas():
    return [[BG] * WIDTH for _ in range(HEIGHT)]


def _put(px, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        px[y][x] = color


def _fill_rect(px, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            px[y][x] = color


def _hline(px, x0, x1, y, color, weight=2):
    for dy in range(weight):
        _fill_rect(px, x0, y + dy, x1, y + dy + 1, color)


def _vline(px, x, y0, y1, color, weight=2):
    for dx in range(weight):
        _fill_rect(px, x + dx, y0, x + dx + 1, y1, color)


# ---------------------------------------------------------------------------
# Drawing primitives
# ---------------------------------------------------------------------------

def _ellipse(px, cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                dx = (x - cx) / float(rx)
                dy = (y - cy) / float(ry)
                if dx * dx + dy * dy <= 1.0:
                    px[y][x] = color


def _note_head(px, cx, cy, color):
    _ellipse(px, cx, cy, 17, 12, color)
    _ellipse(px, cx + 5, cy - 4, 9, 6, BG)


def _stem(px, cx, cy, up, color):
    top = cy - 62 if up else cy + 40
    _vline(px, cx + (14 if up else -14), top, cy, color, 4)


def _beam(px, x0, x1, y, color):
    _fill_rect(px, x0, y, x1, y + 9, color)


# ---------------------------------------------------------------------------
# Text (5x7 bitmap glyphs)
# ---------------------------------------------------------------------------

def _text_width(s, scale=4, gap=2):
    return sum(len(GLYPHS[c]) and (5 * scale + gap) for c in s) - gap


def _draw_text(px, s, x, y, color, scale=4, gap=2):
    cx = x
    for ch in s:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cx += 5 * scale + gap
            continue
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    _fill_rect(
                        px,
                        cx + col * scale,
                        y + row * scale,
                        cx + (col + 1) * scale,
                        y + (row + 1) * scale,
                        color,
                    )
        cx += 5 * scale + gap
    return cx


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------

def _staff_top():
    return 300


def _pitch_y(pitch):
    top = _staff_top()
    step = 26
    if pitch == "C4":
        return top + 5 * step
    if pitch == "D4":
        return top + 4 * step
    if pitch == "E4":
        return top + 3 * step
    if pitch == "F4":
        return top + 2 * step
    if pitch == "G4":
        return top + 1 * step
    if pitch == "A4":
        return top + 0 * step
    if pitch == "B4":
        return top - 1 * step
    if pitch == "C5":
        return top - 2 * step
    return top


def _draw_staff(px):
    top = _staff_top()
    step = 26
    for i in range(6):
        y = top + i * step
        _hline(px, 96, 928, y, RULE, 2)


def _draw_clef(px):
    cx = 130
    top = _staff_top()
    step = 26
    _vline(px, cx, top - 2 * step, top + 5 * step, INK, 5)
    _ellipse(px, cx, top + 2 * step, 14, 10, INK)
    _ellipse(px, cx + 6, top + 2 * step, 6, 4, BG)
    _ellipse(px, cx, top - 2 * step, 10, 8, INK)


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def _write_png(path, px):
    raw = bytearray()
    for row in px:
        raw.append(0)
        for (r, g, b) in row:
            raw += bytes((r, g, b))
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    blob = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )
    with open(path, "wb") as fh:
        fh.write(blob)


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    px = _new_canvas()

    # outer frame
    _fill_rect(px, 40, 40, 984, 984, (238, 232, 222))
    _fill_rect(px, 52, 52, 972, 972, BG)
    _hline(px, 52, 972, 52, INK, 3)
    _vline(px, 52, 52, 972, INK, 3)
    _hline(px, 52, 972, 969, INK, 3)
    _vline(px, 972, 52, 972, INK, 3)

    # title
    _draw_text(px, "YOUR MELODY", 96, 120, INK, scale=6, gap=4)
    _hline(px, 96, 928, 190, ACCENT, 4)

    # staff + clef
    _draw_staff(px)
    _draw_clef(px)

    # eight notes
    notes = melody.split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    x = 210
    for note in notes:
        if note not in PITCHES:
            raise SystemExit("unknown note: %s" % note)
        cy = _pitch_y(note)
        up = cy > 390
        _note_head(px, x, cy, INK)
        _stem(px, x, cy, up, INK)
        x += 92
        if x > 900:
            break

    # Melody No caption
    _draw_text(px, "MELODY NO", 96, 760, INK, scale=4, gap=3)
    _draw_text(px, str(melody_no), 96, 812, ACCENT, scale=8, gap=4)
    _hline(px, 96, 928, 900, RULE, 2)
    _draw_text(px, "SYMPHONY PRELUDE", 96, 916, INK, scale=3, gap=3)

    return px


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    px = render(melody, melody_no)
    _write_png(os.path.join(out_dir, "entry.png"), px)


if __name__ == "__main__":
    main()
