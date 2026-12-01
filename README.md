# Melody in Frame: Show Your SYMPHONY Prelude Notes

Entry for the make.fun bounty [u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2).

## Run

```sh
python3 main.py
```

The renderer reads `MELODY` (eight space-separated notes such as `C4 E4 G4 A4 C5 B4 G4 E4`) and `MELODY_NO` (the Prelude Pass number) from the environment and writes a 1024x1024 PNG to `/output/entry.png`.

## Layout

- A paper panel with a thin ink border frames the whole capture.
- The five staff rules are drawn as hairlines; note heads sit centred on their pitch line with uniform stems.
- Ledger lines appear only where a note falls outside the staff.
- The Melody No caption is typeset with the 5x7 bitmap glyphs in `font_data.py`, so the Pass number stays crisp.

Only the Python standard library is used.
