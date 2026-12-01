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

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

WIDTH = 1024
HEIGHT = 1024
BG = (250, 248, 244)          # warm ivory paper
INK = (28, 32, 40)            # near-black staff ink
ACCENT = (150, 60, 60)        # muted crimson for the pass number
RULE = (60, 66, 78)           # staff line colour
NOTE_FILL = (24, 28, 36)      # note head fill
NOTE_EDGE = (10, 12, 16)      # note head outline
STEM = (24, 28, 36)           # stem colour

PITCHES = {
    "C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6,
}


def parse_melody(raw):
    """Parse 'C4 E4 G4 ...' into a list of (letter, octave) pairs."""
    notes = []
    for token in raw.replace(",", " ").split():
        token = token.strip().upper()
        if not token:
            continue
        letter = token[0]
        octave = int(token[1:]) if len(token) > 1 else 4
        if letter not in PITCHES:
            raise ValueError("unknown note letter: %r" % token)
        notes.append((letter, octave))
    if len(notes) != 8:
        raise ValueError("MELODY must contain exactly eight notes, got %d" % len(notes))
    return notes


def pitch_index(letter, octave):
    """Map a note to a staff position index (higher = higher on the staff)."""
    step = PITCHES[letter]
    return (octave - 4) * 7 + step


# ---------------------------------------------------------------------------
# Drawing primitives (pure Python, no external libs)
# ---------------------------------------------------------------------------

def new_canvas():
    return [[BG for _ in range(WIDTH)] for _ in range(HEIGHT)]


def fill_rect(canvas, x, y, w, h, colour):
    x0, x1 = max(0, x), min(WIDTH, x + w)
    y0, y1 = max(0, y), min(HEIGHT, y + h)
    for row in range(y0, y1):
        target = canvas[row]
        for col in range(x0, x1):
            target[col] = colour


def draw_line(canvas, x0, y0, x1, y1, colour, thickness=2):
    """Bresenham line with a small thickness for a crisp hairline look."""
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    half = thickness // 2
    while True:
        for oy in range(-half, half + 1):
            for ox in range(-half, half + 1):
                px, py = x + ox, y + oy
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    canvas[py][px] = colour
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy


def draw_circle(canvas, cx, cy, radius, colour, fill=True):
    """Filled or outlined circle used for note heads."""
    r2 = radius * radius
n    for yy in range(-radius, radius + 1):
        for xx in range(-radius, radius + 1):
            d2 = xx * xx + yy * yy
            if d2 <= r2:
                px, py = cx + xx, cy + yy
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    canvas[py][px] = colour
    if not fill:
        # draw a thin ring by clearing the inner disc
        inner = max(1, radius - 3)
        ir2 = inner * inner
        for yy in range(-inner, inner + 1):
            for xx in range(-inner, inner + 1):
                if xx * xx + yy * yy <= ir2:
                    px, py = cx + xx, cy + yy
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        canvas[py][px] = BG


def draw_ellipse(canvas, cx, cy, rx, ry, colour, fill=True):
    """Slanted note head: an ellipse rotated slightly for a hand-drawn feel."""
    import math
    cos_a = math.cos(math.radians(-20))
    sin_a = math.sin(math.radians(-20))
    for yy in range(-ry, ry + 1):
        for xx in range(-rx, rx + 1):
            if (xx / rx) ** 2 + (yy / ry) ** 2 <= 1.0:
                rx2 = xx * cos_a - yy * sin_a
                ry2 = xx * sin_a + yy * cos_a
                px, py = int(cx + rx2), int(cy + ry2)
                if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                    canvas[py][px] = colour
    if not fill:
        inner_rx = max(1, rx - 3)
        inner_ry = max(1, ry - 3)
        for yy in range(-inner_ry, inner_ry + 1):
            for xx in range(-inner_rx, inner_rx + 1):
                if (xx / inner_rx) ** 2 + (yy / inner_ry) ** 2 <= 1.0:
                    rx2 = xx * cos_a - yy * sin_a
                    ry2 = xx * sin_a + yy * cos_a
                    px, py = int(cx + rx2), int(cy + ry2)
                    if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                        canvas[py][px] = BG


def draw_text(canvas, text, x, y, colour, scale=2):
    """Typeset text using the 5x7 bitmap glyphs from font_data.py."""
    for ch in text:
        glyph = GLYPHS.get(ch)
        if glyph is None:
            glyph = GLYPHS[" "]
        for row_bits, row in enumerate(glyph):
            for col in range(5):
                if row_bits & (1 << (4 - col)):
                    fill_rect(canvas, x + col * scale, y + row * scale,
                              scale, scale, colour)
        x += 6 * scale
    return x


# ---------------------------------------------------------------------------
# Staff geometry
# ---------------------------------------------------------------------------

STAFF_TOP = 300
STAFF_BOTTOM = 620
LINE_GAP = (STAFF_BOTTOM - STAFF_TOP) / 4.0
STAFF_LEFT = 120
STAFF_RIGHT = 904


def staff_y_for_index(index):
    """Y coordinate of the line/space for a given pitch index.

    Middle C (index 0) sits on the first ledger line below the staff.
    """
    # index 0 -> one line gap below the bottom line
    return STAFF_BOTTOM + LINE_GAP * (2 - index)


def draw_staff(canvas):
    for i in range(5):
        y = int(STAFF_TOP + i * LINE_GAP)
        draw_line(canvas, STAFF_LEFT, y, STAFF_RIGHT, y, RULE, thickness=2)
    # barlines
    for x in (STAFF_LEFT, STAFF_RIGHT):
        draw_line(canvas, x, STAFF_TOP, x, STAFF_BOTTOM, RULE, thickness=3)
    # final double bar
    draw_line(canvas, STAFF_RIGHT - 10, STAFF_TOP, STAFF_RIGHT - 10, STAFF_BOTTOM,
              RULE, thickness=3)


def draw_ledger_lines(canvas, index):
    """Draw ledger lines for notes far above or below the staff."""
    if index < 0:
        for k in range(-1, index - 1, -1):
            y = int(STAFF_BOTTOM + LINE_GAP * (2 - k))
            draw_line(canvas, STAFF_LEFT + 20, y, STAFF_RIGHT - 20, y, RULE, 2)
    elif index > 8:
        for k in range(9, index + 1, 2):
            y = int(STAFF_TOP - (k - 8) * LINE_GAP)
            if y >= 0:
                draw_line(canvas, STAFF_LEFT + 20, y, STAFF_RIGHT - 20, y, RULE, 2)


# ---------------------------------------------------------------------------
# Note rendering
# ---------------------------------------------------------------------------

NOTE_RX = 17
NOTE_RY = 13
STEM_LEN = 74


def draw_note(canvas, cx, index):
    cy = staff_y_for_index(index)
    draw_ledger_lines(canvas, index)
    # note head (filled ellipse, slightly tilted)
    draw_ellipse(canvas, cx, cy, NOTE_RX, NOTE_RY, NOTE_FILL, fill=True)
    # stem: down if the note is in the upper half, up otherwise
    if index >= 4:
        draw_line(canvas, cx + NOTE_RX - 2, cy, cx + NOTE_RX - 2, cy + STEM_LEN,
                  STEM, 3)
    else:
        draw_line(canvas, cx - NOTE_RX + 2, cy, cx - NOTE_RX + 2, cy - STEM_LEN,
                  STEM, 3)


# ---------------------------------------------------------------------------
# PNG writer (stdlib only)
# ---------------------------------------------------------------------------

def write_png(path, canvas):
    height = len(canvas)
    width = len(canvas[0])
    raw = bytearray()
    for row in canvas:
        raw.append(0)  # filter type 0
        for px in row:
            raw.extend(px)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------------------
# Main render
# ---------------------------------------------------------------------------

def render(melody, melody_no):
    canvas = new_canvas()

    # outer frame: a thin double border for a framed, cared-for look
    fill_rect(canvas, 0, 0, WIDTH, 18, INK)
    fill_rect(canvas, 0, HEIGHT - 18, WIDTH, 18, INK)
    fill_rect(canvas, 0, 0, 18, HEIGHT, INK)
    fill_rect(canvas, WIDTH - 18, 0, 18, HEIGHT, INK)
    fill_rect(canvas, 34, 34, WIDTH - 68, HEIGHT - 68, (252, 250, 246))

    # title
    draw_text(canvas, "YOUR MELODY", 120, 120, INK, scale=4)
    draw_text(canvas, "SYMPHONY PRELUDE", 120, 176, (110, 116, 128), scale=2)

    # staff
    draw_staff(canvas)

    # eight notes evenly spaced across the staff
    indices = [pitch_index(letter, octave) for letter, octave in melody]
    span = STAFF_RIGHT - STAFF_LEFT - 80
    step = span / 7.0
    for i, index in enumerate(indices):
        cx = int(STAFF_LEFT + 40 + i * step)
        draw_note(canvas, cx, index)

    # Melody No caption
    caption = "Melody No. %s" % melody_no
    draw_text(canvas, caption, 120, 700, ACCENT, scale=3)
    draw_text(canvas, "Prelude Pass", 120, 760, (110, 116, 128), scale=2)

    # footer tick
    draw_line(canvas, 120, 880, 904, 880, (200, 196, 188), 1)
    draw_text(canvas, "eight notes", 120, 900, (150, 146, 138), scale=2)
    draw_text(canvas, "carefully presented", 560, 900, (150, 146, 138), scale=2)

    return canvas


def main():
    melody_raw = os.environ.get("MELODY", "C4 E4 G4 A4 C5 B4 G4 E4")
    melody_no = os.environ.get("MELODY_NO", "142")
    melody = parse_melody(melody_raw)
    canvas = render(melody, melody_no)

    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    write_png(os.path.join(out_dir, "entry.png"), canvas)


if __name__ == "__main__":
    main()
