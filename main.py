#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the Pass number stays crisp at any scale.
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
INK = (28, 32, 43)            # near-black ink
ACCENT = (176, 58, 46)        # deep red for the Pass number
RULE = (74, 78, 90)           # staff lines
NOTE_FILL = (24, 28, 38)
NOTE_EDGE = (10, 12, 18)


def _new_canvas():
    return [[BG] * WIDTH for _ in range(HEIGHT)]


def _set(px, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        px[y][x] = color


def _fill_rect(px, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        for x in range(max(0, x0), min(WIDTH, x1)):
            px[y][x] = color


def _hline(px, x0, x1, y, color, weight=2):
    for dx in range(0, x1 - x0):
        for t in range(weight):
            _set(px, x0 + dx, y + t, color)


def _vline(px, x, y0, y1, color, weight=2):
    for dy in range(0, y1 - y0):
        for t in range(weight):
            _set(px, x + t, y0 + dy, color)


def _disc(px, cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                _set(px, x, y, color)


def _ring(px, cx, cy, rx, ry, color, thickness=3):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if 0.72 <= d <= 1.0:
                _set(px, x, y, color)


def _vline_weight(px, x, y0, y1, color, weight=6):
    for dy in range(0, y1 - y0):
        for t in range(weight):
            _set(px, x + t, y0 + dy, color)


def _text(px, text, x, y, color, scale=6):
    """Blit 5x7 bitmap glyphs; returns the advanced x position."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    _fill_rect(px, cx + col * scale, y + row * scale,
                               cx + col * scale + scale, y + row * scale + scale, color)
        cx += 6 * scale
    return cx


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_note(token):
    """Return (letter, octave) or None when the token is not a note."""
    token = token.strip().upper()
    if len(token) < 2:
        return None
    letter = token[0]
    if letter not in NAMES:
        return None
    rest = token[1:]
    if rest and rest[0] in "#b":
        rest = rest[1:]
    if not rest:
        return None
    try:
        octave = int(rest)
    except ValueError:
        return None
    return letter, octave


def diatonic_index(letter, octave):
    """0 = C4, 1 = D4, ... 14 = B5 (used to place the note on the staff)."""
    return (octave - 4) * 7 + "CDEFGAB".index(letter)


def midi_number(letter, octave):
    return (octave + 1) * 12 + NAMES[letter]


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    px = _new_canvas()

    # --- outer frame -------------------------------------------------------
    _fill_rect(px, 0, 0, WIDTH, 26, INK)
    _fill_rect(px, 0, HEIGHT - 26, WIDTH, HEIGHT, INK)
    _text(px, "SYMPHONY  PRELUDE", 44, 7, (250, 248, 244), scale=4)
    caption = "MELODY NO. %s" % melody_no
    adv = _text(px, caption, WIDTH - 44 - len(caption) * 24, 7,
                (250, 248, 244), scale=4)

    # --- staff geometry ----------------------------------------------------
    top = 250
    line_gap = 46
    left = 96
    right = WIDTH - 96
    for i in range(5):
        y = top + i * line_gap
        _hline(px, left, right, y, RULE, weight=3)

    # brace + barline
    _vline(px, left - 18, top, top + 4 * line_gap, INK, weight=4)
    _vline(px, right, top, top + 4 * line_gap, INK, weight=4)

    # --- notes -------------------------------------------------------------
    notes = []
    for token in melody:
        parsed = parse_note(token)
        if parsed is None:
            continue
        notes.append(parsed)

    if not notes:
        notes = [("C", 4)] * 8

    n = len(notes)
    span = right - left - 40
    step = span // max(1, n - 1) if n > 1 else span
    first_x = left + 20

    for i, (letter, octave) in enumerate(notes):
        cx = first_x + i * step
        di = diatonic_index(letter, octave)
        # di == 0 sits on the top line; each step down moves 3 px per half-line
        cy = top + (di * line_gap) / 2.0
        cy = int(round(cy))

        # ledger lines when the note is outside the staff
        if di < 0:
            for k in range(-di // 2, 0):
                ly = top + k * line_gap
                _hline(px, cx - 26, cx + 26, ly, RULE, weight=3)
        elif di > 8:
            for k in range(10, di + 1, 2):
                ly = top + (k * line_gap) / 2.0
                _hline(px, cx - 26, cx + 26, int(round(ly)), RULE, weight=3)

        # stem: up on the left half, down on the right half
        if cx < (left + right) / 2:
            _vline_weight(px, cx + 14, cy - 62, cy + 4, NOTE_FILL, weight=7)
        else:
            _vline_weight(px, cx - 21, cy - 4, cy + 62, NOTE_FILL, weight=7)

        _disc(px, cx, cy, 17, 12, NOTE_FILL)
        _ring(px, cx, cy, 17, 12, NOTE_EDGE, thickness=3)

        # note name under the head
        label = "%s%d" % (letter, octave)
        lw = len(label) * 24
        _text(px, label, cx - lw // 2, top + 5 * line_gap + 26,
              (90, 94, 106), scale=4)

    # --- measure bar between note groups ----------------------------------
    mid = (left + right) // 2
    _vline(px, mid, top, top + 4 * line_gap, RULE, weight=3)

    # --- Melody No caption (large, centred) --------------------------------
    no_text = "Melody No. %s" % melody_no
    scale = 8
    adv_w = len(no_text) * 6 * scale
    _text(px, no_text, (WIDTH - adv_w) // 2, HEIGHT - 118, ACCENT, scale=scale)

    # --- footer ------------------------------------------------------------
    foot = "Your Melody  -  eight notes"
    fw = len(foot) * 6 * 4
    _text(px, foot, (WIDTH - fw) // 2, HEIGHT - 44, (250, 248, 244), scale=4)

    return px


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, px):
    height = len(px)
    width = len(px[0])
    raw = bytearray()
    for row in px:
        raw.append(0)
        for color in row:
            raw.extend(color)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           _png_chunk(b"IHDR", ihdr) +
           _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           _png_chunk(b"IEND", b""))

    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")

    px = render(melody.split(), melody_no)

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    write_png(os.path.join(out_dir, "entry.png"), px)


if __name__ == "__main__":
    main()
