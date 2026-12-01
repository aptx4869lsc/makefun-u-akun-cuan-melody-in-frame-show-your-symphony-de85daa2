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

- A thin double border frames the capture; the melody is the clear focus.
- Five hairline staff strings carry the eight note heads, each centred on its
  pitch line with a uniform stem and flag.
- The Melody No caption is typeset with the 5x7 bitmap glyphs in
  `font_data.py`, so the Pass number stays crisp at any scale.
- Footer annotation is small and secondary to the notes and the Pass number.

## Dependencies

Python 3 standard library only; see `requirements.txt`.
