#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENDOR_DIR="$SCRIPT_DIR/vendor/extract-xiso"
BINARY="$VENDOR_DIR/build/extract-xiso"
BIN_DIR="${HOME}/.local/bin"
LINK="$BIN_DIR/xbox_extractor"

say() {
    printf '%s\n' "$*"
}

missing=()

if ! command -v python3 >/dev/null 2>&1; then
    missing+=("python3")
fi

if command -v python3 >/dev/null 2>&1 && ! python3 -c 'import tkinter' >/dev/null 2>&1; then
    missing+=("python3-tk (tkinter)")
fi

CC_BIN="$(command -v cc || command -v gcc || true)"
if [[ -z "$CC_BIN" ]]; then
    missing+=("gcc")
fi

for tool in make zip unzip; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        missing+=("$tool")
    fi
done

if ! command -v bsdtar >/dev/null 2>&1 \
    && ! command -v unrar >/dev/null 2>&1 \
    && ! command -v 7z >/dev/null 2>&1 \
    && ! command -v 7za >/dev/null 2>&1; then
    missing+=("bsdtar / unrar / 7z")
fi

if ((${#missing[@]} > 0)); then
    say "Missing dependencies:"
    for item in "${missing[@]}"; do
        say "  - $item"
    done
    say ""
    say "Arch / Omarchy:"
    say "  sudo pacman -S --needed python tk gcc make zip unzip libarchive"
    say ""
    say "Debian / Ubuntu:"
    say "  sudo apt install python3 python3-tk gcc make zip unzip libarchive-tools"
    exit 1
fi

say "Building extract-xiso..."
make -C "$VENDOR_DIR" CC="$CC_BIN" -j"$(nproc 2>/dev/null || echo 1)"

if [[ ! -x "$BINARY" ]]; then
    say "Build finished, but $BINARY is missing or not executable."
    exit 1
fi

say "Checking extract-xiso..."
"$BINARY" -v

say "Installing launcher..."
mkdir -p "$BIN_DIR"
chmod +x "$SCRIPT_DIR/xbox_extractor" "$SCRIPT_DIR/install.sh" "$SCRIPT_DIR/uninstall.sh"
ln -sfn "$SCRIPT_DIR/xbox_extractor" "$LINK"

case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *)
        say ""
        say "WARNING: $BIN_DIR is not in your PATH."
        say "Add this line to your shell profile (~/.bashrc, ~/.zshrc, ...):"
        say "  export PATH=\"\$HOME/.local/bin:\$PATH\""
        ;;
esac

say ""
say "Installed: $LINK"
say "Run it with:"
say "  xbox_extractor"
