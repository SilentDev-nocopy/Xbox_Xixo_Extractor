#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LINK="${HOME}/.local/bin/xbox_extractor"

say() {
    printf '%s\n' "$*"
}

if [[ -L "$LINK" ]]; then
    target="$(readlink -f -- "$LINK" 2>/dev/null || true)"
    expected="$(readlink -f -- "$SCRIPT_DIR/xbox_extractor" 2>/dev/null || true)"
    if [[ "$target" == "$expected" ]]; then
        rm -- "$LINK"
        say "Removed: $LINK"
    else
        say "Refusing to remove $LINK: it points to $target"
        exit 1
    fi
elif [[ -e "$LINK" ]]; then
    say "Refusing to remove $LINK: it is not a symlink."
    exit 1
else
    say "Nothing to remove: $LINK does not exist."
fi

if [[ "${1:-}" == "--purge" ]]; then
    rm -rf -- "$SCRIPT_DIR/vendor/extract-xiso/build"
    rm -rf -- "$SCRIPT_DIR/__pycache__" "$SCRIPT_DIR/tests/__pycache__"
    say "Removed build artifacts and Python caches."
fi

say "Uninstalled. Extracted games and source archives were not touched."
