import pytest
from pypdf import PdfReader, PdfWriter

from pdftool.core import (
    format_pages,
    merge_pdfs,
    parse_pages,
    split_paths,
    split_pdf,
    split_ranges,
)


def make_pdf(path, widths):
    """Blank pages whose widths identify them."""
    writer = PdfWriter()
    for width in widths:
        writer.add_blank_page(width=width, height=500)
    writer.write(path)


def widths(path):
    return [float(page.mediabox.width) for page in PdfReader(path).pages]


def test_parse_and_format_pages():
    assert parse_pages("1-3, 5, 8-", 9) == [0, 1, 2, 4, 7, 8]
    assert format_pages([0, 1, 2, 4, 7, 8]) == "1-3, 5, 8-9"
    assert parse_pages("", 4) == []
    with pytest.raises(ValueError):
        parse_pages("2-7", 4)


def test_merge_keeps_selected_pages_in_order(tmp_path):
    a, b, out = tmp_path / "a.pdf", tmp_path / "b.pdf", tmp_path / "out.pdf"
    make_pdf(a, [100, 101, 102])
    make_pdf(b, [200, 201])
    assert merge_pdfs([(a, [0, 2]), (b, [1])], out) == 3
    assert widths(out) == [100, 102, 201]


def test_split_writes_one_file_per_part(tmp_path):
    source = tmp_path / "a.pdf"
    make_pdf(source, [100, 101, 102, 103, 104])
    ranges = split_ranges([1, 4], 5)
    outputs = split_paths(tmp_path, "a", len(ranges))
    split_pdf(source, ranges, outputs)
    assert [path.name for path in outputs] == ["a_1.pdf", "a_2.pdf", "a_3.pdf"]
    assert [widths(path) for path in outputs] == [[100], [101, 102, 103], [104]]
