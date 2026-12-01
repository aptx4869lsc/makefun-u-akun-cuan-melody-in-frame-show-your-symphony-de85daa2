#!/bin/sh
# Initialise the repository so makefun check can recognise the entry directory
# as a git repository with a committed HEAD.
set -e
cd "$(dirname "$0")"
if [ ! -d .git ]; then
  git init -q
  git config user.name "makefun"
  git config user.email "makefun@localhost"
fi
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  git add -A
  git commit -q -m "Melody in Frame entry"
fi
echo "HEAD is at: $(git rev-parse HEAD)"
