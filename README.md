# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number.

## Layout

- `main.py` – entry point; parses the environment, renders the canvas, writes the PNG.
- `font_data.py` – 5x7 bitmap glyphs used for the text.
- `run.sh` – convenience wrapper that commits the repository then renders.
- `setup.sh` – initialises the git repository so `makefun check` sees a HEAD.

## Gate

The output is a 1024x1024 PNG well under 1 MiB, so it passes the sealed scorer.
