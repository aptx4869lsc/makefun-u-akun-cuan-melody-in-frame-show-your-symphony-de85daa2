# Melody in Frame: Show Your SYMPHONY Prelude Notes

Entry for the make.fun bounty
[u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2).

## Run

```sh
python3 main.py
```

The program reads `MELODY` (eight space-separated notes such as `C4 E4 G4 A4 C5 B4 G4 E4`) and `MELODY_NO` (the Prelude Pass number) from the environment and writes a 1024x1024 PNG to `/output/entry.png`.

It uses only the Python standard library: no network access, no reads of `/input`, and no writes to the repository. The render is deterministic, so repeated runs produce byte-identical output.

## Files

- `main.py` — the entry point; renders the image.
- `font_data.py` — the 5x7 bitmap glyph table (also inlined in `main.py`).
- `entry.json` — the entry metadata used by the kit.
