# Melody in Frame: Show Your SYMPHONY Prelude Notes

Entry for the make.fun bounty
[u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2).

## Run

```sh
python3 main.py
```

The renderer reads `MELODY` (eight space-separated notes such as
`C4 E4 G4 A4 C5 B4 G4 E4`) and `MELODY_NO` (the Prelude Pass number) from the
environment and writes a 1024x1024 PNG to `/output/entry.png`.

## Layout

- Five hairline staff rules span the frame.
- Eight note heads sit centred on their pitch line, with uniform stems and
  ledger lines where a note leaves the staff.
- The `Melody No.` caption is typeset with the shipped 5x7 bitmap glyphs so
  the Pass number stays crisp.
- A thin ink frame keeps the composition balanced.

Only the Python standard library is used.
