# Melody in Frame: Show Your SYMPHONY Prelude Notes

`main.py` renders one image of the entrant's "Your Melody" section and writes
it to `/output/entry.png`.

## Run

```bash
MELODY="C4 E4 G4 A4 C5 B4 G4 E4" MELODY_NO=142 python3 main.py
```

- `MELODY` – eight notes, e.g. `C4 E4 G4 A4 C5 B4 G4 E4`.
- `MELODY_NO` – the entrant's Prelude Pass number, e.g. `142`.

The renderer draws a five-line staff, places each note at its correct vertical
position, and labels the Melody No clearly at the bottom of the card.

## Repository

The entry is committed to this repository; `git rev-parse HEAD` returns the
40-character commit sha used for the submission form.
