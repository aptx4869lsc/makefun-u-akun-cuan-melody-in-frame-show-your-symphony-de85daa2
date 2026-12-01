#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the renderer but tightens the layout: the staff is drawn
with a hairline rule per string, note heads are centred on their pitch line,
stems are uniform, and the Melody No caption is typeset with the shipped
bitmap glyphs so the Pass number stays crisp at any scale.
"""

import os
import struct
import zlib

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024
BG = (250, 248, 244)          # warm paper
INK = (28, 32, 38)            # near-black staff ink
ACCENT = (150, 42, 46)        # deep crimson for the Pass number
RULE = (96, 104, 116)         # muted slate for staff lines
NOTE_FILL = (24, 28, 34)
NOTE_EDGE = (10, 12, 16)

CANVAS = [[BG] * WIDTH for _ in range(HEIGHT)]


def put(x, y, colour):
    """Set one pixel, clamped to the canvas."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        CANVAS[y][x] = colour


def fill_rect(x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        row = CANVAS[y]
        for x in range(max(0, x0), min(WIDTH, x1)):
            row[x] = colour


def hline(y, x0, x1, colour, weight=2):
    for dy in range(weight):
        yy = y + dy
        if 0 <= yy < HEIGHT:
            row = CANVAS[yy]
            for x in range(max(0, x0), min(WIDTH, x1)):
                row[x] = colour


def vline(x, y0, y1, colour, weight=2):
    for dx in range(weight):
        xx = x + dx
        if 0 <= xx < WIDTH:
            for y in range(max(0, y0), min(HEIGHT, y1)):
                CANVAS[y][xx] = colour


def disc(cx, cy, rx, ry, colour):
    """Filled ellipse."""
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                dx = (x - cx) / float(rx)
                dy = (y - cy) / float(ry)
                if dx * dx + dy * dy <= 1.0:
                    CANVAS[y][x] = colour


def ring(cx, cy, rx, ry, colour, thickness=2):
    """Hollow ellipse outline."""
    for a in range(0, 360, 1):
        import math
        rad = math.radians(a)
        x = int(round(cx + rx * math.cos(rad)))
        y = int(round(cy + ry * math.sin(rad)))
        put(x, y, colour)
        put(x + 1, y, colour)
        put(x, y + 1, colour)


# ---------------------------------------------------------------------------
# Bitmap glyph renderer (5x7, bit 4 = leftmost pixel)
# ---------------------------------------------------------------------------

from font_data import GLYPHS


def draw_char(text, x, y, colour, scale=4):
    """Draw ASCII text with the shipped 5x7 glyphs; returns width used."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            cx += 6 * scale
            continue
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, colour)
        cx += 6 * scale
    return cx - x


# ---------------------------------------------------------------------------
# Music model
# ---------------------------------------------------------------------------

NOTE_OFFSETS = {
    "C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
}


def midi_of(token):
    """'C4' -> 60. Accepts an optional trailing accidental."""
    letter = token[0].upper()
    rest = token[1:]
    accidental = 0
    if rest and rest[0] in "#b":
        accidental = 1 if rest[0] == "#" else -1
        rest = rest[1:]
    octave = int(rest) if rest else 4
    return 12 * (octave + 1) + NOTE_OFFSETS[letter] + accidental


def parse_melody(raw):
    """Split MELODY into eight note tokens, padding or trimming as needed."""
    tokens = raw.replace(",", " ").split()
    if len(tokens) < 8:
        tokens += ["C4"] * (8 - len(tokens))
    return tokens[:8]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

MARGIN_X = 96
TOP_RULE_Y = 300
STAFF_SPACING = 46
NOTE_RX = 26
NOTE_RY = 19
STEM_HEIGHT = 150


def staff_y_for(midi, top, bottom):
    """Map a MIDI pitch onto one of five staff lines (treble clef)."""
    # E4 (64) sits on the bottom line, F5 (77) on the top line.
    steps = (midi - 64) / 2.0
    clamped = max(0.0, min(4.0, steps))
    return bottom - clamped * (bottom - top) / 4.0


def ledger(midi, y, colour):
    """Draw short ledger lines for notes off the staff."""
    if midi < 64:      # below the bottom line
        for ly in range(int(y) + NOTE_RY + 6, int(y) + NOTE_RY + 6 + 3 * STAFF_SPACING, STAFF_SPACING):
            hline(ly, int(y) - NOTE_RX - 10, int(y) + NOTE_RX + 10, colour, 2)
    elif midi > 77:    # above the top line
        for ly in range(int(y) - NOTE_RY - 6 - 3 * STAFF_SPACING, int(y) - NOTE_RY - 6, STAFF_SPACING):
            hline(ly, int(y) - NOTE_RX - 10, int(y) + NOTE_RX + 10, colour, 2)


def draw_note(x, midi, top, bottom):
    y = staff_y_for(midi, top, bottom)
    ledger(midi, y, RULE)
    disc(x, int(round(y)), NOTE_RX, NOTE_RY, NOTE_FILL)
    disc(x, int(round(y)), NOTE_RX - 3, NOTE_RY - 3, NOTE_EDGE)
    stem_x = x + NOTE_RX - 2
    vline(stem_x, int(round(y)) - STEM_HEIGHT, int(round(y)), NOTE_FILL, 3)


def render(melody_tokens, melody_no):
    # Five staff lines.
    bottom = TOP_RULE_Y + 4 * STAFF_SPACING
    for i in range(5):
        y = TOP_RULE_Y + i * STAFF_SPACING
        hline(y, MARGIN_X, WIDTH - MARGIN_X, RULE, 2)

    # Eight evenly spaced note heads.
    span = (WIDTH - 2 * MARGIN_X - 160)
    step = span / 7.0
    for i, token in enumerate(melody_tokens):
        x = int(MARGIN_X + 80 + i * step)
        draw_note(x, midi_of(token), TOP_RULE_Y, bottom)

    # Title.
    draw_char("YOUR MELODY", MARGIN_X, 150, INK, scale=6)

    # Melody No caption.
    label = "Melody No. " + str(melody_no)
    draw_char(label, MARGIN_X, 720, ACCENT, scale=6)

    # Thin frame.
    for i in range(4):
        vline(MARGIN_X - 24 - i, 96, HEIGHT - 96, INK, 1)
        vline(WIDTH - MARGIN_X + 24 + i, 96, HEIGHT - 96, INK, 1)
        hline(96 - i, MARGIN_X - 24, WIDTH - MARGIN_X + 24, INK, 1)
        hline(HEIGHT - 96 + i, MARGIN_X - 24, WIDTH - MARGIN_X + 24, INK, 1)


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path):
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter type 0
        for x in range(WIDTH):
            raw.extend(CANVAS[y][x])

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    tokens = parse_melody(melody)
    render(tokens, melody_no)
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
