# mergepdf

[![tests](https://github.com/corentinravoux/mergepdf/actions/workflows/tests.yml/badge.svg)](https://github.com/corentinravoux/mergepdf/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A small desktop app that merges two PDFs, keeping only the pages you pick.

## What it does

Open a first and a second PDF (**Open…**, or drop a file onto a column). Each
shows its pages as thumbnails, all kept: kept pages are framed in gold, dropped
pages are dimmed and struck through. Click a page to drop it or take it back,
or type a selection such as `1-3, 5, 8-` in the *Pages* field. The bar at the
bottom counts what will be written (`82 + 74  156 pages`); the button between
the columns swaps their order. **Merge and save…** writes the kept pages of the
first PDF, then those of the second, to a new file. Leave one side empty to
extract pages from a single PDF.

Built with Qt (PySide6) for the window and thumbnails and
[pypdf](https://github.com/py-pdf/pypdf) for the merge.

## Install

```bash
git clone https://github.com/corentinravoux/mergepdf
cd mergepdf
pip install -e .             # or ".[dev]" for the test dependencies
```

## Usage

```bash
mergepdf                     # empty window
mergepdf a.pdf b.pdf         # open both files directly
python -m mergepdf           # same, without the launcher
```

On Linux, add it to the applications menu (and to "Open with" for PDFs):

```bash
ln -s "$PWD/mergepdf.desktop" ~/.local/share/applications/
```

Page selections are 1-based: `3` is one page, `2-5` a range, `8-` runs to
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

## License

MIT — see [`LICENSE`](LICENSE).
