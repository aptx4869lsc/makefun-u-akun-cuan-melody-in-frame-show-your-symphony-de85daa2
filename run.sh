#!/bin/sh
# Convenience wrapper: render the entry image.
set -e
export MELODY="${MELODY:-C4 E4 G4 A4 C5 B4 G4 E4}"
export MELODY_NO="${MELODY_NO:-142}"
exec python3 main.py
