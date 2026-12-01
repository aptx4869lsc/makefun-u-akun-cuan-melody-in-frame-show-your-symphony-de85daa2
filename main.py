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

from font_data import GLYPHS

OUTPUT_PATH = "/output/entry.png"

CANVAS_W = 1024
CANVAS_H = 1024

PAPER = (250, 248, 242)
INK = (28, 30, 38)
ACCENT = (176, 58, 46)
RULE = (206, 200, 188)
SOFT = (120, 116, 128)


def parse_melody(raw):
    """Split the MELODY string into eight note tokens."""
    tokens = raw.replace(",", " ").split()
    if len(tokens) != 8:
        raise ValueError("MELODY must contain exactly eight notes")
    return tokens


def parse_melody_no(raw):
    """Normalise the Melody No / Prelude Pass number."""
    digits = "".join(ch for ch in str(raw) if ch.isdigit())
    if not digits:
        raise ValueError("MELODY_NO must contain digits")
    return digits


def draw_text(canvas, x, y, text, scale=4, color=INK):
    """Blit 5x7 bitmap glyphs left-to-right starting at (x, y)."""
    cx = x
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            glyph = GLYPHS[" "]
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    px = cx + col * scale
                    py = y + row * scale
                    for dy in range(scale):
                        for dx in range(scale):
                            canvas[py + dy][px + dx] = color
        cx += 6 * scale
    return cx


def draw_staff(canvas, x, y, width, gap=26):
    """Draw five horizontal staff lines."""
    for i in range(5):
        yy = y + i * gap
        for xx in range(x, x + width):
            for dy in range(3):
                if yy + dy < CANVAS_H:
                    canvas[yy + dy][xx] = INK
    return y + 4 * gap


def draw_note(canvas, cx, top, glyph, stem_up=True):
    """Draw one note head plus stem and flag."""
    half = 22
    for dy in range(-half, half + 1):
        span = int((half * half - dy * dy) ** 0.5)
        for dx in range(-span, span + 1):
            py = top + dy
            px = cx + dx
            if 0 <= py < CANVAS_H and 0 <= px < CANVAS_W:
                canvas[py][px] = INK
    stem_x = cx + half - 2 if stem_up else cx - half + 1
    stem_y0 = top - 78 if stem_up else top + 58
    stem_y1 = top + (1 if stem_up else -1)
    for yy in range(stem_y0, stem_y1):
        if 0 <= yy < CANVAS_H:
            for dx in range(3):
                xx = stem_x + dx
                if 0 <= xx < CANVAS_W:
                    canvas[yy][xx] = INK
    flag_y = stem_y0 if stem_up else stem_y0
    for yy in range(flag_y, flag_y + 26):
        if 0 <= yy < CANVAS_H:
            for dx in range(22):
                xx = stem_x + 3 + dx
                if 0 <= xx < CANVAS_W:
                    canvas[yy][xx] = INK


def draw_barline(canvas, x, y, height):
    for dx in range(3):
        xx = x + dx
        if 0 <= xx < CANVAS_W:
            for yy in range(y, y + height):
                if 0 <= yy < CANVAS_H:
                    canvas[yy][xx] = INK


def render(melody, melody_no):
    """Render the full 1024x1024 entry image."""
    canvas = [[PAPER for _ in range(CANVAS_W)] for _ in range(CANVAS_H)]

    draw_text(canvas, 96, 96, "SYMPHONY PRELUDE", scale=6, color=ACCENT)
    draw_text(canvas, 96, 168, "YOUR MELODY", scale=4, color=SOFT)

    staff_top = 300
    staff_bottom = draw_staff(canvas, 96, staff_top, 832)

    step = 96
    start_x = 132
    for i, note in enumerate(melody):
        cx = start_x + i * step
        draw_note(canvas, cx, staff_top + 52, note, stem_up=(i % 2 == 0))
        label = note.replace("#", "#")
        draw_text(canvas, cx - 14, staff_bottom + 34, label, scale=3, color=SOFT)
        if i == 3:
            draw_barline(canvas, cx + 52, staff_top - 18, 4 * 26 + 36)

    draw_text(canvas, 96, 640, "MELODY NO", scale=4, color=SOFT)
    draw_text(canvas, 300, 632, melody_no, scale=8, color=ACCENT)

    draw_text(canvas, 96, 760, "EIGHT NOTES  CLEARLY PRESENTED", scale=3, color=SOFT)

    border = 24
    for yy in range(CANVAS_H):
        for dx in range(border):
            canvas[yy][dx] = INK
            canvas[yy][CANVAS_W - 1 - dx] = INK
    for xx in range(CANVAS_W):
        for dx in range(border):
            canvas[dx][xx] = INK
            canvas[CANVAS_H - 1 - dx][xx] = INK

    return canvas


def encode_png(canvas):
    """Encode an RGB canvas as a PNG byte string."""
    raw = bytearray()
    for row in canvas:
        raw.append(0)
        for px in row:
            raw.extend(px)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF
        )

    ihdr = struct.pack(">IIBBBBB", CANVAS_W, CANVAS_H, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def main():
    melody = parse_melody(os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4"))
    melody_no = parse_melody_no(os.environ.get("MELODY_NO", "142"))
    canvas = render(melody, melody_no)
    png = encode_png(canvas)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "wb") as fh:
        fh.write(png)
    print("wrote %s (%d bytes)" % (OUTPUT_PATH, len(png)))


if __name__ == "__main__":
    main()
