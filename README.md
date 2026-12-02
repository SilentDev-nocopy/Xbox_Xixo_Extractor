# Xbox_Xixo_Extractor

A small Tkinter GUI that turns downloaded Xbox ISO archives (ZIP / RAR / 7z)
into cleaned, ready-to-use ZIP files using the bundled `extract-xiso` tool.

## What it does

- Lets you add multiple folders or archive files.
- Recursively searches for ISO files (including inside archives).
- Processes every ISO found in an archive.
- Extracts each ISO with the bundled `extract-xiso`.
- Cleans the game folder name:
  - removes `(axekin.com)` (case-insensitive),
  - collapses extra spaces,
  - replaces filesystem-illegal characters.
- Packs the extracted game folder into `<CleanName>.zip`.
- Verifies the ZIP with `unzip -t`.
- Deletes the work folder after a successful, verified ZIP.
- Keeps the downloaded source archive untouched.
- Skips a game when `<CleanName>.zip` already exists.
- Does **not** open a file manager when it finishes.

Example:

```
Harry Potter for Kinect  (axekin.com).iso  ->  Harry Potter for Kinect.zip
```

## Requirements

- Python 3 with Tkinter
- `cc` (or `gcc`) and `make`
- `zip`, `unzip`
- `bsdtar` (libarchive), or `unrar`, or `7z` for RAR archives

### Arch / Omarchy

```bash
sudo pacman -S --needed python tk gcc make zip unzip libarchive
```

### Debian / Ubuntu

```bash
sudo apt install python3 python3-tk gcc make zip unzip libarchive-tools
```

## Install

From the project folder:

```bash
./install.sh
```

The script:

1. checks the dependencies,
2. builds the vendored `extract-xiso` into `vendor/extract-xiso/build/`,
3. creates a symlink at `~/.local/bin/xbox_extractor`.

Make sure `~/.local/bin` is in your `PATH`. The installer prints a warning if
it is not.

## Usage

```bash
xbox_extractor
```

1. Use **Add Folder** or **Add Archive** to build the input list.
   - Folders are searched recursively for archives and ISOs.
   - Archives can be selected directly; multiple files can be selected at once.
2. Use **Browse** to select the output folder. This is required.
3. Press **Start**.

The log shows what is happening, and the progress bar shows the current item.

The finished `<CleanName>.zip` files are placed in the selected output folder.
The source archives are not modified or deleted.

## Existing files and errors

- If `<CleanName>.zip` already exists, the game is skipped.
- If `<CleanName>/` already exists and is not empty, the game is skipped.
  Remove that folder manually if you want to retry.
- If extraction fails, the work folder is kept so you can inspect it. Remove it
  manually before retrying.
- A failed or unverified ZIP is deleted automatically.
- If the source archive is a ZIP whose name would collide with the output ZIP
  in the same folder, the result is named `<CleanName> (extracted).zip` so the
  source archive is never overwritten.

## Uninstall

```bash
./uninstall.sh
```

This removes the `~/.local/bin/xbox_extractor` symlink. It refuses to remove a
symlink that points somewhere else.

To also remove the built binary and Python caches:

```bash
./uninstall.sh --purge
```

Extracted games and downloaded archives are never touched.

## Development

The code is split into two parts:

- `xbox_core.py` – reusable processing logic (no Tkinter),
- `xbox_extractor.py` – the Tkinter GUI.

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

The pipeline tests create a small synthetic XISO with `extract-xiso`, so they
need the binary to be built first. Otherwise they are skipped.

## Bundled extract-xiso

The `vendor/extract-xiso/` directory contains the source from
<https://github.com/XboxDev/extract-xiso> at commit
`3f5b62cfe68f000b0e3c8a30104973f3a297948e`. See
`vendor/extract-xiso/UPSTREAM.md` and `vendor/extract-xiso/LICENSE.TXT`.

`extract-xiso` is copyright in@fishtank.com and is distributed under the
BSD-style license in `LICENSE.TXT`.

The rest of the project is released under CC0 1.0 (see `LICENSE`).
