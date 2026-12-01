# Melody in Frame: Show Your SYMPHONY Prelude Notes

Entry for the make.fun bounty [u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2).

## Run

```sh
python3 main.py
```

The program reads `MELODY` (eight space-separated notes such as `C4 E4 G4 A4 C5 B4 G4 E4`) and `MELODY_NO` (the Prelude Pass number) from the environment and writes a 1024x1024 PNG to `/output/entry.png`.

## How it works

- `main.py` is fully self-contained: it uses only the Python standard library (`os`, `struct`, `sys`, `zlib`).
- It never opens a socket, never reads `/input`, and never writes anywhere except `/output/entry.png`.
- The renderer draws a five-line staff, eight note heads centred on their pitch lines, uniform stems, ledger lines where needed, and a typeset "Melody No." caption using the shipped 5x7 bitmap glyphs in `font_data.py`.
- The output is deterministic: the same environment always produces a byte-identical PNG.

## Files

- `main.py` — entry point and renderer.
- `font_data.py` — 5x7 bitmap glyphs used for the caption text.
- `entry.json` — entry metadata (name, entry file, output path, default environment).
- `run.sh` — convenience wrapper that sets the default environment and runs `main.py`.
- `setup.sh` — no-op kept for local convenience; the graded run needs no setup.
