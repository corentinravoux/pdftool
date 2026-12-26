"""Page selections, and merging, splitting and stamping PDFs, without the GUI."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation

EXAMPLE = "Write for example 1-3, 5, 8-"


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
            raise ValueError(f"{part} is not a page. {EXAMPLE}") from None
        if max(start, stop) > count:
            raise ValueError(f"This file has {count} page{'s' if count > 1 else ''}.")
        if not 1 <= start <= stop:
            raise ValueError(f"{part} is not a range of pages. {EXAMPLE}")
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


def write_pdf(writer, output):
    """Write in memory first: a failure never leaves a truncated file."""
    buffer = BytesIO()
    writer.write(buffer)
    Path(output).write_bytes(buffer.getvalue())


def merge_pdfs(parts, output):
    """Write the selected pages of several PDFs, in order, into one file.

    Parameters
    ----------
    parts : list of (path or binary file, list of int)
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
    for source, pages in parts:
        writer.append(PdfReader(source), pages=list(pages))
    write_pdf(writer, output)
    return len(writer.pages)


def split_ranges(starts, count):
    """Pages of each file when a new one starts at the 0-based indices ``starts``."""
    edges = [0, *sorted(set(starts) - {0}), count]
    return [range(a, b) for a, b in zip(edges, edges[1:])]


def split_paths(folder, stem, count):
    """Output files ``<stem>_1.pdf``, ... numbered with as many digits as needed."""
    width = len(str(count))
    return [Path(folder) / f"{stem}_{i:0{width}d}.pdf" for i in range(1, count + 1)]


def split_pdf(source, ranges, outputs):
    """Write each range of 0-based pages of one PDF to its own file.

    Parameters
    ----------
    source : path or binary file
        Input PDF.
    ranges : list of iterable of int
        Pages of each output file.
    outputs : list of path
        One output file per range.
    """
    reader = PdfReader(source)
    for pages, output in zip(ranges, outputs):
        writer = PdfWriter()
        writer.append(reader, pages=list(pages))
        write_pdf(writer, output)


def stamp_pdf(source, overlays, output):
    """Draw one-page PDFs on top of the pages of a PDF.

    Parameters
    ----------
    source : path or binary file
        Input PDF. Everything else it holds (links, outline, forms) is kept.
    overlays : dict of int to bytes
        For each 0-based page to change, a one-page PDF. Its top left corner is
        put on the top left corner of the page as displayed, rotation included.
    output : str or Path
        Output file.
    """
    writer = PdfWriter(clone_from=source)
    for index, data in overlays.items():
        page = writer.pages[index]
        overlay = PdfReader(BytesIO(data)).pages[0]
        matrix = _placement(page, float(overlay.mediabox.height))
        page.merge_transformed_page(overlay, Transformation(matrix))
        page.compress_content_streams()
    write_pdf(writer, output)


def _placement(page, height):
    """Matrix from an overlay of this height to the user space of a page."""
    crop, media = page.cropbox, page.mediabox
    left, right = max(crop.left, media.left), min(crop.right, media.right)
    bottom, top = max(crop.bottom, media.bottom), min(crop.top, media.top)
    left, right, bottom, top = map(float, (left, right, bottom, top))
    return {
        0: (1, 0, 0, 1, left, top - height),
        90: (0, 1, -1, 0, left + height, bottom),
        180: (-1, 0, 0, -1, right, bottom + height),
        270: (0, -1, 1, 0, right - height, top),
    }[page.rotation % 360]
