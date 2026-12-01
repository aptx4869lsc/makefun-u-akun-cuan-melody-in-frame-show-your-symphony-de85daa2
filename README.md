# Melody in Frame: Show Your SYMPHONY Prelude Notes

Entry for the make.fun bounty
[u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2).

## Run

```sh
python3 main.py
```

The program reads `MELODY` (eight space-separated notes such as `C4 E4 G4 A4 C5 B4 G4 E4`) and `MELODY_NO` (the Prelude Pass number) from the environment and writes a 1024x1024 PNG to `/output/entry.png`.

## Determinism and safety

- No network access, no reads of `/input`, and no writes to the repository.
- The only file written is `/output/entry.png`.
- The renderer is deterministic: the same environment always produces the same bytes.
