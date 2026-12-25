"""Edit tab: text, pictures and a drawn signature added on the pages of a PDF."""

from math import ceil
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QMarginsF,
    QPointF,
    QRectF,
    QSize,
    QSizeF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QImage,
    QImageReader,
    QKeySequence,
    QPageSize,
    QPainter,
    QPainterPath,
    QPdfWriter,
    QPen,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFileDialog,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QHBoxLayout,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import style
from .core import stamp_pdf
from .widgets import (
    CELL,
    SCROLLBAR_ROOM,
    PageDelegate,
    PdfPanel,
    Spine,
    ask_output,
    named,
    plural,
    render_page,
    tab_button,
)

# The scene is in points (1/72 inch), as the pages of a PDF.
GAP = 14  # between two pages
HANDLE = 8  # side of the square that resizes a picture
SMALLEST = 12  # width of a picture, at least
LARGEST_RENDER = 5000  # pixels on a side of a rendered page
OVERLAY_DPI = 1200
FONTS = ["Arial", "Liberation Sans", "Helvetica", "DejaVu Sans"]
INKS = {"Black": "#000000", "Blue": "#1F3A93", "Red": "#C0271D"}
CHANGED = Qt.ItemDataRole.UserRole  # True on a page that holds additions
PICTURES = "Pictures (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff)"
NoState = QStyle.StateFlag.State_None


# --- what can be added ----------------------------------------------------------
class Addition:
    """Shared by the items put on a page: selected in gold, kept inside the page."""

    def set_up(self):
        flags = QGraphicsItem.GraphicsItemFlag
        self.setFlag(flags.ItemIsMovable)
        self.setFlag(flags.ItemIsSelectable)
        self.setFlag(flags.ItemSendsGeometryChanges)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setZValue(1)

    def view(self):
        return self.scene().views()[0]

    def inside(self, pos):
        """The position nearest to ``pos`` that keeps the item inside its page."""
        box = self.box()
        page = self.view().page_near(pos + box.center()).sceneBoundingRect()
        x = min(max(pos.x(), page.left()), max(page.left(), page.right() - box.width()))
        y = min(max(pos.y(), page.top()), max(page.top(), page.bottom() - box.height()))
        return QPointF(x, y)

    def itemChange(self, change, value):
        changes = QGraphicsItem.GraphicsItemChange
        if self.scene() and self.scene().views():
            if change == changes.ItemPositionChange:
                return self.inside(value)
            if change == changes.ItemPositionHasChanged:
                self.view().changed.emit()
        return super().itemChange(change, value)

    def draw_frame(self, painter):
        pen = QPen(QColor(style.GOLD), 1.5)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.box())


class TextItem(Addition, QGraphicsTextItem):
    def __init__(self, size, colour):
        super().__init__()
        self.set_up()
        self.setAcceptDrops(False)
        self.document().setDocumentMargin(2)
        self.document().setUseDesignMetrics(True)
        self.set_size(size)
        self.set_colour(colour)
        self.document().contentsChanged.connect(self.fit)

    def box(self):
        return QGraphicsTextItem.boundingRect(self)

    def size(self):
        return self.font().pixelSize()

    def set_size(self, size):
        font = QFont()
        font.setFamilies(FONTS)
        font.setPixelSize(size)  # a pixel of the scene is a point of the PDF
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        self.setFont(font)
        self.fit()

    def colour(self):
        return self.defaultTextColor().name()

    def set_colour(self, colour):
        self.setDefaultTextColor(QColor(colour))
        if self.scene():
            self.view().changed.emit()

    def fit(self):
        """Wrap at the width of the page, and move back inside it."""
        if not self.scene():
            return
        width = self.view().page_near(self.pos()).boundingRect().width()
        self.setTextWidth(-1)
        if self.document().idealWidth() > width:
            self.setTextWidth(width)
        self.setPos(self.inside(self.pos()))
        self.view().changed.emit()

    def editing(self):
        return self.textInteractionFlags() != Qt.TextInteractionFlag.NoTextInteraction

    def edit(self):
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setFocus()

    def mouseDoubleClickEvent(self, event):
        if not self.editing():
            self.edit()
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        event.accept()  # the default menu could paste formatted text

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.clearFocus()
        elif event.matches(QKeySequence.StandardKey.Paste):
            self.textCursor().insertText(QGuiApplication.clipboard().text())
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        if event.reason() == Qt.FocusReason.ActiveWindowFocusReason:
            return
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        if not self.toPlainText().strip():
            view = self.view()
            QTimer.singleShot(0, lambda: view.remove([self]))

    def paint(self, painter, option, widget=None):
        framed = self.isSelected() or self.editing()
        option.state = NoState  # no dashed frame of Qt
        super().paint(painter, option, widget)
        if framed and not self.scene().exporting:
            self.draw_frame(painter)


class BoxItem(Addition, QGraphicsItem):
    """A drawing of fixed proportions, resized by its bottom right corner."""

    def __init__(self, size, width):
        super().__init__()
        self.set_up()
        self.setAcceptHoverEvents(True)
        self.ratio = size.height() / size.width()
        self.width = width
        self.resizing = False

    def box(self):
        return QRectF(0, 0, self.width, self.width * self.ratio)

    def handle(self):
        corner = self.box().bottomRight()
        half = HANDLE / 2
        return QRectF(corner.x() - half, corner.y() - half, HANDLE, HANDLE)

    def boundingRect(self):
        return self.box().adjusted(-2, -2, HANDLE, HANDLE)

    def shape(self):
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.WindingFill)
        path.addRect(self.box())
        if self.isSelected():
            path.addRect(self.handle())
        return path

    def hoverMoveEvent(self, event):
        corner = self.isSelected() and self.handle().contains(event.pos())
        shapes = Qt.CursorShape
        self.setCursor(shapes.SizeFDiagCursor if corner else shapes.SizeAllCursor)

    def mousePressEvent(self, event):
        self.resizing = self.isSelected() and self.handle().contains(event.pos())
        if not self.resizing:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not self.resizing:
            super().mouseMoveEvent(event)
            return
        page = self.view().page_near(self.sceneBoundingRect().center())
        room = page.sceneBoundingRect().bottomRight() - self.pos()
        width = max(event.pos().x(), event.pos().y() / self.ratio, SMALLEST)
        self.prepareGeometryChange()
        self.width = min(width, room.x(), room.y() / self.ratio)
        self.view().changed.emit()

    def mouseReleaseEvent(self, event):
        if not self.resizing:
            super().mouseReleaseEvent(event)
        self.resizing = False

    def paint(self, painter, option, widget=None):
        painter.save()
        self.draw(painter)
        painter.restore()
        if self.isSelected() and not self.scene().exporting:
            self.draw_frame(painter)
            painter.fillRect(self.handle(), QColor(style.GOLD))


class PictureItem(BoxItem):
    def __init__(self, image, width):
        super().__init__(image.size(), width)
        self.image = image

    def draw(self, painter):
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self.box(), self.image)


class SignatureItem(BoxItem):
    """The strokes of a signature: they stay sharp at any size."""

    def __init__(self, path, pen_width, colour, width):
        self.bounds = path.boundingRect().adjusted(
            -pen_width, -pen_width, pen_width, pen_width
        )
        super().__init__(self.bounds.size(), width)
        self.path, self.pen_width, self.ink = path, pen_width, colour

    def colour(self):
        return self.ink

    def set_colour(self, colour):
        self.ink = colour
        self.update()
        self.view().changed.emit()

    def draw(self, painter):
        scale = self.width / self.bounds.width()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(scale, scale)
        painter.translate(-self.bounds.topLeft())
        painter.strokePath(self.path, ink_pen(self.ink, self.pen_width))


def ink_pen(colour, width):
    return QPen(
        QColor(colour),
        width,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )


# --- drawing a signature ----------------------------------------------------------
class SignaturePad(QWidget):
    """White paper to sign on, with the mouse, a pen or a finger."""

    signed = Signal(bool)
    PEN = 2.4

    def __init__(self, colour):
        super().__init__()
        self.setFixedSize(520, 200)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.colour = colour
        self.strokes = []

    def path(self):
        """The strokes, smoothed: curves through the middles of the segments."""
        path = QPainterPath()
        for points in self.strokes:
            path.moveTo(points[0])
            for a, b in zip(points[1:], points[2:]):
                path.quadTo(a, (a + b) / 2)
            path.lineTo(
                points[-1] + (QPointF(0.1, 0) if len(points) == 1 else QPointF())
            )
        return path

    def clear(self):
        self.strokes = []
        self.signed.emit(False)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.strokes.append([event.position()])
            self.signed.emit(True)
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.strokes:
            self.strokes[-1].append(event.position())
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), Qt.GlobalColor.white)
        painter.setPen(QPen(QColor("#C9C6BE"), 1))
        painter.drawLine(QPointF(40, 150.5), QPointF(self.width() - 40, 150.5))
        painter.strokePath(self.path(), ink_pen(self.colour, self.PEN))


class SignatureDialog(QDialog):
    def __init__(self, parent, colour):
        super().__init__(parent)
        self.setWindowTitle("Draw your signature")
        self.pad = SignaturePad(colour)
        add = named(tab_button("Add to the page", self.accept), "primary")
        add.setEnabled(False)
        add.setDefault(True)
        self.pad.signed.connect(add.setEnabled)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        clear = tab_button("Clear", self.pad.clear)
        cancel = tab_button("Cancel", self.reject)
        for button in (clear, cancel):
            button.setAutoDefault(False)  # Enter never clears the signature
        buttons.addWidget(clear)
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(add)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(16)
        layout.addWidget(self.pad)
        layout.addLayout(buttons)


# --- the pages --------------------------------------------------------------------
class PageItem(QGraphicsItem):
    """A page of the PDF. The view renders it when it becomes visible."""

    def __init__(self, index, size):
        super().__init__()
        self.index, self.size = index, size
        self.image = None

    def boundingRect(self):
        return QRectF(QPointF(0, 0), self.size)

    def paint(self, painter, option, widget=None):
        if self.scene().exporting:
            return
        painter.fillRect(self.boundingRect(), Qt.GlobalColor.white)
        if self.image:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(
                self.boundingRect(), self.image, QRectF(self.image.rect())
            )


class PagesView(QGraphicsView):
    """All the pages, one under the other, and what was added on them."""

    changed = Signal()  # an addition was put, moved, modified or removed
    selection_changed = Signal()
    page_changed = Signal(int)
    placed = Signal(QPointF)  # a click while `placing`

    def __init__(self):
        super().__init__()
        self.setAccessibleName("Pages of the PDF to edit")
        self.setAcceptDrops(False)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.pdf = None
        self.pages = []
        self.fitted = True  # the page follows the width of the window
        self.placing = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.render_visible)
        self.verticalScrollBar().valueChanged.connect(self.scrolled)

    def show_pdf(self, pdf):
        old, self.pdf = self.scene(), pdf
        scene = QGraphicsScene(self)
        scene.exporting = False
        self.pages = [PageItem(i, pdf.pagePointSize(i)) for i in range(pdf.pageCount())]
        width = max(page.size.width() for page in self.pages)
        y = 0
        for page in self.pages:
            page.setPos((width - page.size.width()) / 2, y)
            scene.addItem(page)
            y += page.size.height() + GAP
        scene.setSceneRect(QRectF(-GAP, -GAP, width + 2 * GAP, y + GAP))
        scene.selectionChanged.connect(self.selection_changed)
        self.setScene(scene)
        if old:
            old.deleteLater()
        self.fit()
        self.verticalScrollBar().setValue(self.verticalScrollBar().minimum())

    # --- additions ---
    def additions(self):
        items = self.scene().items() if self.scene() else []
        return [item for item in items if isinstance(item, Addition)]

    def selected(self):
        return self.scene().selectedItems() if self.scene() else []

    def page_near(self, point):
        """The page under a point of the scene, or the nearest one."""

        def distance(page):
            rect = page.sceneBoundingRect()
            return max(rect.top() - point.y(), point.y() - rect.bottom(), 0)

        return min(self.pages, key=distance)

    def add(self, item, pos=None):
        """Put an item at ``pos``, or in the middle of what is visible."""
        if pos is None:
            middle = self.mapToScene(self.viewport().rect().center())
            pos = middle - item.box().center()
        self.scene().clearSelection()
        self.scene().addItem(item)
        item.setPos(item.inside(pos))
        item.setSelected(True)
        self.setFocus()
        self.changed.emit()

    def remove(self, items):
        for item in items:
            if item.scene():
                item.scene().removeItem(item)
        self.changed.emit()

    def set_placing(self, placing):
        self.placing = placing
        if placing:
            self.viewport().setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.viewport().unsetCursor()
        self.setInteractive(not placing)

    def overlays(self):
        """For each page with additions, a one-page PDF of these additions."""
        pages = {
            self.page_near(i.sceneBoundingRect().center()) for i in self.additions()
        }
        self.scene().exporting = True
        try:
            return {page.index: self.overlay(page) for page in pages}
        finally:
            self.scene().exporting = False

    def overlay(self, page):
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QBuffer.OpenModeFlag.WriteOnly)
        writer = QPdfWriter(buffer)
        writer.setResolution(OVERLAY_DPI)
        # Whole points: the page of the overlay is never rounded.
        paper = QSizeF(ceil(page.size.width()), ceil(page.size.height()))
        writer.setPageSize(
            QPageSize(
                paper, QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch
            )
        )
        writer.setPageMargins(QMarginsF(0, 0, 0, 0))
        area = page.sceneBoundingRect()
        target = QRectF(QPointF(0, 0), area.size() * (OVERLAY_DPI / 72))
        painter = QPainter(writer)
        self.scene().render(painter, target, area)
        painter.end()
        buffer.close()
        return bytes(data)

    # --- zoom, scrolling and rendering ---
    def fit(self):
        self.fitted = True
        if self.scene():
            scale = self.viewport().width() / self.scene().sceneRect().width()
            self.resetTransform()
            self.scale(scale, scale)
            self.timer.start()

    def zoom(self, factor):
        scale = self.transform().m11() * factor
        if self.scene() and 0.1 < scale < 12:
            self.fitted = False
            self.scale(factor, factor)
            self.timer.start()

    def scrolled(self):
        self.timer.start()
        if self.pages:
            middle = self.mapToScene(self.viewport().rect().center())
            self.page_changed.emit(self.page_near(middle).index)

    def show_page(self, index):
        top = self.mapFromScene(self.pages[index].pos() - QPointF(0, GAP / 2)).y()
        bar = self.verticalScrollBar()
        bar.setValue(bar.value() + top)

    def render_visible(self):
        visible = self.mapToScene(self.viewport().rect()).boundingRect()
        scale = self.transform().m11() * self.devicePixelRatioF()
        for page in self.pages:
            if not page.sceneBoundingRect().intersects(visible):
                page.image = None
                continue
            side = max(page.size.width(), page.size.height())
            size = (page.size * min(scale, LARGEST_RENDER / side)).toSize()
            size = size.expandedTo(QSize(1, 1))
            if page.image is None or page.image.size() != size:
                page.image = render_page(self.pdf, page.index, size, 1)
                page.update()

    # --- events ---
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fitted:
            self.fit()
        else:
            self.timer.start()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoom(1.0015 ** event.angleDelta().y())
            event.accept()
        else:
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        if self.placing and event.button() == Qt.MouseButton.LeftButton:
            self.placed.emit(self.mapToScene(event.position().toPoint()))
        else:
            super().mousePressEvent(event)

    def keyPressEvent(self, event):
        typing = isinstance(self.scene() and self.scene().focusItem(), TextItem)
        if not typing and event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.remove(self.selected())
        elif self.placing and event.key() == Qt.Key.Key_Escape:
            self.placed.emit(QPointF())
        else:
            super().keyPressEvent(event)


# --- the tab ----------------------------------------------------------------------
class ChangedDelegate(PageDelegate):
    """One page: framed in gold when something was added on it."""

    def draw(self, painter, option, index, page, number):
        changed = index.data(CHANGED)
        current = option.state & QStyle.StateFlag.State_Selected
        painter.drawPixmap(page, index.data(Qt.ItemDataRole.DecorationRole))
        if changed:
            self.gilt(painter, page)
        if current:
            painter.setPen(QPen(QColor(style.INK), 1))
            painter.drawRect(QRectF(page).adjusted(-5.5, -5.5, 5.5, 5.5))
        else:
            self.ring(painter, option, page)
        painter.setPen(
            QColor(style.GOLD if changed else style.INK if current else style.MUTED)
        )
        painter.drawText(number, Qt.AlignmentFlag.AlignHCenter, index.data())


class EditPanel(PdfPanel):
    delegate = ChangedDelegate

    def __init__(self):
        super().__init__("PDF to edit")
        self.saved = True  # False once an addition is not in a saved file
        self.colour = INKS["Black"]
        self.grid.setAccessibleName("Pages of the PDF to edit")
        self.grid.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.grid.currentRowChanged.connect(self.go_to)
        self.view = PagesView()
        self.view.hide()
        self.view.changed.connect(self.view_changed)
        self.view.selection_changed.connect(self.show_selection)
        self.view.page_changed.connect(self.show_current)
        self.view.placed.connect(self.place_text)
        self.body.addWidget(self.view, 1)

        self.text_button = tab_button("Text", self.view.set_placing)
        self.text_button.setCheckable(True)
        self.text_button.setToolTip("Then click on the page and type")
        self.size = QSpinBox()
        self.size.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.size.setRange(4, 200)
        self.size.setValue(12)
        self.size.setSuffix(" pt")
        self.size.setFixedWidth(58)
        self.size.setToolTip("Size of the text")
        self.size.setAccessibleName("Size of the text")
        self.size.valueChanged.connect(self.set_size)
        self.remove_button = tab_button("Remove", self.remove)
        self.footer.addWidget(self.text_button)
        self.footer.addWidget(tab_button("Picture…", self.choose_picture))
        self.footer.addWidget(tab_button("Signature…", self.draw_signature))
        self.footer.addSpacing(12)
        self.footer.addWidget(self.size)
        self.inks = QButtonGroup(self)
        for name, colour in INKS.items():
            ink = named(QPushButton(), "ink")
            ink.setCheckable(True)
            ink.setChecked(colour == self.colour)
            ink.setStyleSheet(f"background: {colour};")
            ink.setToolTip(name)
            ink.setAccessibleName(f"{name} ink")
            ink.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            ink.clicked.connect(lambda _, c=colour: self.set_colour(c))
            ink.colour = colour
            self.inks.addButton(ink)
            self.footer.addWidget(ink)
        self.footer.addSpacing(12)
        self.footer.addWidget(self.remove_button)
        self.footer.addStretch(1)
        for text, name, slot in [
            ("−", "Zoom out", lambda: self.view.zoom(1 / 1.2)),
            ("+", "Zoom in", lambda: self.view.zoom(1.2)),
            ("Fit", "Fit the page to the window", self.view.fit),
        ]:
            button = tab_button(text, slot)
            button.setToolTip(name)
            button.setAccessibleName(name)
            self.footer.addWidget(button)

    # --- file ---
    def load(self, path):
        if self.may_discard():
            super().load(path)

    def may_discard(self):
        """Ask before losing additions that are in no saved file."""
        if self.saved:
            return True
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.question(
            self,
            "Discard the additions?",
            f"What you added to {self.document.path.name} is not saved.",
            buttons.Discard | buttons.Cancel,
            buttons.Cancel,
        )
        return answer == buttons.Discard

    def loaded(self):
        self.error.clear()
        self.grid.setFixedWidth(CELL.width() + SCROLLBAR_ROOM + 6)
        self.view.show()
        self.view.show_pdf(self.document.pdf)
        self.show_current(0)
        self.view_changed()

    # --- pages ---
    def go_to(self, row):
        if row >= 0 and self.view.pages:
            self.view.show_page(row)
            self.show_current(row)  # a short last page may not reach the middle

    def show_current(self, index):
        self.grid.blockSignals(True)
        self.grid.setCurrentRow(index)
        self.grid.blockSignals(False)
        self.grid.viewport().update()

    # --- additions ---
    def place_text(self, point):
        self.text_button.setChecked(False)
        self.view.set_placing(False)
        if point.isNull():  # Escape
            return
        item = TextItem(self.size.value(), self.colour)
        # The first line is centred on the click.
        self.view.add(item, point - QPointF(2, item.box().height() / 2))
        item.edit()

    def choose_picture(self):
        start = str(self.document.path.parent)
        path, _ = QFileDialog.getOpenFileName(self, "Add a picture", start, PICTURES)
        if path:
            self.add_picture(path)

    def add_picture(self, path):
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)  # photos taken with the phone upright
        image = reader.read()
        if image.isNull():
            self.error.setText(f"Cannot read {Path(path).name}")
            return
        self.error.clear()
        if image.hasAlphaChannel():
            image = image.convertToFormat(QImage.Format.Format_ARGB32)
        page = self.view.pages[self.grid.currentRow()].size
        width = min(
            page.width() / 3, page.height() / 3 * image.width() / image.height()
        )
        self.view.add(PictureItem(image, width))

    def draw_signature(self):
        dialog = SignatureDialog(self, self.colour)
        if dialog.exec():
            self.add_signature(dialog.pad.path(), dialog.pad.PEN)

    def add_signature(self, path, pen_width):
        # Signed on 520 pixels, put on the page at about a third of that.
        width = max((path.boundingRect().width() + 2 * pen_width) * 0.36, SMALLEST)
        self.view.add(SignatureItem(path, pen_width, self.colour, width))

    def remove(self):
        self.view.remove(self.view.selected())

    def set_size(self, size):
        for item in self.view.selected():
            if isinstance(item, TextItem) and item.size() != size:
                item.set_size(size)

    def set_colour(self, colour):
        self.colour = colour
        for item in self.view.selected():
            if hasattr(item, "set_colour"):
                item.set_colour(colour)

    def show_selection(self):
        """Show the size and the ink of the selected addition."""
        selected = self.view.selected()
        self.remove_button.setEnabled(bool(selected))
        for item in selected:
            if isinstance(item, TextItem):
                self.size.setValue(item.size())
            if hasattr(item, "colour"):
                self.colour = item.colour().upper()
                for ink in self.inks.buttons():
                    ink.setChecked(ink.colour == self.colour)

    def view_changed(self):
        additions = self.view.additions()
        self.saved = not additions
        pages = {
            self.view.page_near(i.sceneBoundingRect().center()).index for i in additions
        }
        for i in range(self.grid.count()):
            self.grid.item(i).setData(CHANGED, i in pages)
        self.show_selection()
        self.changed.emit()


class EditPage(QWidget):
    def __init__(self):
        super().__init__()
        self.panel = EditPanel()
        self.panel.changed.connect(self.update_summary)
        self.spine = Spine("Save as…", self.save)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        row = QVBoxLayout()
        row.setContentsMargins(20, 0, 20, 0)
        row.addWidget(self.panel)
        layout.addLayout(row, 1)
        layout.addWidget(self.spine)
        self.update_summary()

    def update_summary(self):
        if not self.panel.document:
            self.spine.show_summary("Open or drop a PDF", "", False)
            return
        count = len(self.panel.view.additions())
        if count:
            self.spine.show_summary("", plural(count, "addition"), True)
        else:
            self.spine.show_summary("Add text, a picture or a signature", "", False)

    def save(self):
        source = self.panel.document.path
        self.panel.view.scene().clearFocus()  # ends the typing of a text
        output = ask_output(
            self, "Save the PDF", source.with_name(f"{source.stem}_edited.pdf")
        )
        if not output:
            return
        try:
            stamp_pdf(self.panel.document.file(), self.panel.view.overlays(), output)
        except Exception as error:  # show any pypdf or file error to the user
            QMessageBox.critical(self, "Saving failed", str(error))
            return
        self.panel.saved = True
        self.spine.show_saved(f"Saved to {Path(output).name}", output)
