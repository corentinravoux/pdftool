"""The edit tab, from the click to the saved file."""

import os
import sys

if sys.platform != "win32":  # there, offscreen has no fonts: use the real display
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from pypdf import PdfReader, PdfWriter
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from pdftool import edit
from pdftool.app import MainWindow
from pdftool.widgets import Document, render_page


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_additions_are_saved_where_they_are_shown(tmp_path, monkeypatch, rotation):
    app = QApplication.instance() or QApplication([])
    source, output = tmp_path / "in.pdf", tmp_path / "out.pdf"
    writer = PdfWriter()
    page = writer.add_blank_page(width=400, height=600)
    page.cropbox.lower_left = (30, 50)
    page.rotation = rotation
    writer.write(source)
    picture = QImage(40, 20, QImage.Format.Format_RGB32)
    picture.fill(QColor("red"))
    picture.save(str(tmp_path / "red.png"))
    monkeypatch.setattr(edit, "ask_output", lambda *args: str(output))

    window = MainWindow()
    window.show()
    assert QTest.qWaitForWindowActive(window)
    window.open_paths([source])
    panel = window.edit.panel
    view = panel.view

    panel.text_button.click()
    click = view.mapFromScene(QPointF(60, 40))
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=click)
    QTest.keyClicks(view.viewport(), "Signed here")
    (text,) = view.additions()
    assert text.toPlainText() == "Signed here"
    panel.add_picture(tmp_path / "red.png")
    (item,) = view.selected()
    item.setPos(200, 100)
    shown = item.mapToScene(item.box().center())
    window.edit.save()
    assert panel.saved
    view.scene().clearSelection()
    assert panel.saved  # a click after saving is not a change

    assert PdfReader(output).pages[0].extract_text().split() == ["Signed", "here"]
    document = Document(output)
    size = document.pdf.pagePointSize(0).toSize()
    image = render_page(document.pdf, 0, QSize(size), 1).toImage()
    red = [
        (x, y)
        for x in range(image.width())
        for y in range(image.height())
        if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).green() < 60
    ]
    area = QRectF(QPointF(*map(min, zip(*red))), QPointF(*map(max, zip(*red))))
    assert abs(area.center().x() - shown.x()) < 1.5
    assert abs(area.center().y() - shown.y()) < 1.5
    window.close()
    app.processEvents()
