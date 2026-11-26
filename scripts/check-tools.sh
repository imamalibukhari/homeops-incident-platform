#!/usr/bin/env bash
# Phase 0 tool check — run inside WSL2 Ubuntu.
# Prints each tool's version, and says plainly if one is missing.
set -u
for tool in git terraform ansible python3 ssh; do
  if command -v "$tool" >/dev/null 2>&1; then
    echo "OK  $tool: $($tool --version 2>/dev/null | head -n 1)"
  else
    echo "MISSING  $tool — install it, then re-run this script"
  fi
done
echo "Done. Every line should say OK before you move to Step 3."
