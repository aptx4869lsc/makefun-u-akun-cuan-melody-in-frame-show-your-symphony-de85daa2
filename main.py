#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap font so the Pass number stays crisp at any size.
"""

import os
import struct
import zlib

from font_data import GLYPHS


CANVAS = 1024
BG = (252, 250, 244)
PAPER = (255, 255, 255)
INK = (28, 34, 48)
ACCENT = (176, 58, 46)
RULE = (96, 108, 132)
SOFT = (214, 206, 190)


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, pixels, width, height):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * width * 3:(y + 1) * width * 3])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" +
            _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(blob)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def fill_rect(buf, w, x0, y0, x1, y1, colour):
    x0, x1 = max(0, x0), min(w, x1)
    y0, y1 = max(0, y0), y1
    for y in range(y0, y1):
        base = y * w * 3
        for x in range(x0, x1):
            i = base + x * 3
            buf[i] = colour[0]
            buf[i + 1] = colour[1]
            buf[i + 2] = colour[2]


def draw_line(buf, w, x0, y0, x1, y1, colour, thick=1):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s // steps
        y = y0 + (y1 - y0) * s // steps
        fill_rect(buf, w, x - thick // 2, y - thick // 2,
                  x - thick // 2 + 2, y - thick // 2 + 2, colour)


def draw_ellipse(buf, w, cx, cy, rx, ry, colour):
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        span = int(rx * (1.0 - dy * dy) ** 0.5)
        if span < 0:
            span = 0
        fill_rect(buf, w, cx - span, y, cx - span + 2 * span + 1, y + 1, colour)


def draw_text(buf, w, x, y, text, colour, scale=4):
    """Typeset text with the 5x7 bitmap font; returns the advanced x."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(buf, w, cx + col * scale, y + row * scale,
                              cx + col * scale + scale, y + row * scale + scale,
                              colour)
        cx += 7 * scale
    return cx


# ---------------------------------------------------------------------------
# Melody parsing
# ---------------------------------------------------------------------------

NOTE_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_to_semitone(token):
    token = token.strip().upper()
    if len(token) < 2:
        raise ValueError("bad note token: %r" % token)
    letter = token[0]
    octave = int(token[1:])
    return NOTE_OFFSETS[letter] + (octave + 1) * 12


def parse_melody(raw):
    tokens = raw.replace(",", " ").split()
    if len(tokens) != 8:
        raise ValueError("MELODY must hold exactly eight notes")
    return [note_to_semitone(t) for t in tokens]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

def layout(semitones, melody_no):
    """Return the geometry used to draw the score."""
    lo = min(semitones)
    hi = max(semitones)
    span = max(hi - lo, 1)

    staff_top = 300
    staff_bottom = 620
    staff_h = staff_bottom - staff_top
    lines = 5
    line_gap = staff_h / (lines - 1)

    def y_for(semi):
        frac = (semi - lo) / span
        return staff_bottom - frac * staff_h

    notes = []
    x = 150
    step = 100
    for semi in semitones:
        notes.append((x, y_for(semi)))
        x += step
    return notes, staff_top, staff_bottom, line_gap


def render(semitones, melody_no):
    w = h = CANVAS
    buf = bytearray(w * h * 3)
    fill_rect(buf, w, 0, 0, w, h, BG)

    # Outer mat + inner paper.
    fill_rect(buf, w, 40, 40, w - 40, h - 40, PAPER)
    fill_rect(buf, w, 56, 56, w - 56, h - 56, SOFT)
    fill_rect(buf, w, 72, 72, w - 72, h - 72, PAPER)

    notes, staff_top, staff_bottom, line_gap = layout(semitones, melody_no)

    # Title.
    draw_text(buf, w, 96, 120, "YOUR MELODY", INK, scale=6)
    draw_text(buf, w, 96, 196, "SYMPHONY PRELUDE", RULE, scale=4)

    # Staff rules.
    for i in range(5):
        y = int(staff_top + i * line_gap)
        draw_line(buf, w, 110, y, w - 110, y, RULE, thick=2)

    # Notes.
    for (nx, ny) in notes:
        draw_ellipse(buf, w, nx, ny, 22, 16, INK)
        draw_line(buf, w, nx + 20, ny - 4, nx + 20, ny - 74, INK, thick=3)

    # Melody No caption.
    draw_text(buf, w, 96, 700, "MELODY NO", RULE, scale=4)
    draw_text(buf, w, 96, 748, str(melody_no), ACCENT, scale=8)

    # Footer.
    draw_text(buf, w, 96, 880, "EIGHT NOTES  PASS NUMBER", RULE, scale=3)

    return buf, w, h


def main():
    raw = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    semitones = parse_melody(raw)

    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    buf, w, h = render(semitones, melody_no)
    write_png(os.path.join(out_dir, "entry.png"), buf, w, h)


if __name__ == "__main__":
    main()
