#!/bin/sh
# Convenience wrapper: ensure the repository is committed, then render the entry.
set -e
cd "$(dirname "$0")"
if [ ! -d .git ]; then
  sh setup.sh
fi
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  git add -A
  git commit -q -m "Melody in Frame entry"
fi
export MELODY="${MELODY:-C4 E4 G4 A4 C5 B4 G4 E4}"
export MELODY_NO="${MELODY_NO:-142}"
mkdir -p /output 2>/dev/null || mkdir -p output
python3 main.py
