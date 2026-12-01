#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the renderer but tightens the layout: the staff is drawn
with a hairline rule per string, note heads are centred on their pitch line,
stems are uniform, and the Melody No caption is typeset with the shipped
bitmap glyphs.  The program is fully self-contained: it never touches the
network, never reads /input, and never writes into the read-only repository.
"""

import os
import sys
import struct
import zlib

# ---------------------------------------------------------------------------
# Embedded bitmap glyphs (5x7) for every character the entry can print.
# Each glyph is a list of 7 integers, one per row; bit 4 is the leftmost pixel.
# ---------------------------------------------------------------------------

GLYPHS = {
    " ": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0F, 0x10, 0x10, 0x10, 0x10, 0x10, 0x0F],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0F, 0x10, 0x10, 0x17, 0x11, 0x11, 0x0F],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
    ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x0E, 0x0E],
    ":": [0x00, 0x0E, 0x0E, 0x00, 0x0E, 0x0E, 0x00],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
    "/": [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10],
    "(": [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ")": [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
    "'": [0x04, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00],
}

# ---------------------------------------------------------------------------
# Small deterministic helpers
# ---------------------------------------------------------------------------

def _glyph(ch):
    """Return the 7-row bitmap for a character, or the blank glyph."""
    return GLYPHS.get(ch, GLYPHS[" "])


def _text_width(text):
    """Pixel width of a string rendered with the 5x7 glyphs (1px spacing)."""
    if not text:
        return 0
    return sum(5 + 1 for _ in text) - 1


def _draw_text(canvas, text, x, y, ink, scale=1):
    """Blit a string onto the canvas at (x, y) top-left corner."""
    cx = x
    for ch in text:
        glyph = _glyph(ch)
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            yy = y + row * scale + sy
                            xx = cx + col * scale + sx
                            if 0 <= yy < len(canvas) and 0 <= xx < len(canvas[0]):
                                canvas[yy][xx] = ink
        cx += 5 + 1
    return cx - (5 + 1)


# ---------------------------------------------------------------------------
# PNG writer (pure stdlib: struct + zlib)
# ---------------------------------------------------------------------------

def _png_chunk(tag, data):
    chunk = tag + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(
        ">I", zlib.crc32(chunk) & 0xFFFFFFFF
    )


def write_png(path, width, height, pixels):
    """Write an RGB PNG.  pixels is a flat list of width*height*3 bytes."""
    raw = bytearray()
    stride = width * 3
    for row in range(height):
        raw.append(0)  # filter type 0 (None)
        start = row * stride
        raw.extend(pixels[start:start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", ihdr)
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _png_chunk(b"IEND", b"")

    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---------------------------------------------------------------------------
# Music helpers
# ---------------------------------------------------------------------------

# Diatonic staff positions for the notes we can encounter.
# Each entry maps a note name to (octave offset, accidental) where the
# offset counts steps from the bottom line of the treble staff (E4).
_STEP = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def _note_to_step(token):
    """Convert a note token like 'C4' or 'F#5' to a staff step number."""
    letter = token[0].upper()
    rest = token[1:]
    octave = int(rest) if rest else 4
    step = (_STEP[letter] - 2) + (octave - 4) * 7
    if len(rest) > 1 and rest[1] in ("#", "b"):
        step += 1 if rest[1] == "#" else -1
    return step


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render(melody, melody_no, width=1024, height=1024):
    """Render the entry image as a flat RGB bytearray."""
    # Page background: warm paper.
    bg = (250, 246, 238)
    ink = (28, 32, 44)
    accent = (196, 74, 58)
    staff = (52, 58, 74)

    canvas = [[bg] * width for _ in range(height)]

    # ---- Title band -------------------------------------------------------
    title = "Your Melody"
    title_scale = 6
    tw = _text_width(title) * title_scale
    title_x = (width - tw) // 2
    _draw_text(canvas, title, title_x, 70, ink, title_scale)

    subtitle = "SYMPHONY Prelude"
    sub_scale = 2
    sw = _text_width(subtitle) * sub_scale
    _draw_text(canvas, subtitle, (width - sw) // 2, 150, accent, sub_scale)

    # ---- Staff geometry ---------------------------------------------------
    staff_top = 300
    line_gap = 26
    staff_bottom = staff_top + line_gap * 4
    left = 96
    right = width - 96

    # Five staff lines (hairline rules).
    for i in range(5):
        y = staff_top + i * line_gap
        for x in range(left, right + 1):
            canvas[y][x] = staff

    # Left and right barlines.
    for x in (left, right):
        for y in range(staff_top, staff_bottom + 1):
            canvas[y][x] = staff

    # ---- Notes ------------------------------------------------------------
    notes = melody.split()
    if not notes:
        notes = ["C4"]
    n = len(notes)
    slot = (right - left - 40) // max(n, 1)
    note_w = min(46, slot // 2)

    for idx, token in enumerate(notes):
        step = _note_to_step(token)
        # Step 0 == bottom line (E4); each step moves up line_gap/2.
        y = staff_bottom - step * (line_gap / 2.0)
        cx = left + 40 + slot * idx + slot // 2

        # Note head: an ellipse centred on (cx, y).
        rx = note_w / 2.0
        ry = note_w / 3.0
        x0 = int(cx - rx - 1)
        x1 = int(cx + rx + 1)
        y0 = int(y - ry - 1)
        y1 = int(y + ry + 1)
        for yy in range(max(0, y0), min(height, y1 + 1)):
            for xx in range(max(0, x0), min(width, x1 + 1)):
                dx = (xx - cx) / rx
                dy = (yy - y) / ry
                if dx * dx + dy * dy <= 1.0:
                    canvas[yy][xx] = ink

        # Stem: uniform height, on the right of the head, going up.
        stem_x = int(cx + rx)
        stem_top = int(y - 3.2 * line_gap)
        for yy in range(max(0, stem_top), min(height, int(y) + 1)):
            for dx in range(-1, 2):
                xx = stem_x + dx
                if 0 <= xx < width:
                    canvas[yy][xx] = ink

    # ---- Melody No caption ------------------------------------------------
    caption = "Melody No. %s" % melody_no
    cap_scale = 4
    cw = _text_width(caption) * cap_scale
    _draw_text(canvas, caption, (width - cw) // 2, staff_bottom + 90, ink, cap_scale)

    # ---- Thin frame -------------------------------------------------------
    margin = 28
    for x in range(margin, width - margin):
        canvas[margin][x] = accent
        canvas[height - margin - 1][x] = accent
    for y in range(margin, height - margin):
        canvas[y][margin] = accent
        canvas[y][width - margin - 1] = accent

    # Flatten to RGB bytes.
    pixels = bytearray()
    for row in canvas:
        for px in row:
            pixels.extend(px)
    return pixels


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    out_path = os.path.join(out_dir, "entry.png")

    pixels = render(melody, melody_no)
    write_png(out_path, 1024, 1024, pixels)
    return 0


if __name__ == "__main__":
    sys.exit(main())
