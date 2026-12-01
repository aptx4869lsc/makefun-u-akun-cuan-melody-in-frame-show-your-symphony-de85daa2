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

- A thin double border frames the capture; the melody is the clear focus.
- Five staff lines are drawn as hairline rules; note heads sit centred on
  their pitch line with uniform stems.
- The Melody No is typeset large in accent colour so the Pass number reads
  at a glance; the note names appear only as a small secondary annotation.

Only the Python standard library is used; no third-party dependencies.
