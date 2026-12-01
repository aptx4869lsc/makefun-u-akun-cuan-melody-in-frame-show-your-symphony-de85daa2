#!/usr/bin/env python3
"""Melody in Frame: Show Your SYMPHONY Prelude Notes.

Reads the entrant's personal eight-note melody from the environment, renders a
clean, legible PNG of the "Your Melody" section (eight notes plus the Melody
No / Prelude Pass number) and writes it to /output/entry.png.

Only the Python standard library is used; no third-party dependencies.

This revision keeps the same renderer but tightens the layout: the staff is
drawn with a hairline rule per string, note heads are centred on their
pitch line, stems are uniform, and the Melody No caption is typeset with the
bitmap glyphs from font_data.py so the number stays crisp at any scale.
"""

import os
import struct
import zlib

from font_data import GLYPHS

WIDTH = 1024
HEIGHT = 1024

PAPER = (250, 248, 242)
INK = (28, 30, 38)
ACCENT = (150, 60, 55)
RULE = (70, 74, 88)

STAFF_TOP = 300
STAFF_GAP = 44
STAFF_LINES = 5

NOTE_LEFT = 150
NOTE_SPACING = 92
NOTE_RADIUS = 26


def parse_melody(raw):
    notes = raw.replace(",", " ").split()
    if len(notes) != 8:
        raise SystemExit("MELODY must contain exactly eight notes")
    parsed = []
    for token in notes:
        letter = token[0].upper()
        if len(token) > 1 and token[1] in ("#", "b"):
            offset = 1 if token[1] == "#" else -1
            base = token[2:]
        else:
            offset = 0
            base = token[1:]
        octave = int(base) if base else 4
        semitone = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]
        parsed.append((letter, offset, octave, semitone + offset + 12 * (octave - 4)))
    return parsed


def pitch_to_y(semitone):
    """Map a semitone offset to a staff y coordinate (treble clef)."""
    top_line = STAFF_TOP
    step = STAFF_GAP / 2.0
    # E4 sits on the top line of a five-line staff drawn top-down.
    reference = 4 * 12
    return top_line + (semitone - reference) * step / 6.0


class Canvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        self.fill(PAPER)

    def fill(self, color):
        r, g, b = color
        row = bytes((r, g, b)) * self.width
        for y in range(self.height):
            start = y * self.width * 3
            self.pixels[start:start + self.width * 3] = row

    def blend(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        idx = (y * self.width + x) * 3
        r, g, b = color
        a = max(0.0, min(1.0, alpha))
        if a >= 1.0:
            self.pixels[idx] = r
            self.pixels[idx + 1] = g
            self.pixels[idx + 2] = b
            return
        old = (self.pixels[idx], self.pixels[idx + 1], self.pixels[idx + 2])
        self.pixels[idx] = int(old[0] * (1 - a) + r * a)
        self.pixels[idx + 1] = int(old[1] * (1 - a) + g * a)
        self.pixels[idx + 2] = int(old[2] * (1 - a) + b * a)

    def disc(self, cx, cy, radius, color):
        r2 = radius * radius
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx * dx + dy * dy <= r2:
                    self.blend(cx + dx, cy + dy, color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.blend(xx, yy, color)

    def hline(self, x, y, length, color, weight=2):
        for dy in range(weight):
            for xx in range(x, x + length):
                self.blend(xx, y + dy, color)

    def vline(self, x, y, length, color, weight=2):
        for dy in range(length):
            for xx in range(x - (weight // 2), x + (weight - weight // 2)):
                self.blend(xx, y + dy, color)

    def glyph(self, ch, x, y, scale, color):
        rows = GLYPHS.get(ch)
        if not rows:
            return
        for ry, bits in enumerate(rows):
            for bx in range(5):
                if bits & (1 << (4 - bx)):
                    for sy in range(scale):
                        for sx in range(scale):
                            self.blend(x + bx * scale + sx, y + ry * scale + sy, color)

    def text(self, message, x, y, scale, color):
        cx = x
        for ch in message:
            self.glyph(ch, cx, y, scale, color)
            cx += 6 * scale
        return cx

    def write_png(self, path):
        def chunk(tag, data):
            raw = tag + data
            return struct.pack(">I", len(data)) + raw + struct.pack(">I", zlib.crc32(raw) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        lines = []
        for y in range(self.height):
            line = bytearray()
            base = y * self.width * 3
            line.append(0)
            line.extend(self.pixels[base:base + self.width * 3])
            lines.append(bytes(line))
        idat = zlib.compress(b"".join(lines), 9)
        with open(path, "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\n")
            fh.write(chunk(b"IHDR", ihdr))
            fh.write(chunk(b"IDAT", idat))
            fh.write(chunk(b"IEND", b""))


def draw_staff(canvas):
    for i in range(STAFF_LINES):
        y = STAFF_TOP + i * STAFF_GAP
        canvas.hline(110, y, 804, RULE, 2)


def draw_notes(canvas, notes):
    for index, (letter, offset, octave, semitone) in enumerate(notes):
        cx = NOTE_LEFT + index * NOTE_SPACING
        cy = pitch_to_y(semitone)
        canvas.disc(cx, cy, NOTE_RADIUS, INK)
        stem_x = cx + NOTE_RADIUS - 4
        canvas.vline(stem_x, cy - 110, 110, INK, 3)
        label = letter + ("#" if offset > 0 else "b" if offset < 0 else "")
        canvas.text(label, cx - 6, cy + 40, 3, ACCENT)


def draw_caption(canvas, melody_no):
    canvas.text("MELODY NO", 150, 640, 4, INK)
    canvas.text(str(melody_no), 150, 700, 8, ACCENT)
    canvas.text("YOUR MELODY", 150, 180, 5, INK)
    canvas.hline(150, 260, 724, RULE, 2)


def main():
    melody = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    notes = parse_melody(melody)

    canvas = Canvas(WIDTH, HEIGHT)
    draw_caption(canvas, melody_no)
    draw_staff(canvas)
    draw_notes(canvas, notes)

    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    canvas.write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
