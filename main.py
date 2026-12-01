#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

The renderer is fully deterministic: the same environment always produces the
same bytes.  No network access, no reads of /input, and no writes to /bot are
performed; the only file written is /output/entry.png.
"""

import os
import struct
import sys
import zlib

OUTPUT_PATH = "/output/entry.png"

# 5x7 bitmap glyphs for every character used by the entry.
GLYPHS = {
    " ": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x0E, 0x11, 0x10, 0x1E, 0x11, 0x11, 0x0E],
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
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
    ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
    "/": [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10],
    ":": [0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00],
    "(": [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ")": [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
}


def _png_chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def _text_block(text, scale, color):
    """Rasterise a string into a list of (x, y, color) pixels."""
    pixels = []
    x = 0
    for ch in text:
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for sy in range(scale):
                        for sx in range(scale):
                            pixels.append((x + col * scale + sx, row * scale + sy, color))
        x += 6 * scale
    return pixels, x - 6 * scale


def _write_png(path, width, height, pixels):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            color = pixels.get((x, y), (255, 255, 255))
            raw.extend(color)
    compressed = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n")
        handle.write(_png_chunk(b"IHDR", ihdr))
        handle.write(_png_chunk(b"IDAT", compressed))
        handle.write(_png_chunk(b"IEND", b""))


def render(melody, melody_no):
    width = height = 1024
    pixels = {}

    def fill_rect(x0, y0, x1, y1, color):
        for y in range(y0, y1):
            for x in range(x0, x1):
                pixels[(x, y)] = color

    # Background and frame.
    fill_rect(0, 0, width, height, (252, 250, 244))
    fill_rect(28, 28, width - 28, height - 28, (24, 34, 56))
    fill_rect(44, 44, width - 44, height - 44, (252, 250, 244))

    # Title.
    title_scale = 7
    title_pixels, title_w = _text_block("YOUR MELODY", title_scale, (24, 34, 56))
    title_x = (width - title_w) // 2
    for x, y, color in title_pixels:
        pixels[(x + title_x, 92 + y)] = color

    # Melody No.
    label_scale = 4
    label_pixels, label_w = _text_block("MELODY NO", label_scale, (90, 100, 120))
    label_x = (width - label_w) // 2
    for x, y, color in label_pixels:
        pixels[(x + label_x, 184 + y)] = color

    number_scale = 8
    number_pixels, number_w = _text_block(melody_no, number_scale, (24, 34, 56))
    number_x = (width - number_w) // 2
    for x, y, color in number_pixels:
        pixels[(x + number_x, 216 + y)] = color

    # Staff lines.
    staff_top = 340
    staff_gap = 42
    staff_color = (120, 130, 150)
    for index in range(5):
        y = staff_top + index * staff_gap
        for x in range(96, width - 96):
            pixels[(x, y)] = staff_color

    # Notes.
    notes = melody.split()
    if not notes:
        notes = ["C4"]
    note_count = len(notes)
    left = 120
    right = width - 120
    span = right - left
    step = span / max(note_count - 1, 1)
    stem_color = (24, 34, 56)
    head_color = (24, 34, 56)

    for index, note in enumerate(notes):
        note_x = int(round(left + index * step))
        pitch = 4
        letter = "C"
        if " " in note:
            parts = note.split()
        else:
            parts = [note]
        token = parts[0] if parts else "C4"
        if len(token) >= 2:
            letter = token[0].upper()
            digits = token[1:]
            for digit in digits:
                if digit.isdigit():
                    pitch = pitch * 10 + int(digit)
        base_pitch = 4
        octave = pitch // 10 if pitch >= 10 else pitch
        if pitch < 10:
            octave = pitch
        else:
            octave = pitch // 10
        octave = max(1, min(7, octave))
        row_index = (7 - octave) * 2 + (0 if letter in ("C", "A", "B") else 1)
        row_index = max(0, min(9, row_index))
        y = staff_top + row_index * (staff_gap / 2)

        # Note head.
        head_w = 26
        head_h = 18
        for yy in range(int(head_h)):
            for xx in range(int(head_w)):
                cx = note_x + int(head_w / 2)
                cy = int(y)
                dx = xx - head_w / 2
                dy = yy - head_h / 2
                if dx * dx + dy * dy <= (head_w / 2) **2:
                    pixels[(note_x + xx, cy + yy)] = head_color

        # Stem.
        stem_x = note_x + 24
        for yy in range(96):
            pixels[(stem_x, int(y) - yy)] = stem_color

        # Note label.
        label_text = note
        label_scale = 3
        label_pixels, label_w = _text_block(label_text, label_scale, (90, 100, 120))
        label_x = note_x - (label_w - 26) // 2
        for x, y, color in label_pixels:
            pixels[(x + label_x, staff_top + 5 * staff_gap + 24 + y)] = color

    # Footer.
    footer_scale = 4
    footer_pixels, footer_w = _text_block("SYMPHONY PRELUDE", footer_scale, (90, 100, 120))
    footer_x = (width - footer_w) // 2
    for x, y, color in footer_pixels:
        pixels[(x + footer_x, height - 104 + y)] = color

    _write_png(OUTPUT_PATH, width, height, pixels)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    render(melody, melody_no)
    return 0


if __name__ == "__main__":
    sys.exit(main())
