#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
shipped 5x7 bitmap glyphs so the Pass number stays crisp at any scale.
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
INK = (28, 32, 44)            # near-black navy
ACCENT = (176, 58, 46)        # muted crimson for the Pass number
RULE = (120, 124, 138)        # staff grey

PITCHES = {
    "C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4,
    "A4": 5, "B4": 6, "C5": 7, "D5": 8, "E5": 9,
}

STAFF_TOP = 300
STAFF_STEP = 46               # pixels between adjacent staff lines


def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def _write_png(path, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)                     # filter type 0
        raw.extend(row)
    compressed = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(_png_chunk(b"IHDR", ihdr))
        fh.write(_png_chunk(b"IDAT", compressed))
        fh.write(_png_chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _fill_rect(buf, x, y, w, h, colour):
    r, g, b = colour
    for yy in range(y, y + h):
        if 0 <= yy < HEIGHT:
            base = yy * WIDTH
            for xx in range(x, x + w):
                if 0 <= xx < WIDTH:
                    o = base + xx
                    buf[o * 3] = r
                    buf[o * 3 + 1] = g
                    buf[o * 3 + 2] = b


def _hline(buf, x0, x1, y, colour, thickness=2):
    _fill_rect(buf, x0, y - thickness // 2, x1 - x0, thickness, colour)


def _vline(buf, x, y0, y1, colour, thickness=2):
    _fill_rect(buf, x - thickness // 2, y0, thickness, y1 - y0, colour)


def _disc(buf, cx, cy, radius, colour):
    r, g, b = colour
    for yy in range(cy - radius, cy + radius + 1):
        for xx in range(cx - radius, cx + radius + 1):
            if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= radius * radius:
                    o = yy * WIDTH + xx
                    buf[o * 3] = r
                    buf[o * 3 + 1] = g
                    buf[o * 3 + 2] = b


def _ellipse_head(buf, cx, cy, rx, ry, colour):
    """A note head: a filled ellipse rotated slightly, like engraved music."""
    r, g, b = colour
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        for xx in range(int(cx - rx), int(cx + rx) + 1):
            if 0 <= xx < WIDTH and 0 <= yy < HEIGHT:
                dx = (xx - cx) / rx
                dy = (yy - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    o = yy * WIDTH + xx
                    buf[o * 3] = r
                    buf[o * 3 + 1] = g
                    buf[o * 3 + 2] = b


def _text(buf, text, x, y, colour, scale=6, spacing=1):
    """Typeset 5x7 bitmap glyphs; returns the advanced x position."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cx += 6 * scale
            continue
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    _fill_rect(buf, cx + col * scale, y + row * scale,
                               scale, scale, colour)
        cx += (5 + spacing) * scale
    return cx


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    buf = bytearray(WIDTH * HEIGHT * 3)
    _fill_rect(buf, 0, 0, WIDTH, HEIGHT, BG)

    # outer frame: a thin double border, tidy and secondary
    _fill_rect(buf, 0, 0, WIDTH, 8, INK)
    _fill_rect(buf, 0, HEIGHT - 8, WIDTH, 8, INK)
    _fill_rect(buf, 0, 0, 8, HEIGHT, INK)
    _fill_rect(buf, WIDTH - 8, 0, 8, HEIGHT, INK)
    _fill_rect(buf, 28, 28, WIDTH - 56, HEIGHT - 56, (238, 234, 226))

    # title
    _text(buf, "YOUR MELODY", 96, 96, INK, scale=8)
    _text(buf, "SYMPHONY PRELUDE", 96, 176, RULE, scale=4)

    # five staff lines
    for i in range(5):
        y = STAFF_TOP + i * STAFF_STEP
        _hline(buf, 96, WIDTH - 96, y, RULE, thickness=2)

    # the eight notes
    notes = melody.split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    left, right = 150, WIDTH - 150
    span = (right - left) / 7.0
    head_rx, head_ry = 22, 16
    for i, name in enumerate(notes):
        if name not in PITCHES:
            raise SystemExit("unknown note name: %s" % name)
        cx = int(left + i * span)
        # pitch index 0 sits on the bottom line, 8 above the top line
        line_index = 4 - PITCHES[name]
        cy = STAFF_TOP + line_index * STAFF_STEP
        _ellipse_head(buf, cx, cy, head_rx, head_ry, INK)
        # uniform stems: down for the lower half, up for the upper half
        if PITCHES[name] <= 4:
            _vline(buf, cx + head_rx - 2, cy, cy + 92, INK, thickness=3)
        else:
            _vline(buf, cx - head_rx + 2, cy - 92, cy, INK, thickness=3)

    # Melody No caption, typeset large and legible
    _text(buf, "MELODY NO", 96, 780, RULE, scale=4)
    _text(buf, str(melody_no), 96, 830, ACCENT, scale=12)

    # footer: the eight note names, annotated but secondary
    names = "   ".join(notes)
    _text(buf, names, 96, HEIGHT - 110, RULE, scale=3)
    _text(buf, "PRELUDE PASS", 96, HEIGHT - 70, RULE, scale=3)

    rows = []
    for y in range(HEIGHT):
        rows.append(bytes(buf[y * WIDTH * 3:(y + 1) * WIDTH * 3]))
    return rows


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    rows = render(melody, melody_no)
    _write_png(os.path.join(out_dir, "entry.png"), rows)


if __name__ == "__main__":
    main()
