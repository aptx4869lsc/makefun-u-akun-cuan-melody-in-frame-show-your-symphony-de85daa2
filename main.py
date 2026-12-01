#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap font from font_data.py so the Pass number is crisp at any scale.
"""

import os
import struct
import zlib

from font_data import glyph_for

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

BG = (250, 248, 244)          # warm parchment
INK = (28, 32, 38)             # near-black ink
ACCENT = (150, 42, 46)         # deep crimson accent
RULE = (74, 78, 86)           # staff rules
NOTE = (24, 28, 34)           # note heads
STEM = (24, 28, 34)           # stems


def blank_canvas():
    """Return a WIDTH x HEIGHT RGB pixel buffer filled with the background."""
    row = bytes([BG[0], BG[1], BG[2]]) * WIDTH
    return bytearray(row * HEIGHT)


def put_pixel(buf, x, y, colour):
    """Write one pixel, clipping silently at the canvas edge."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        idx = (y * WIDTH + x) * 3
        buf[idx] = colour[0]
        buf[idx + 1] = colour[1]
        buf[idx + 2] = colour[2]


def fill_rect(buf, x0, y0, x1, y1, colour):
    """Fill an inclusive axis-aligned rectangle."""
    if x1 < x0 or y1 < y0:
        return
    x0, x1 = max(0, x0), min(WIDTH - 1, x1)
    y0, y1 = max(0, y0), min(HEIGHT - 1, y1)
    row = bytes([colour[0], colour[1], colour[2]]) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        start = (y * WIDTH + x0) * 3
        buf[start:start + len(row)] = row


def hline(buf, x0, x1, y, colour, thickness=1):
    """Draw a horizontal rule of the given thickness centred on y."""
    half = thickness // 2
    fill_rect(buf, x0, y - half, x1, y - half + thickness - 1, colour)


def vline(buf, x0, x1, y0, y1, colour, thickness=1):
    """Draw a vertical rule of the given thickness centred on x."""
    half = thickness // 2
    fill_rect(buf, x0 - half, y0, x0 - half + thickness - 1, y1, colour)


def draw_text(buf, text, x, y, colour, scale=4, spacing=1):
    """Typeset text with the 5x7 bitmap font; returns the advanced x."""
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(buf, cx + col * scale, y + row * scale,
                              cx + col * scale + scale - 1,
                              y + row * scale + scale - 1, colour)
        cx += 5 * scale + spacing * scale
    return cx


# ---------------------------------------------------------------------------
# Music model
# ---------------------------------------------------------------------------

NOTE_NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_note(token):
    """Parse 'C4' into (letter, octave); returns None for anything odd."""
    token = token.strip().upper()
    if len(token) < 2:
        return None
    letter, octave = token[0], token[1:]
    if letter not in NOTE_NAMES or not octave.isdigit():
        return None
    return letter, int(octave)


def diatonic_index(letter, octave):
    """Map a note to a staff position: higher index = higher on the staff."""
    return NOTE_NAMES[letter] + (octave - 4) * 12


def parse_melody(raw):
    """Parse the MELODY env value into a list of (letter, octave) pairs."""
    notes = []
    for token in raw.replace(",", " ").split():
        parsed = parse_note(token)
        if parsed is not None:
            notes.append(parsed)
    return notes


# ---------------------------------------------------------------------------
# Staff drawing
# ---------------------------------------------------------------------------

STAFF_TOP = 300
STAFF_GAP = 26
STAFF_LINES = 5


def staff_y(line_index):
    """Pixel y of staff line line_index (0 = top line)."""
    return STAFF_TOP + line_index * STAFF_GAP


def draw_staff(buf):
    """Draw the five-line staff with hairline rules."""
    for i in range(STAFF_LINES):
        hline(buf, 120, 904, staff_y(i), RULE, thickness=2)


def draw_clef(buf):
    """Draw a simple bold treble-clef glyph as a filled silhouette."""
    cx = 150
    top = staff_y(0) - 60
    bottom = staff_y(4) + 60
    # vertical spine
    fill_rect(buf, cx - 8, top + 40, cx + 8, bottom - 40, INK)
    # upper curl
    fill_rect(buf, cx - 26, top + 40, cx + 26, top + 76, INK)
    # lower bowl
    fill_rect(buf, cx - 30, bottom - 96, cx + 30, bottom - 40, INK)
    fill_rect(buf, cx - 14, bottom - 40, cx + 14, bottom - 10, INK)
    # tail
    fill_rect(buf, cx - 8, bottom - 10, cx + 8, bottom + 26, INK)


def draw_barline(buf, x):
    """Draw a single thin barline spanning the staff."""
    vline(buf, x, x, staff_y(0) - 6, staff_y(4) + 6, INK, thickness=3)


def draw_note(buf, x, letter, octave):
    """Draw one note head centred on its pitch line with a uniform stem."""
    idx = diatonic_index(letter, octave)
    # Middle line (B4) sits on staff line index 2.
    line_index = 2 - (idx - 11) // 2
    # Fractional positions (ledger space) resolve to the nearest line/space.
    y = staff_y(line_index) - ((idx - 11) % 2) * (STAFF_GAP // 2)
    head_w = 34
    head_h = 24
    fill_rect(buf, x - head_w // 2, y - head_h // 2,
              x + head_w // 2, y + head_h // 2, NOTE)
    # uniform stem on the right, rising one octave-ish
    stem_x = x + head_w // 2 - 2
    vline(buf, stem_x, stem_x, y - head_h // 2, y - head_h // 2 - 110,
          STEM, thickness=4)


def draw_ledger(buf, x, letter, octave):
    """Draw short ledger lines for notes outside the staff."""
    idx = diatonic_index(letter, octave)
    line_index = 2 - (idx - 11) // 2
    if line_index < 0:
        for i in range(-1, line_index - 1, -1):
            hline(buf, x - 26, x + 26, staff_y(i), RULE, thickness=2)
    elif line_index > 4:
        for i in range(5, line_index + 1, 1):
            hline(buf, x - 26, x + 26, staff_y(i), RULE, thickness=2)


# ---------------------------------------------------------------------------
# PNG encoding
# ---------------------------------------------------------------------------

def write_png(path, buf):
    """Write an RGB PNG (stdlib only: struct + zlib)."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter type 0
        start = y * WIDTH * 3
        raw += buf[start:start + WIDTH * 3]
    idat = zlib.compress(bytes(raw), 9)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", idat) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    """Render the full "Your Melody" section into a pixel buffer."""
    buf = blank_canvas()

    # outer frame
    fill_rect(buf, 40, 40, 983, 983, BG)
    hline(buf, 56, 967, 56, INK, thickness=3)
    hline(buf, 56, 967, 967, INK, thickness=3)
    vline(buf, 56, 56, 56, 967, INK, thickness=3)
    vline(buf, 967, 967, 56, 967, INK, thickness=3)

    # title
    draw_text(buf, "YOUR MELODY", 120, 130, INK, scale=6)
    hline(buf, 120, 904, 190, ACCENT, thickness=3)

    # staff
    draw_staff(buf)
    draw_clef(buf)

    # eight notes, evenly spaced between the clef and the right barline
    left = 230
    right = 860
    step = (right - left) / (len(melody) - 1) if len(melody) > 1 else 0
    for i, (letter, octave) in enumerate(melody):
        x = int(round(left + step * i))
        draw_ledger(buf, x, letter, octave)
        draw_note(buf, x, letter, octave)
    draw_barline(buf, 904)

    # Melody No caption
    draw_text(buf, "Melody No", 120, 700, INK, scale=4)
    draw_text(buf, str(melody_no), 400, 700, ACCENT, scale=6)

    # footer
    draw_text(buf, "SYMPHONY PRELUDE", 120, 880, RULE, scale=3)
    return buf


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    if len(melody) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    melody_no = os.environ.get("MELODY_NO", "142")
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    buf = render(melody, melody_no)
    write_png(os.path.join(out_dir, "entry.png"), buf)


if __name__ == "__main__":
    main()
