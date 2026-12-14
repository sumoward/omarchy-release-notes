#!/bin/bash
set -euo pipefail

bin=$HOME/.local/bin/omarchy-release-notes
program=$HOME/.local/share/omarchy-release-notes/omarchy-release-notes
plugin=sumoward.release-notes

if [[ -L $bin && $(readlink -- "$bin") == "$program" ]]; then
  rm -f -- "$bin" "$program"
  rmdir -- "${program%/*}" 2>/dev/null || true
fi

if [[ -e $HOME/.config/omarchy/plugins/$plugin ]]; then
  omarchy plugin remove "$plugin" --yes
fi

printf 'Removed Omarchy Release Notes.\n'
