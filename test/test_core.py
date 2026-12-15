import pytest
from pypdf import PdfReader, PdfWriter

from mergepdf.core import format_pages, merge_pdfs, parse_pages


def make_pdf(path, widths):
    """Blank pages whose widths identify them."""
    writer = PdfWriter()
    for width in widths:
        writer.add_blank_page(width=width, height=500)
    writer.write(path)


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
    assert [float(p.mediabox.width) for p in PdfReader(out).pages] == [100, 102, 201]
