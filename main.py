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

from font_data import glyph_for

# ---------------------------------------------------------------------------
# Canvas geometry
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024

BG = (250, 249, 246)          # warm paper white
PANEL = (255, 255, 255)       # card panel
INK = (28, 32, 43)            # near-black text
ACCENT = (46, 74, 122)        # deep blue
NOTE_HEAD = (24, 28, 38)      # solid note heads
NOTE_STEM = (24, 28, 38)
NOTE_FLAG = (46, 74, 122)
RULE = (214, 208, 198)        # hairline rules
LABEL = (120, 116, 108)       # muted label text

PANEL_X = 64
PANEL_Y = 96
PANEL_W = WIDTH - 2 * PANEL_X
PANEL_H = HEIGHT - 2 * PANEL_Y

TITLE_Y = PANEL_Y + 72
SUBTITLE_Y = TITLE_Y + 64
MELODY_LABEL_Y = SUBTITLE_Y + 96
NOTES_Y = MELODY_LABEL_Y + 72
PASS_LABEL_Y = NOTES_Y + 232
PASS_NO_Y = PASS_LABEL_Y + 56
FOOTER_Y = PANEL_Y + PANEL_H - 72


# ---------------------------------------------------------------------------
# Tiny PNG writer (RGB, 8-bit, no interlace)
# ---------------------------------------------------------------------------

def write_png(path, width, height, pixels):
    """Write *pixels* (list of rows, each row a list of (r, g, b)) as a PNG."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter type 0 (None)
        for r, g, b in row:
            raw.append(r)
            raw.append(g)
            raw.append(b)

    def chunk(tag, data):
        block = tag + data
        return (struct.pack(">I", len(data)) + block +
                struct.pack(">I", zlib.crc32(block) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def blank_canvas():
    return [[BG for _ in range(WIDTH)] for _ in range(HEIGHT)]


def fill_rect(canvas, x, y, w, h, colour):
    for row in canvas[y:y + h]:
        for i in range(x, x + w):
            row[i] = colour


def hline(canvas, x0, x1, y, colour, weight=2):
    for dy in range(weight):
        yy = y + dy
        if 0 <= yy < HEIGHT:
            for x in range(x0, x1 + 1):
                if 0 <= x < WIDTH:
                    canvas[yy][x] = colour


def vline(canvas, x, y0, y1, colour, weight=2):
    for dx in range(weight):
        xx = x + dx
        if 0 <= xx < WIDTH:
            for y in range(y0, y1 + 1):
                if 0 <= y < HEIGHT:
                    canvas[y][xx] = colour


def draw_text(canvas, text, x, y, colour, scale=4):
    """Draw 5x7 bitmap text; each glyph cell is scale x scale pixels."""
    cx = x
    for ch in text:
        glyph = glyph_for(ch)
        if glyph is None:
            glyph = glyph_for("?")
        for row_bits, row in enumerate(glyph):
            for col in range(5):
                if row_bits & (1 << (4 - col)):
                    fill_rect(canvas, cx + col * scale, y + row * scale,
                              scale, scale, colour)
        cx += 6 * scale
    return cx


def text_width(text, scale=4):
    return len(text) * 6 * scale


def draw_centred_text(canvas, text, cx, y, colour, scale=4):
    draw_text(canvas, text, cx - text_width(text, scale) // 2, y, colour, scale)


# ---------------------------------------------------------------------------
# Music notation
# ---------------------------------------------------------------------------

# Treble staff: five lines, top line at STAFF_TOP, spacing STAFF_SPACE.
STAFF_TOP = NOTES_Y + 96
STAFF_SPACE = 24
STAFF_BOTTOM = STAFF_TOP + 4 * STAFF_SPACE

# Vertical position of each note name on the staff (semitone offsets from
# middle C = C4).  A step of one staff space = 2 semitones.
SEMITONE_FROM_C4 = {
    "C": 0, "D": 2, "E": 4, "F": 5, "G": 7,
    "A": 9, "B": 11,
}

OCTAVE_OFFSET = {"C": 0, "D": 0, "E": 0, "F": 0, "G": 0, "A": 0, "B": 0}


def note_y(note):
    """Return the pixel y of a note head centre for a token like 'C4'."""
    letter = note[0].upper()
    octave = int(note[1:])
    semitones = SEMITONE_FROM_C4[letter] + 12 * (octave - 4)
    # E4 sits on the bottom staff line; each 2 semitones = one staff space.
    e4_semitones = SEMITONE_FROM_C4["E"]
    steps = (semitones - e4_semitones) / 2.0
    return STAFF_BOTTOM - steps * STAFF_SPACE


def draw_staff(canvas, x0, x1):
    for i in range(5):
        y = STAFF_TOP + i * STAFF_SPACE
        hline(canvas, x0, x1, y, INK, 2)


def draw_note(canvas, cx, token):
    """Draw one whole note (open head) with a stem, at centre x = cx."""
    cy = note_y(token)
    head_r = 11
    # open note head: ring
    for yy in range(cy - head_r, cy + head_r + 1):
        for xx in range(cx - head_r, cx + head_r + 1):
            dx = xx - cx
            dy = yy - cy
            if dx * dx + dy * dy <= head_r * head_r:
                if dx * dx + dy * dy <= (head_r - 4) * (head_r - 4):
                    canvas[yy][xx] = PANEL  # hollow centre
                else:
                    canvas[yy][xx] = NOTE_HEAD
    # stem on the right, going up
    sx = cx + head_r - 1
    vline(canvas, sx, cy - 74, cy + 4, NOTE_STEM, 3)
    # flag
    for i in range(18):
        yy = cy - 74 + i
        for xx in range(sx, sx + 12 - i // 2):
            canvas[yy][xx] = NOTE_FLAG


def draw_barline(canvas, x):
    vline(canvas, x, STAFF_TOP, STAFF_BOTTOM, INK, 2)


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

def parse_melody(raw):
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes")
    cleaned = []
    for token in notes:
        letter = token[0].upper()
        octave = int(token[1:])
        if letter not in SEMITONE_FROM_C4:
            raise ValueError("unsupported note %r" % token)
        cleaned.append("%s%d" % (letter, octave))
    return cleaned


def render(melody, melody_no):
    canvas = blank_canvas()

    # Card panel with a thin border.
    fill_rect(canvas, PANEL_X, PANEL_Y, PANEL_W, PANEL_H, PANEL)
    for x in range(PANEL_X, PANEL_X + PANEL_W):
        canvas[PANEL_Y][x] = RULE
        canvas[PANEL_Y + PANEL_H - 1][x] = RULE
    for y in range(PANEL_Y, PANEL_Y + PANEL_H):
        canvas[y][PANEL_X] = RULE
        canvas[y][PANEL_X + PANEL_W - 1] = RULE

    # Titles.
    draw_centred_text(canvas, "YOUR MELODY", WIDTH // 2, TITLE_Y, INK, 6)
    draw_centred_text(canvas, "SYMPHONY PRELUDE", WIDTH // 2, SUBTITLE_Y, ACCENT, 3)

    # Section label.
    draw_text(canvas, "MELODY", PANEL_X + 48, MELODY_LABEL_Y, LABEL, 3)

    # Staff spanning the panel with eight evenly spaced notes.
    staff_x0 = PANEL_X + 48
    staff_x1 = PANEL_X + PANEL_W - 48
    draw_staff(canvas, staff_x0, staff_x1)
    span = staff_x1 - staff_x0 - 80
    step = span / 7.0
    for i, token in enumerate(melody):
        cx = int(staff_x0 + 40 + i * step)
        draw_note(canvas, cx, token)
    draw_barline(canvas, staff_x1)

    # Melody No / Prelude Pass number.
    draw_text(canvas, "MELODY NO", PANEL_X + 48, PASS_LABEL_Y, LABEL, 3)
    draw_text(canvas, str(melody_no), PANEL_X + 48, PASS_NO_Y, INK, 6)

    # Footer caption.
    draw_centred_text(canvas, "PRELUDE PASS", WIDTH // 2, FOOTER_Y, LABEL, 3)

    return canvas


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = os.environ.get("MELODY_NO", "142")
    canvas = render(melody, melody_no)
    out_dir = "/output"
    if not os.path.isdir(out_dir):
        out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), WIDTH, HEIGHT, canvas)


if __name__ == "__main__":
    main()
