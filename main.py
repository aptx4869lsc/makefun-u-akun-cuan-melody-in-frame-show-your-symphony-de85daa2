#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the renderer but tightens the layout: the staff is drawn
with a hairline rule per string, note heads are centred on their pitch line,
stems are uniform, and the Melody No caption is typeset with the shipped
5x7 bitmap glyphs.  The program is fully deterministic, never touches the
network, never reads /input, and writes only to /output.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024
BG = (250, 248, 244)        # warm off-white paper
INK = (28, 32, 40)          # near-black ink
ACCENT = (176, 58, 46)      # muted brick red for accents
RULE = (120, 116, 108)     # staff rule colour
NOTE_HEAD = (24, 28, 36)    # note head fill
STEM = (24, 28, 36)         # stem colour
LABEL = (60, 64, 72)        # caption colour

# Five-line staff geometry (vertical pixel positions of the five rules).
STAFF_TOP = 300
STAFF_GAP = 26
STAFF_RULES = [STAFF_TOP + i * STAFF_GAP for i in range(5)]

# Note head geometry.
HEAD_W = 30
HEAD_H = 22
STEM_W = 3
STEM_LEN = 70

# Caption geometry.
CAPTION_Y = 150
CAPTION_SCALE = 6          # 5x7 glyphs scaled by 6 -> 30x42 px

# ---------------------------------------------------------------------------
# Minimal PNG writer (RGB, 8-bit, no interlace)
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    """Return a single PNG chunk (length + tag + data + crc)."""
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, width, height, rgb_rows):
    """Write an 8-bit RGB PNG.  rgb_rows is a list of height byte-strings."""
    raw = bytearray()
    for row in rgb_rows:
        raw.append(0)              # filter type 0 (None)
        raw.extend(row)
    compressed = zlib.compress(bytes(raw), 9)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    chunks = [
        _png_chunk(b"IHDR", ihdr),
        _png_chunk(b"IDAT", compressed),
        _png_chunk(b"IEND", b""),
    ]
    with open(path, "wb") as fh:
        fh.write(signature)
        for chunk in chunks:
            fh.write(chunk)


# ---------------------------------------------------------------------------
# Drawing helpers on a flat RGB byte buffer
# ---------------------------------------------------------------------------

def new_canvas():
    """Return a bytearray of width*height*3 filled with the background."""
    buf = bytearray(WIDTH * HEIGHT * 3)
    fill = BG
    for i in range(0, len(buf), 3):
        buf[i] = fill[0]
        buf[i + 1] = fill[1]
        buf[i + 2] = fill[2]
    return buf


def put(buf, x, y, colour):
    """Set one pixel if inside the canvas."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        idx = (y * WIDTH + x) * 3
        buf[idx] = colour[0]
        buf[idx + 1] = colour[1]
        buf[idx + 2] = colour[2]


def fill_rect(buf, x0, y0, x1, y1, colour):
    """Fill an inclusive pixel rectangle."""
    if x1 < x0 or y1 < y0:
        return
    for y in range(max(0, y0), min(HEIGHT, y1 + 1)):
        base = y * WIDTH * 3
        for x in range(max(0, x0), min(WIDTH, x1 + 1)):
            idx = base + x * 3
            buf[idx] = colour[0]
            buf[idx + 1] = colour[1]
            buf[idx + 2] = colour[2]


def hline(buf, x0, x1, y, colour, thickness=1):
    """Draw a horizontal rule of the given thickness centred on y."""
    half = thickness // 2
    fill_rect(buf, x0, y - half, x1, y + half - (1 if thickness % 2 == 0 else 0), colour)


def vline(buf, x, y0, y1, colour, thickness=1):
    """Draw a vertical bar of the given thickness centred on x."""
    half = thickness // 2
    fill_rect(buf, x - half, y0, x + half - (1 if thickness % 2 == 0 else 0), y1, colour)


def ellipse(buf, cx, cy, rx, ry, colour):
    """Fill an axis-aligned ellipse centred at (cx, cy)."""
    if rx <= 0 or ry <= 0:
        put(buf, cx, cy, colour)
        return
    for dy in range(-ry, ry + 1):
        y = cy + dy
        if y < 0 or y >= HEIGHT:
            continue
        t = dy / ry
        w = rx * (1.0 - t * t) ** 0.5
        x0 = int(round(cx - w))
        x1 = int(round(cx + w))
        base = y * WIDTH * 3
        for x in range(max(0, x0), min(WIDTH, x1 + 1)):
            idx = base + x * 3
            buf[idx] = colour[0]
            buf[idx + 1] = colour[1]
            buf[idx + 2] = colour[2]


def draw_note_head(buf, cx, cy, colour=NOTE_HEAD):
    """Draw a filled note head centred on (cx, cy)."""
    ellipse(buf, cx, cy, HEAD_W // 2, HEAD_H // 2, colour)


def draw_stem(buf, cx, cy, up=True, colour=STEM):
    """Draw a stem attached to the right (up) or left (down) of the head."""
    if up:
        x = cx + HEAD_W // 2
        y0 = cy - 2
        y1 = y0 - STEM_LEN
    else:
        x = cx - HEAD_W // 2
        y0 = cy + 2
        y1 = y0 + STEM_LEN
    vline(buf, x, y1, y0, colour, STEM_W)


# ---------------------------------------------------------------------------
# 5x7 bitmap glyph renderer
# ---------------------------------------------------------------------------

def load_glyphs():
    """Import the shipped glyph table (font_data.py lives next to main.py)."""
    try:
        from font_data import GLYPHS
        return GLYPHS
    except Exception:
        # Fallback: a tiny built-in table so the program still runs if the
        # shipped font file is unavailable for any reason.
        return {
            " ": [0x00] * 7,
            "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
            "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
            "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
            "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
            "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
            "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
            "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
            "7": [0x1F, 0x10, 0x08, 0x04, 0x02, 0x02, 0x02],
            "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
            "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
            ":": [0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00],
            ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
            "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
        }


def draw_text(buf, text, x, y, glyphs, scale, colour):
    """Draw text with 5x7 glyphs scaled by `scale`.  Returns new x cursor."""
    cx = x
    for ch in text:
        rows = glyphs.get(ch)
        if rows is None:
            rows = glyphs.get(" ")
        if rows is None:
            cx += 6 * scale
            continue
        for ry, bits in enumerate(rows):
            for bx in range(5):
                if bits & (1 << (4 - bx)):
                    fill_rect(buf, cx + bx * scale, y + ry * scale,
                              cx + bx * scale + scale - 1,
                              y + ry * scale + scale - 1, colour)
        cx += 6 * scale
    return cx


# ---------------------------------------------------------------------------
# Melody parsing and staff mapping
# ---------------------------------------------------------------------------

NOTE_OFFSETS = {
    "C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
}


def parse_note(token):
    """Return (letter, octave) for a token like 'C4' or raise ValueError."""
    token = token.strip().upper()
    if len(token) < 2:
        raise ValueError("bad note token: %r" % token)
    letter = token[0]
    octave = int(token[1:])
    if letter not in NOTE_OFFSETS:
        raise ValueError("unknown note letter: %r" % letter)
    return letter, octave


def note_y(letter, octave):
    """Map a note to a vertical pixel position on the five-line staff.

    The five rules are the lines E4-G4-B4-D5-F5 (bottom to top).  A note's
    position is derived from its diatonic step index so that every note lands
    on a line or a space, with ledger lines drawn where needed.
    """
    # Diatonic step index relative to E4 (the bottom staff line).
    base = 4 * 7 + NOTE_OFFSETS["E"]      # E4
    step = (octave - 4) * 7 + NOTE_OFFSETS[letter]
    delta = step - base                    # steps above E4
    # Each staff step is half a staff gap.
    return STAFF_RULES[0] - (delta * STAFF_GAP / 2.0)


def needs_ledger(cy):
    """True when a note sits below the bottom staff line or above the top."""
    return cy > STAFF_RULES[0] + STAFF_GAP / 2.0 or cy < STAFF_RULES[4] - STAFF_GAP / 2.0


def draw_ledger(buf, cx, cy, colour=RULE):
    """Draw a short ledger line through a note head off the staff."""
    half = HEAD_W // 2 + 4
    hline(buf, cx - half, cx + half, int(round(cy)), colour, 2)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

def render(melody_tokens, melody_no):
    """Build the full 1024x1024 RGB buffer for the entry image."""
    buf = new_canvas()
    glyphs = load_glyphs()

    # --- Title -------------------------------------------------------------
    title = "Your Melody"
    title_w = len(title) * 6 * CAPTION_SCALE
    draw_text(buf, title, (WIDTH - title_w) // 2, CAPTION_Y, glyphs,
              CAPTION_SCALE, INK)

    # --- Subtitle: Melody No ------------------------------------------------
    caption = "Melody No. " + str(melody_no)
    cap_w = len(caption) * 6 * CAPTION_SCALE
    draw_text(buf, caption, (WIDTH - cap_w) // 2, CAPTION_Y + 70, glyphs,
              CAPTION_SCALE, ACCENT)

    # --- Staff rules ---------------------------------------------------------
    staff_left = 120
    staff_right = WIDTH - 120
    for ry in STAFF_RULES:
        hline(buf, staff_left, staff_right, ry, RULE, 2)

    # --- Barline at the end of the staff -----------------------------------
    vline(buf, staff_right, STAFF_RULES[0], STAFF_RULES[4], RULE, 2)
    vline(buf, staff_left, STAFF_RULES[0], STAFF_RULES[4], RULE, 2)

    # --- Notes ---------------------------------------------------------------
    n = len(melody_tokens)
    if n == 0:
        return buf
    span = staff_right - staff_left - 60
    step = span / max(1, n - 1) if n > 1 else 0
    start_x = staff_left + 40

    for i, token in enumerate(melody_tokens):
        letter, octave = parse_note(token)
        cx = int(round(start_x + i * step))
        cy = note_y(letter, octave)
        cy = int(round(cy))
        draw_note_head(buf, cx, cy)
        # Stems point up for low notes, down for high notes.
        draw_stem(buf, cx, cy, up=(cy > STAFF_RULES[2]))
        if needs_ledger(cy):
            draw_ledger(buf, cx, cy)

    # --- Footer: note names for legibility ---------------------------------
    footer_y = HEIGHT - 120
    footer = "  ".join(t.strip().upper() for t in melody_tokens)
    foot_w = len(footer) * 6 * (CAPTION_SCALE // 2)
    draw_text(buf, footer, (WIDTH - foot_w) // 2, footer_y, glyphs,
              CAPTION_SCALE // 2, LABEL)

    return buf


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")

    tokens = [t for t in melody.replace(",", " ").split() if t]
    if len(tokens) != 8:
        # Be forgiving: pad or trim so the renderer always gets eight notes.
        if len(tokens) < 8:
            tokens = tokens + ["C4"] * (8 - len(tokens))
        else:
            tokens = tokens[:8]

    buf = render(tokens, melody_no)

    rows = []
    for y in range(HEIGHT):
        row = bytes(buf[y * WIDTH * 3:(y + 1) * WIDTH * 3])
        rows.append(row)

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception:
        pass
    out_path = os.path.join(out_dir, "entry.png")
    write_png(out_path, WIDTH, HEIGHT, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
