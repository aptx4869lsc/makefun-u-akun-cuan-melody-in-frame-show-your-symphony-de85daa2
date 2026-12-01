# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the Prelude Pass number, e.g. `142`.

## Layout

- 1024x1024 PNG, white paper on a warm background.
- Title "Your Melody" and "SYMPHONY Prelude" at the top.
- Five-line staff with eight note heads centred on their pitch line.
- "Melody No" caption with the pass number in accent red.

## Files

- `main.py` – renderer and PNG writer.
- `font_data.py` – 5x7 bitmap glyphs used for the caption.
- `entry.json` – competition entry metadata.
- `setup.sh` – initialises the git repository with a committed HEAD.
- `run.sh` – convenience wrapper that renders the entry.
