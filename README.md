# Xbox_Xixo_Extractor

A simple GUI for extracting Xbox ISO files using `extract-xiso`.

Official `extract-xiso` repository:
https://github.com/xboxdev/extract-xiso

## Requirements

You need:

- Python 3
- Tkinter
- Git
- CMake
- Make
- GCC

### Arch / Omarchy

```bash
sudo pacman -S python tk git cmake make gcc
```

### Debian / Ubuntu

```bash
sudo apt install python3 python3-tk git cmake make gcc
```

## How to use

Download or clone this repository, then open a terminal in the project folder.

To run the GUI directly:

```bash
python3 xbox_extractor.py
```

Select your ISO, select the output folder, and press **Install + Extract**.

The first time you use it, the program will automatically download and build `extract-xiso`.

## Using `xbox_extractor` as a terminal command

If you want to start the program by simply typing:

```bash
xbox_extractor
```

Run this from inside the project folder (the same folder you ran `python3 xbox_extractor.py` from earlier):

```bash
mkdir -p ~/.local/bin
ln -s "$(pwd)/xbox_extractor" ~/.local/bin/xbox_extractor
```

Then you can run it from any terminal:

```bash
xbox_extractor
```

## Removing it

If you only downloaded the project, just delete its folder.

If you also installed the terminal command:

```bash
rm ~/.local/bin/xbox_extractor
```

Then you can delete the project folder if you want.

The extracted games are not deleted when removing the program.
