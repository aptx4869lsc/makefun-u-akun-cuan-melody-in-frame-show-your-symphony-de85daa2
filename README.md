# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number, shown as the Melody No.

The image is a 1024x1024 PNG drawn with the Python standard library only.

## Layout

- A five-line staff spans the frame with a paper panel behind it.
- Each of the eight notes is drawn as a filled head centred on its pitch line
  with a uniform stem.
- The note names are captioned under the staff.
- The Melody No is typeset with the bitmap glyphs in `font_data.py`.

## Files

- `main.py` – entry point; parses the environment and renders the PNG.
- `font_data.py` – 5x7 bitmap glyphs used for the text.
- `setup.sh` – initialises the git repository and makes the first commit.
- `run.sh` – convenience wrapper that commits if needed and renders.
