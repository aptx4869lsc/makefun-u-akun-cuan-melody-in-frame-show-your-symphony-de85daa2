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
CANVAS_SIZE = 1024

# ---------------------------------------------------------------------------
# Colour palette (RGB)
# ---------------------------------------------------------------------------
BG = (250, 248, 244)          # warm off-white paper
PANEL = (255, 255, 255)       # white card
INK = (28, 32, 46)            # near-black text
ACCENT = (46, 88, 178)        # deep blue for the staff
NOTE_HEAD = (24, 28, 40)      # solid note heads
NOTE_STEM = (24, 28, 40)      # note stems
TITLE = (24, 28, 40)          # title text
SUBTITLE = (90, 96, 112)      # muted subtitle
RULE = (210, 214, 224)        # hairline rules
BORDER = (226, 230, 240)      # card border

# ---------------------------------------------------------------------------
# Minimal PNG writer (RGB, no interlace)
# ---------------------------------------------------------------------------

def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def write_png(path: str, pixels: list, width: int, height: int) -> None:
    """Write an RGB PNG from a flat list of (r, g, b) tuples."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        row = pixels[y * width:(y + 1) * width]
        for (r, g, b) in row:
            raw.append(r)
            raw.append(g)
            raw.append(b)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)

    with open(path, "wb") as fh:
        fh.write(signature)
        fh.write(_png_chunk(b"IHDR", ihdr))
        fh.write(_png_chunk(b"IDAT", idat))
        fh.write(_png_chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Drawing helpers on a flat pixel buffer
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width: int, height: int, bg: tuple):
        self.width = width
        self.height = height
        self.pixels = [list(bg) for _ in range(width * height)]

    def set(self, x: int, y: int, color: tuple) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y * self.width + x] = list(color)

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, color: tuple) -> None:
        for y in range(max(0, y0), min(self.height, y1)):
            base = y * self.width
            for x in range(max(0, x0), min(self.width, x1)):
                self.pixels[base + x] = list(color)

    def hline(self, x0: int, x1: int, y: int, color: tuple, thickness: int = 1) -> None:
        for t in range(thickness):
            self.fill_rect(x0, y + t, x1, y + t + 1, color)

    def vline(self, x: int, y0: int, y1: int, color: tuple, thickness: int = 1) -> None:
        for t in range(thickness):
            self.fill_rect(x + t, y0, x + t + 1, y1, color)

    def rect(self, x0: int, y0: int, x1: int, y1: int, color: tuple, thickness: int = 1) -> None:
        self.hline(x0, x1, y0, color, thickness)
        self.hline(x0, x1, y1 - thickness, color, thickness)
        self.vline(x0, y0, y1, color, thickness)
        self.vline(x1 - thickness, y0, y1, color, thickness)

    def fill_ellipse(self, cx: int, cy: int, rx: int, ry: int, color: tuple) -> None:
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            for x in range(cx - rx, cx + rx + 1):
                dx = (x - cx) / rx
                if dx * dx + dy * dy <= 1.0:
                    self.set(x, y, color)

    def text(self, x: int, y: int, message: str, color: tuple, scale: int = 2) -> None:
        """Blit 5x7 bitmap glyphs; each pixel becomes scale x scale block."""
        cx = x
        for ch in message:
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row, bits in enumerate(glyph):
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.fill_rect(
                            cx + col * scale,
                            y + row * scale,
                            cx + (col + 1) * scale,
                            y + (row + 1) * scale,
                            color,
                        )
            cx += 6 * scale

    def save(self, path: str) -> None:
        write_png(path, self.pixels, self.width, self.height)


# ---------------------------------------------------------------------------
# Music notation helpers
# ---------------------------------------------------------------------------

# Diatonic staff positions: index 0 is the top line, 4 is the bottom line.
# A note's vertical offset is (index - 4) * step, so middle-line notes sit on
# the line and notes above/below shift by whole steps.
STAFF_INDICES = {"F5": 0, "E5": 1, "D5": 2, "C5": 3, "B4": 4,
                 "A4": 5, "G4": 6, "F4": 7, "E4": 8}

NOTE_NAMES = {"C", "D", "E", "F", "G", "A", "B"}


def parse_note(token: str):
    """Return (letter, octave) for a token like 'C4'; None if unparseable."""
    token = token.strip().upper()
    if len(token) < 2:
        return None
    letter, octave = token[0], token[1:]
    if letter not in NOTE_NAMES or not octave.isdigit():
        return None
    return letter, int(octave)


def staff_index(letter: str, octave: int) -> int:
    """Vertical staff index for a note; falls back to a middle position."""
    key = f"{letter}{octave}"
    return STAFF_INDICES.get(key, 4)


def needs_letter(letter: str, octave: int) -> bool:
    """True when the note sits off the standard five-line staff."""
    return staff_index(letter, octave) < 0 or staff_index(letter, octave) > 8


# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------

MARGIN_X = 96
MARGIN_TOP = 150
MARGIN_BOTTOM = 120
STAFF_X0 = MARGIN_X + 40
STAFF_X1 = CANVAS_SIZE - MARGIN_X - 40
NOTE_SPACING = (STAFF_X1 - STAFF_X0) // 8
HEAD_RX = 17
HEAD_RY = 12
STEM_HEIGHT = 74


def draw_staff(canvas: Canvas, top: int, step: int) -> None:
    """Draw five horizontal staff lines and a thin barline at each end."""
    for i in range(5):
        y = top + i * step
        canvas.hline(STAFF_X0, STAFF_X1, y, ACCENT, 2)
    bar_w = 6
    canvas.fill_rect(STAFF_X0 - bar_w, top - 18, STAFF_X0, top + 4 * step + 18, ACCENT)
    canvas.fill_rect(STAFF_X1, top - 18, STAFF_X1 + bar_w, top + 4 * step + 18, ACCENT)


def draw_note(canvas: Canvas, x: int, top: int, step: int, letter: str, octave: int) -> None:
    """Draw one note head at the correct staff position with an up-stem."""
    idx = staff_index(letter, octave)
    y = top + (idx - 4) * step
    canvas.fill_ellipse(x, y, HEAD_RX, HEAD_RY, NOTE_HEAD)
    stem_x = x + HEAD_RX - 3
    canvas.vline(stem_x, y - STEM_HEIGHT, y + 4, NOTE_STEM, 4)
    if needs_letter(letter, octave):
        label = f"{letter}{octave}"
        canvas.text(x - 8, y + HEAD_RY + 10, label, SUBTITLE, scale=1)


def render(melody: str, melody_no: str) -> None:
    canvas = Canvas(CANVAS_SIZE, CANVAS_SIZE, BG)

    # Card background with a tidy border.
    card_x0, card_y0 = 48, 48
    card_x1, card_y1 = CANVAS_SIZE - 48, CANVAS_SIZE - 48
    canvas.fill_rect(card_x0, card_y0, card_x1, card_y1, PANEL)
    canvas.rect(card_x0, card_y0, card_x1, card_y1, BORDER, 3)

    # Title block.
    canvas.text(card_x0 + 56, card_y0 + 44, "YOUR MELODY", TITLE, scale=4)
    canvas.text(card_x0 + 56, card_y0 + 104, "SYMPHONY PRELUDE", SUBTITLE, scale=2)
    canvas.hline(card_x0 + 56, card_x1 - 56, card_y0 + 148, RULE, 2)

    # Staff geometry.
    step = 26
    staff_top = MARGIN_TOP
    draw_staff(canvas, staff_top, step)

    # Eight notes evenly spaced across the staff.
    tokens = melody.split()
    for i in range(8):
        parsed = parse_note(tokens[i]) if i < len(tokens) else None
        x = STAFF_X0 + NOTE_SPACING // 2 + i * NOTE_SPACING
        if parsed is None:
            canvas.fill_ellipse(x, staff_top + 2 * step, 6, 6, SUBTITLE)
            continue
        letter, octave = parsed
        draw_note(canvas, x, staff_top, step, letter, octave)

    # Melody No / Prelude Pass number, clearly legible.
    label_y = card_y1 - 150
    canvas.text(card_x0 + 56, label_y, "MELODY NO", SUBTITLE, scale=2)
    canvas.text(card_x0 + 56, label_y + 34, melody_no, TITLE, scale=6)
    canvas.text(card_x1 - 360, label_y + 40, "PRELUDE PASS", SUBTITLE, scale=2)
    canvas.hline(card_x0 + 56, card_x1 - 56, card_y1 - 56, RULE, 2)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    canvas.save(OUTPUT_PATH)


def main() -> None:
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    render(melody, melody_no)


if __name__ == "__main__":
    main()
