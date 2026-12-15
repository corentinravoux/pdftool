"""Page-selection parsing and PDF merging, independent of the GUI."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def parse_pages(text, count):
    """Parse a 1-based page selection such as ``"1-3, 5, 8-"``.

    ``a-`` runs to the last page, ``-b`` starts at the first one. Empty text
    selects nothing.

    Parameters
    ----------
    text : str
        Comma-separated pages and ranges.
    count : int
        Number of pages in the document.

    Returns
    -------
    list of int
        Sorted, unique 0-based page indices.

    Raises
    ------
    ValueError
        If a part is malformed or outside ``1..count``.
    """
    pages = set()
    for part in "".join(text.split()).split(","):
        if not part:
            continue
        first, dash, last = part.partition("-")
        try:
            start = int(first) if first else 1
            stop = (int(last) if last else count) if dash else start
        except ValueError:
            raise ValueError(f"not a page or a range: {part!r}") from None
        if not 1 <= start <= stop <= count:
            raise ValueError(f"{part!r} is not within pages 1-{count}")
        pages.update(range(start - 1, stop))
    return sorted(pages)


def format_pages(indices):
    """Write 0-based page indices as a compact 1-based selection, e.g. ``"1-3, 5"``."""
    runs = []
    for i in sorted(indices):
        if runs and i == runs[-1][1] + 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return ", ".join(str(a + 1) if a == b else f"{a + 1}-{b + 1}" for a, b in runs)


def merge_pdfs(parts, output):
    """Write the selected pages of several PDFs, in order, into one file.

    Parameters
    ----------
    parts : list of (path, list of int)
        Each input PDF with the 0-based indices of the pages to keep.
    output : str or Path
        Output file. It may be one of the inputs: all inputs are read before
        it is written.

    Returns
    -------
    int
        Number of pages written.
    """
    writer = PdfWriter()
    for path, pages in parts:
        writer.append(PdfReader(path), pages=list(pages))
    buffer = BytesIO()
    writer.write(buffer)
    Path(output).write_bytes(buffer.getvalue())
    return len(writer.pages)
