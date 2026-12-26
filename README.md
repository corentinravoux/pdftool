# pdftool

[![tests](https://github.com/corentinravoux/pdftool/actions/workflows/tests.yml/badge.svg)](https://github.com/corentinravoux/pdftool/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A small desktop app, for Linux and Windows, that merges, splits and edits PDFs.
Everything stays on your computer.

## What it does

The window has three tabs. In each, open a PDF with **Open…** or drop it on the
window. The original file is never changed unless you choose to replace it.

**Merge** puts two PDFs into one, keeping only the pages you pick. A page left out
is pale and its number is struck. Click a page to drop it or take it back, or
type a selection such as `1-3, 5, 8-`. The new file is shown below, with a mark
where the two PDFs meet. *Swap the two files* changes their order. Leave one side
empty to extract pages from a single PDF.

**Split** cuts one PDF into several files. Click each page where a new file
starts, type their numbers, or cut every *n* pages. The names of the new files are
shown below. They are written in the
folder you choose, as `name_1.pdf`, `name_2.pdf`…

**Edit** adds things on the pages:

- *Text*: click the button, then the page, and type. Double-click a text to
  change it.
- *Picture…*: a logo, a stamp, a scanned signature. Transparent pictures stay
  transparent.
- *Signature…*: draw it with the mouse, a pen or a finger.

Drag an addition to move it, pull its corner to resize a picture or a
signature, and press Delete to remove it. The size and the three inks apply to
what is selected. Ctrl + wheel zooms. The text already in the PDF cannot be
changed, and a drawn signature is a picture, not a digital certificate.

The window is dark or light, as the system is.

Built with Qt (PySide6) for the window and
[pypdf](https://github.com/py-pdf/pypdf) for the files.

## Install

**Without Python**: download `pdftool-windows.exe` or `pdftool-linux` from the
[releases](https://github.com/corentinravoux/pdftool/releases) and start it.
Windows may warn about an unknown publisher, because the file is not signed:
choose *More info*, then *Run anyway*. On Linux, run `chmod +x pdftool-linux`
first.

**With Python** (3.10 or later), on both systems:

```bash
git clone https://github.com/corentinravoux/pdftool
cd pdftool
pip install -e .             # or ".[dev]" for the test dependencies
```

On Linux, add it to the applications menu (and to "Open with" for PDFs):

```bash
mkdir -p ~/.local/share/icons/hicolor/scalable/apps
ln -s "$PWD/pdftool/icon.svg" ~/.local/share/icons/hicolor/scalable/apps/pdftool.svg
ln -s "$PWD/pdftool.desktop" ~/.local/share/applications/
```

## Usage

```bash
pdftool                     # empty window
pdftool a.pdf               # ready in the three tabs, starting with Edit
pdftool a.pdf b.pdf         # ready to merge
```

Page selections start at 1: `3` is one page, `2-5` a range, `8-` runs to
the last page, `-4` starts at the first. Pages keep their document order.

## Tests

```bash
pytest
```

## Release

```bash
uvx bump-my-version bump patch   # or minor / major: commits + tags v<version>
git push --follow-tags
```

The tag builds the Linux and Windows executables and attaches them to a GitHub
release (`.github/workflows/app.yml`).

## License

MIT — see [`LICENSE`](LICENSE).
