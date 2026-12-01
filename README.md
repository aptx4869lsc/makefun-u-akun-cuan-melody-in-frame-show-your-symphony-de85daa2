# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number, shown as the Melody No.

The image is a 1024x1024 PNG, well under the 1 MiB gate limit.

## Layout

- A warm paper background keeps the staff and notes high-contrast.
- Five hairline staff rules, note heads centred on their pitch line.
- The Melody No caption is typeset with the bitmap glyphs in `font_data.py`.

## Files

- `main.py` – renderer and entry point.
- `font_data.py` – 5x7 bitmap glyphs used for the caption.
- `entry.json` – competition entry metadata.
- `setup.sh` – initialises the git repository and commits the entry.
- `run.sh` – convenience wrapper that renders the entry.
