# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number, e.g. `142`.

## Layout

The image is 1024x1024 pixels, plain paper background, with a title, the
Melody No, a five-line staff carrying the eight notes, and a tidy footer.
Only the Python standard library is used.
