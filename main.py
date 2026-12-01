#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs so the whole image is crisp at 1024x1024.
"""

import os
import struct
import zlib

from font_data import GLYPHS

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

SIZE = 1024
BG = (250, 248, 244)          # warm paper
INK = (28, 32, 44)            # near-black ink
ACCENT = (150, 42, 42)        # deep red for the pass number
RULE = (96, 96, 104)          # staff lines
NOTE_FILL = (24, 28, 40)
NOTE_EDGE = (10, 12, 20)

canvas = [[BG] * SIZE for _ in range(SIZE)]


def blend(px, color, alpha):
    """Alpha-blend one pixel."""
    if alpha >= 1.0:
        return list(color)
    return tuple(int(color[i] * alpha + px[i] * (1.0 - alpha)) for i in range(3))


def fill_rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(SIZE, y1)):
        row = canvas[y]
        for x in range(max(0, x0), min(SIZE, x1)):
            row[x] = color


def hline(x0, x1, y, color, weight=2):
    for dx in range(-(weight // 2), weight - (weight // 2)):
        yy = y + dx
        if 0 <= yy < SIZE:
            for x in range(max(0, x0), min(SIZE, x1)):
                canvas[yy][x] = color


def vline(x, y0, y1, color, weight=2):
    for dx in range(-(weight // 2), weight - (weight // 2)):
        xx = x + dx
        if 0 <= xx < SIZE:
            for y in range(max(0, y0), min(SIZE, y1)):
                canvas[y][xx] = color


def disc(cx, cy, r, color):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if 0 <= x < SIZE and 0 <= y < SIZE:
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r:
                    canvas[y][x] = color


def ring(cx, cy, r, color, thickness=2.0):
    for y in range(int(cy - r) - 2, int(cy + r) + 3):
        for x in range(int(cx - r) - 2, int(cx + r) + 3):
            if 0 <= x < SIZE and 0 <= y < SIZE:
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if r - thickness <= d <= r:
                    canvas[y][x] = color


def draw_glyph(ch, x, y, color, scale=6):
    """Draw one 5x7 bitmap glyph at (x, y) top-left, scaled by `scale`."""
    rows = GLYPHS.get(ch)
    if rows is None:
        rows = GLYPHS[" "]
    for ry, bits in enumerate(rows):
        for rx in range(5):
            if bits & (1 << (4 - rx)):
                fill_rect(x + rx * scale, y + ry * scale,
                          x + (rx + 1) * scale, y + (ry + 1) * scale, color)


def draw_text(text, x, y, color, scale=6, spacing=1):
    """Draw a string of glyphs left-to-right starting at (x, y)."""
    cx = x
    for ch in text:
        draw_glyph(ch, cx, y, color, scale)
        cx += 5 * scale + spacing * scale
    return cx


def text_width(text, scale=6, spacing=1):
    if not text:
        return 0
    return len(text) * (5 * scale) + (len(text) - 1) * spacing * scale


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

PITCHES = {
    "C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4, "A4": 5, "B4": 6,
    "C5": 7, "D5": 8, "E5": 9, "F5": 10, "G5": 11, "A5": 12, "B5": 13,
    "C6": 14,
}


def parse_melody(raw):
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    for n in notes:
        if n not in PITCHES:
            raise SystemExit("unknown note: %s" % n)
    return notes


def staff_geometry():
    """Return (top, gap, left, right) for the five-line staff."""
    top = 300
    gap = 34
    left = 96
    right = 928
    return top, gap, left, right


def pitch_y(note, top, gap):
    """Y of the pitch line for a note name (higher letter = lower y)."""
    step = PITCHES[note]
    # C4 sits on the bottom line; each diatonic step moves one gap up.
    return top + 4 * gap - step * gap


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(notes, melody_no):
    top, gap, left, right = staff_geometry()

    # Title
    title = "YOUR MELODY"
    tw = text_width(title, scale=8, spacing=2)
    draw_text(title, (SIZE - tw) // 2, 120, INK, scale=8, spacing=2)

    subtitle = "SYMPHONY PRELUDE"
    sw = text_width(subtitle, scale=4, spacing=1)
    draw_text(subtitle, (SIZE - sw) // 2, 196, RULE, scale=4, spacing=1)

    # Staff
    for i in range(5):
        y = top + i * gap
        hline(left, right, y, RULE, weight=2)

    # Barlines
    vline(left, top - 18, top + 4 * gap, RULE, weight=3)
    vline(right, top - 18, top + 4 * gap, RULE, weight=3)
    mid = (left + right) // 2
    vline(mid, top - 18, top + 4 * gap, RULE, weight=2)

    # Notes
    span = right - left - 80
    step = span / 8.0
    head_r = 15
    stem_h = 74
    for i, note in enumerate(notes):
        cx = left + 40 + step * i + step / 2.0
        cy = pitch_y(note, top, gap)
        disc(cx, cy, head_r, NOTE_FILL)
        ring(cx, cy, head_r, NOTE_EDGE, thickness=2.0)
        # Stem up on the right side of the head.
        vline(int(cx + head_r - 2), int(cy - stem_h), int(cy), NOTE_FILL, weight=3)

    # Ledger lines where a note sits outside the staff.
    for i, note in enumerate(notes):
        cx = left + 40 + step * i + step / 2.0
        cy = pitch_y(note, top, gap)
        if cy > top + 4 * gap + 2:
            for k in range(1, int((cy - (top + 4 * gap)) // gap) + 1):
                y = top + 4 * gap + k * gap
                hline(int(cx - head_r - 6), int(cx + head_r + 6), y, RULE, weight=2)
        if cy < top - 2:
            for k in range(1, int((top - cy) // gap) + 1):
                y = top - k * gap
                hline(int(cx - head_r - 6), int(cx + head_r + 6), y, RULE, weight=2)

    # Melody No caption
    label = "MELODY NO"
    lw = text_width(label, scale=5, spacing=1)
    draw_text(label, left, top + 4 * gap + 96, RULE, scale=5, spacing=1)

    value = str(melody_no)
    vw = text_width(value, scale=12, spacing=2)
    draw_text(value, left, top + 4 * gap + 148, ACCENT, scale=12, spacing=2)

    vline(left - 24, top + 4 * gap + 92, top + 4 * gap + 176, ACCENT, weight=3)

    footer = "EIGHT NOTES  -  PRELUDE PASS"
    fw = text_width(footer, scale=3, spacing=1)
    draw_text(footer, (SIZE - fw) // 2, 940, RULE, scale=3, spacing=1)


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def write_png(path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            raw.extend(canvas[y][x])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    notes = parse_melody(melody)
    render(notes, melody_no)
    write_png("/output/entry.png")


if __name__ == "__main__":
    main()
