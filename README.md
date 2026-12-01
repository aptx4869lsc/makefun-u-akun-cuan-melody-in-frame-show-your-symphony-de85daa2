# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number, shown as the Melody No.

## Layout

- 1024x1024 PNG, standard library only.
- Five hairline staff rules, note heads centred on their pitch line.
- The Melody No caption is typeset with the 5x7 bitmap font in `font_data.py`.

## Checks

```bash
sh setup.sh
sh run.sh
```

`setup.sh` initialises the repository and commits the entry so `makefun check`
sees a commit HEAD; `run.sh` renders the image.
