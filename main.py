
import sys
import shutil
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QGraphicsView, QGraphicsScene,
    QMessageBox, QFrame, QTreeView, QFileSystemModel, QSplitter,
    QInputDialog, QStackedWidget, QMenu, QStyledItemDelegate
)
from PySide6.QtGui import (
    QPixmap, QImage, QPainter, QColor, QDesktopServices
)
from PySide6.QtCore import (
    Qt, QDir, QRect, QUrl, QItemSelectionModel
)

from pdf_engine import PDFCompareEngine


WORKSPACE = Path.home() / "Documents" / "PDFCompare_Documents"
WORKSPACE.mkdir(parents=True, exist_ok=True)


APP_STYLE = """
* {
    font-family: "Segoe UI";
    font-size: 10pt;
}
QMainWindow, QWidget#central {
    background: #F3F5F8;
    color: #202938;
}
QFrame#topbar {
    background: #FFFFFF;
    border-bottom: 1px solid #E5E9F0;
}
QLabel#appIcon {
    background: #EAF2FF;
    color: #2563EB;
    border-radius: 10px;
    font-size: 17pt;
    font-weight: 800;
    min-width: 38px;
    max-width: 38px;
    min-height: 38px;
    max-height: 38px;
}
QLabel#appTitle {
    color: #182230;
    font-size: 15pt;
    font-weight: 750;
}
QLabel#appSubtitle {
    color: #8993A3;
    font-size: 8pt;
}
QFrame#sidebar {
    background: #202A39;
    border: none;
}
QLabel#sideHeading {
    color: #F5F7FA;
    font-size: 10pt;
    font-weight: 700;
}
QLabel#sideHint {
    color: #9AA8BA;
    font-size: 8pt;
}
QTreeView {
    background: #273446;
    color: #E7EDF5;
    border: 1px solid #35445A;
    border-radius: 9px;
    padding: 6px;
    outline: 0;
    show-decoration-selected: 1;
    selection-background-color: #365783;
    selection-color: #FFFFFF;
}
QTreeView::item {
    min-height: 29px;
    padding: 3px 4px;
    border-radius: 5px;
}
QTreeView::item:hover {
    background: #324258;
}
QTreeView::item:selected {
    background: #365783;
    color: #FFFFFF;
}
QPushButton {
    border: none;
    border-radius: 8px;
    padding: 9px 13px;
    font-weight: 600;
}
QPushButton#compareButton {
    background: #3478F6;
    color: white;
    padding: 12px;
    font-weight: 700;
}
QPushButton#compareButton:hover {
    background: #2567DF;
}
QPushButton#compareButton:pressed {
    background: #1D56BE;
}
QPushButton#navButton, QPushButton#toolButton {
    background: #FFFFFF;
    color: #344054;
    border: 1px solid #DCE2EA;
}
QPushButton#navButton:hover, QPushButton#toolButton:hover {
    background: #F6F8FB;
    border-color: #BFCADB;
}
QPushButton:disabled {
    color: #AAB3C0;
    background: #EEF1F5;
}
QFrame#contentCard {
    background: #FFFFFF;
    border: 1px solid #E3E8EF;
    border-radius: 12px;
}
QLabel#sectionTitle {
    color: #202938;
    font-size: 12pt;
    font-weight: 700;
}
QLabel#muted {
    color: #8A94A4;
    font-size: 9pt;
}
QLabel#fileChip {
    background: #F1F5FB;
    color: #43536A;
    border: 1px solid #E2E8F0;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 9pt;
}
QLabel#pageCounter {
    color: #536176;
    font-weight: 600;
    padding: 0 12px;
}
QGraphicsView {
    background: #E9EDF3;
    border: none;
    border-radius: 9px;
}
QStatusBar {
    background: #FFFFFF;
    color: #7A8595;
    border-top: 1px solid #E5E9F0;
}
QMenu {
    background: #FFFFFF;
    color: #202938;
    border: 1px solid #DCE2EA;
    padding: 5px;
    border-radius: 8px;
}
QMenu::item {
    padding: 8px 26px 8px 12px;
    border-radius: 5px;
}
QMenu::item:selected {
    background: #EAF2FF;
    color: #1D4ED8;
}
"""


class HoverMenuDelegate(QStyledItemDelegate):

    def __init__(self, tree):
        super().__init__(tree)
        self.tree = tree

    def paint(self, painter, option, index):

        opt = option.__class__(option)

        hovered = self.tree.hovered_index

        show_menu = (
            hovered is not None
            and hovered.isValid()
            and hovered == index
            and index.column() == 0
        )

        if show_menu:
            opt.rect = opt.rect.adjusted(0, 0, -27, 0)

        super().paint(painter, opt, index)

        if show_menu:

            painter.save()
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            button_rect = QRect(
                option.rect.right() - 25,
                option.rect.top() + 3,
                22,
                option.rect.height() - 6
            )

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#405570"))
            painter.drawRoundedRect(button_rect, 5, 5)

            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(
                button_rect,
                Qt.AlignmentFlag.AlignCenter,
                "⋮"
            )

            painter.restore()


class HoverMenuTreeView(QTreeView):

    def __init__(self):
        super().__init__()

        self.hovered_index = None
        self.menu_callback = None

        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setItemDelegate(HoverMenuDelegate(self))

        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDropIndicatorShown(False)

    def mouseMoveEvent(self, event):

        index = self.indexAt(event.position().toPoint())

        if index != self.hovered_index:
            self.hovered_index = index
            self.viewport().update()

        super().mouseMoveEvent(event)

    def leaveEvent(self, event):

        self.hovered_index = None
        self.viewport().update()

        super().leaveEvent(event)

    def mousePressEvent(self, event):

        point = event.position().toPoint()
        index = self.indexAt(point)

        if (
            event.button() == Qt.MouseButton.LeftButton
            and index.isValid()
            and index.column() == 0
        ):

            rect = self.visualRect(index)

            menu_area = QRect(
                rect.right() - 28,
                rect.top(),
                28,
                rect.height()
            )

            if menu_area.contains(point) and self.menu_callback:

                self.setCurrentIndex(index)

                self.selectionModel().select(
                    index,
                    QItemSelectionModel.SelectionFlag.ClearAndSelect
                    | QItemSelectionModel.SelectionFlag.Rows
                )

                global_position = self.viewport().mapToGlobal(point)

                self.menu_callback(index, global_position)
                return

        super().mousePressEvent(event)

    def dragEnterEvent(self, event):

        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):

        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):

        if not event.mimeData().hasUrls():
            event.ignore()
            return

        point = event.position().toPoint()
        index = self.indexAt(point)

        destination = WORKSPACE

        if index.isValid():

            path = Path(self.model().filePath(index))

            if path.is_dir():
                destination = path
            elif path.is_file():
                destination = path.parent

        files = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if url.isLocalFile()
        ]

        window = self.window()

        if hasattr(window, "add_dropped_pdfs"):
            window.add_dropped_pdfs(files, destination)
            event.acceptProposedAction()
        else:
            event.ignore()


class ImageViewer(QGraphicsView):

    def __init__(self):
        super().__init__()

        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)

        self.setDragMode(
            QGraphicsView.DragMode.ScrollHandDrag
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.setResizeAnchor(
            QGraphicsView.ViewportAnchor.AnchorViewCenter
        )

        self.setBackgroundBrush(Qt.GlobalColor.transparent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumSize(400, 300)

    def show_image(self, image):

        height, width, channels = image.shape

        qimage = QImage(
            image.data,
            width,
            height,
            channels * width,
            QImage.Format.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qimage)

        self.scene.clear()
        self.scene.addPixmap(pixmap)
        self.scene.setSceneRect(pixmap.rect().toRectF())

        self.fit_page()

    def fit_page(self):

        if not self.scene.items():
            return

        self.resetTransform()

        self.fitInView(
            self.scene.sceneRect(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

    def zoom_in(self):
        self.scale(1.2, 1.2)

    def zoom_out(self):
        self.scale(1 / 1.2, 1 / 1.2)

    def wheelEvent(self, event):

        factor = 1.15

        if event.angleDelta().y() > 0:
            self.scale(factor, factor)
        else:
            self.scale(1 / factor, 1 / factor)


class PDFCompareApp(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("PDF Compare")
        self.resize(1500, 920)
        self.setMinimumSize(1050, 680)

        self.engine = None
        self.page_number = 0

        self.init_ui()

    def init_ui(self):

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")

        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(22, 13, 24, 13)
        top_layout.setSpacing(12)

        app_icon = QLabel("PDF")
        app_icon.setObjectName("appIcon")
        app_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)

        title = QLabel("PDF Compare")
        title.setObjectName("appTitle")

        subtitle = QLabel("Porównywanie dokumentacji")
        subtitle.setObjectName("appSubtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        top_layout.addWidget(app_icon)
        top_layout.addLayout(title_box)
        top_layout.addStretch()

        workspace_label = QLabel("OBSZAR ROBOCZY")
        workspace_label.setObjectName("muted")

        top_layout.addWidget(workspace_label)
        root.addWidget(topbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setChildrenCollapsible(False)

        root.addWidget(splitter, 1)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setMinimumWidth(245)
        sidebar.setMaximumWidth(390)

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 16)
        side_layout.setSpacing(11)

        side_title = QLabel("MOJE DOKUMENTY")
        side_title.setObjectName("sideHeading")

        side_hint = QLabel(
            "Najedź na element, aby otworzyć menu ⋮\n"
            "Możesz też przeciągnąć tutaj pliki PDF."
        )
        side_hint.setObjectName("sideHint")

        side_layout.addWidget(side_title)
        side_layout.addWidget(side_hint)

        self.model = QFileSystemModel()
        self.model.setRootPath(str(WORKSPACE))

        self.model.setFilter(
            QDir.Filter.AllDirs
            | QDir.Filter.Files
            | QDir.Filter.NoDotAndDotDot
        )

        self.model.setNameFilters(["*.pdf"])
        self.model.setNameFilterDisables(False)

        self.tree = HoverMenuTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(
            self.model.index(str(WORKSPACE))
        )

        self.tree.setSelectionMode(
            QTreeView.SelectionMode.ExtendedSelection
        )

        self.tree.setSelectionBehavior(
            QTreeView.SelectionBehavior.SelectRows
        )

        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(17)
        self.tree.setAnimated(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setColumnWidth(0, 245)

        self.tree.menu_callback = self.show_item_menu

        for column in range(1, 4):
            self.tree.hideColumn(column)

        side_layout.addWidget(self.tree, 1)

        # TRZY PRZYCISKI

        self.btn_folder = QPushButton("＋  Nowy folder")
        self.btn_folder.setObjectName("navButton")
        self.btn_folder.clicked.connect(lambda: self.create_folder())
        side_layout.addWidget(self.btn_folder)

        self.btn_add = QPushButton("＋  Dodaj PDF")
        self.btn_add.setObjectName("navButton")
        self.btn_add.clicked.connect(lambda: self.add_pdfs())
        side_layout.addWidget(self.btn_add)

        self.btn_compare = QPushButton("Porównaj wybrane  →")
        self.btn_compare.setObjectName("compareButton")
        self.btn_compare.clicked.connect(self.compare_selected)

        side_layout.addSpacing(5)
        side_layout.addWidget(self.btn_compare)

        splitter.addWidget(sidebar)

        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 20, 22, 16)
        content_layout.setSpacing(13)

        heading_row = QHBoxLayout()
        heading_text = QVBoxLayout()
        heading_text.setSpacing(2)

        section_title = QLabel("Porównanie dokumentów")
        section_title.setObjectName("sectionTitle")

        self.status_label = QLabel(
            "Wybierz dwa pliki PDF z panelu po lewej stronie"
        )
        self.status_label.setObjectName("muted")

        heading_text.addWidget(section_title)
        heading_text.addWidget(self.status_label)

        heading_row.addLayout(heading_text)
        heading_row.addStretch()

        self.page_badge = QLabel("STRONA  —")
        self.page_badge.setObjectName("fileChip")

        heading_row.addWidget(self.page_badge)
        content_layout.addLayout(heading_row)

        card = QFrame()
        card.setObjectName("contentCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(10)

        files_row = QHBoxLayout()

        self.file1_label = QLabel("Wersja 1  ·  nie wybrano")
        self.file1_label.setObjectName("fileChip")

        self.file2_label = QLabel("Wersja 2  ·  nie wybrano")
        self.file2_label.setObjectName("fileChip")

        files_row.addWidget(self.file1_label, 1)
        files_row.addWidget(self.file2_label, 1)

        card_layout.addLayout(files_row)

        self.preview_stack = QStackedWidget()

        self.empty_state = QFrame()
        self.empty_state.setStyleSheet(
            "QFrame { background: #E9EDF3; border-radius: 9px; }"
        )

        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        empty_icon = QLabel("PDF")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setStyleSheet(
            "color: #AAB5C4; font-size: 30pt; font-weight: 800;"
        )

        empty_title = QLabel("Tutaj pojawi się porównanie")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_title.setStyleSheet(
            "color: #536176; font-size: 13pt; font-weight: 700;"
        )

        empty_hint = QLabel(
            "Zaznacz dwa pliki PDF po lewej stronie "
            "i kliknij „Porównaj wybrane”."
        )
        empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_hint.setWordWrap(True)
        empty_hint.setStyleSheet("color: #8994A4;")

        empty_layout.addWidget(empty_icon)
        empty_layout.addSpacing(8)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_hint)

        self.viewer = ImageViewer()

        self.preview_stack.addWidget(self.empty_state)
        self.preview_stack.addWidget(self.viewer)

        card_layout.addWidget(self.preview_stack, 1)
        content_layout.addWidget(card, 1)

        bottom_row = QHBoxLayout()

        self.btn_prev = QPushButton("←  Poprzednia")
        self.btn_prev.setObjectName("navButton")

        self.btn_next = QPushButton("Następna  →")
        self.btn_next.setObjectName("navButton")

        self.page_label = QLabel("Strona — / —")
        self.page_label.setObjectName("pageCounter")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_zoom_out = QPushButton("−")
        self.btn_zoom_out.setObjectName("toolButton")
        self.btn_zoom_out.setFixedWidth(42)

        self.btn_zoom_in = QPushButton("+")
        self.btn_zoom_in.setObjectName("toolButton")
        self.btn_zoom_in.setFixedWidth(42)

        self.btn_fit = QPushButton("Dopasuj")
        self.btn_fit.setObjectName("toolButton")

        self.btn_prev.clicked.connect(self.previous_page)
        self.btn_next.clicked.connect(self.next_page)
        self.btn_zoom_out.clicked.connect(self.viewer.zoom_out)
        self.btn_zoom_in.clicked.connect(self.viewer.zoom_in)
        self.btn_fit.clicked.connect(self.viewer.fit_page)

        bottom_row.addWidget(self.btn_prev)
        bottom_row.addStretch()
        bottom_row.addWidget(self.page_label)
        bottom_row.addStretch()
        bottom_row.addWidget(self.btn_zoom_out)
        bottom_row.addWidget(self.btn_zoom_in)
        bottom_row.addWidget(self.btn_fit)
        bottom_row.addWidget(self.btn_next)

        content_layout.addLayout(bottom_row)

        splitter.addWidget(content)
        splitter.setSizes([310, 1190])

        self.setStatusBar(self.statusBar())

        self.statusBar().showMessage(
            f"Dokumenty są przechowywane w: {WORKSPACE}"
        )

        self.update_navigation_buttons(False)

    # MENU ELEMENTÓW

    def show_item_menu(self, index, global_position):

        path = Path(self.model.filePath(index))
        menu = QMenu(self)

        if path.is_dir():

            new_folder = menu.addAction("Nowy podfolder")
            add_files = menu.addAction("Dodaj pliki PDF")

            menu.addSeparator()

            rename = menu.addAction("Zmień nazwę")
            delete = menu.addAction("Usuń")

            chosen = menu.exec(global_position)

            if chosen == new_folder:
                self.create_folder(path)
            elif chosen == add_files:
                self.add_pdfs(path)
            elif chosen == rename:
                self.rename_item(path)
            elif chosen == delete:
                self.delete_folder(path)

        elif path.is_file() and path.suffix.lower() == ".pdf":

            open_action = menu.addAction("Otwórz")
            rename = menu.addAction("Zmień nazwę")
            delete = menu.addAction("Usuń")

            chosen = menu.exec(global_position)

            if chosen == open_action:
                self.open_pdf(path)
            elif chosen == rename:
                self.rename_item(path)
            elif chosen == delete:
                self.delete_pdf(path)

    # POMOCNICZE

    def valid_name(self, name):

        return bool(
            name
            and name not in (".", "..")
            and not name.endswith((".", " "))
            and not any(
                char in name
                for char in '<>:"/\\|?*'
            )
        )

    def is_inside_workspace(self, path):

        try:
            resolved = path.resolve()
            workspace = WORKSPACE.resolve()

            return (
                resolved != workspace
                and resolved.is_relative_to(workspace)
            )

        except OSError:
            return False

    def get_selected_folder(self):

        indexes = self.tree.selectionModel().selectedRows(0)

        if indexes:
            path = Path(self.model.filePath(indexes[0]))
            return path.parent if path.is_file() else path

        return WORKSPACE

    # TWORZENIE FOLDERÓW

    def create_folder(self, parent=None):

        if parent is None:
            parent = self.get_selected_folder()

        name, ok = QInputDialog.getText(
            self,
            "Nowy folder",
            "Podaj nazwę folderu:"
        )

        if not ok or not name.strip():
            return

        name = name.strip()

        if not self.valid_name(name):
            QMessageBox.warning(
                self,
                "Nieprawidłowa nazwa",
                "Podana nazwa folderu jest nieprawidłowa."
            )
            return

        folder = parent / name

        if folder.exists():
            QMessageBox.warning(
                self,
                "Folder istnieje",
                "Folder o tej nazwie już istnieje."
            )
            return

        try:
            folder.mkdir(parents=True)

            self.tree.expand(
                self.model.index(str(parent))
            )

            self.statusBar().showMessage(
                f"Utworzono folder: {name}",
                4000
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Błąd tworzenia folderu",
                str(error)
            )

    # DODAWANIE PDF

    def add_pdfs(self, destination=None):

        if destination is None:
            destination = self.get_selected_folder()

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Dodaj dokumenty PDF",
            "",
            "Pliki PDF (*.pdf)"
        )

        if not files:
            return

        self.add_dropped_pdfs(
            [Path(file) for file in files],
            destination
        )

    def add_dropped_pdfs(self, files, destination=None):

        if destination is None:
            destination = WORKSPACE

        destination = Path(destination)

        if not destination.is_dir():
            destination = WORKSPACE

        added = 0

        for source in files:

            source = Path(source)

            if not source.is_file():
                continue

            if source.suffix.lower() != ".pdf":
                continue

            try:
                if source.resolve() == (
                    destination / source.name
                ).resolve():
                    continue
            except OSError:
                continue

            target = destination / source.name
            counter = 2

            while target.exists():

                target = destination / (
                    f"{source.stem} ({counter}){source.suffix}"
                )
                counter += 1

            try:
                shutil.copy2(source, target)
                added += 1

            except Exception as error:
                QMessageBox.warning(
                    self,
                    "Błąd kopiowania",
                    f"Nie udało się skopiować "
                    f"{source.name}:\n{error}"
                )

        self.tree.expand(
            self.model.index(str(destination))
        )

        self.statusBar().showMessage(
            f"Dodano dokumentów PDF: {added}",
            5000
        )

    # ZMIANA NAZWY

    def rename_item(self, path):

        if not self.is_inside_workspace(path):
            QMessageBox.warning(
                self,
                "Zmiana nazwy",
                "Można zmieniać nazwy tylko elementów "
                "wewnątrz obszaru dokumentacji."
            )
            return

        is_pdf = (
            path.is_file()
            and path.suffix.lower() == ".pdf"
        )

        if not (path.is_dir() or is_pdf):
            return

        initial = path.stem if is_pdf else path.name

        new_name, ok = QInputDialog.getText(
            self,
            "Zmień nazwę",
            "Nowa nazwa:",
            text=initial
        )

        if not ok:
            return

        new_name = new_name.strip()

        if not self.valid_name(new_name):
            QMessageBox.warning(
                self,
                "Nieprawidłowa nazwa",
                "Podana nazwa jest nieprawidłowa."
            )
            return

        if is_pdf and not new_name.lower().endswith(".pdf"):
            new_name += ".pdf"

        target = path.with_name(new_name)

        if target == path:
            return

        if target.exists():
            QMessageBox.warning(
                self,
                "Nazwa zajęta",
                "Plik lub folder o takiej nazwie już istnieje."
            )
            return

        try:

            if self.engine:
                self.clear_comparison()

            path.rename(target)

            self.tree.setCurrentIndex(
                self.model.index(str(target))
            )

            self.statusBar().showMessage(
                f"Zmieniono nazwę na: {target.name}",
                5000
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Błąd zmiany nazwy",
                f"Nie udało się zmienić nazwy:\n{error}"
            )

    # OTWIERANIE PDF

    def open_pdf(self, path):

        if not path.is_file():
            return

        success = QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(path.resolve()))
        )

        if not success:
            QMessageBox.warning(
                self,
                "Otwieranie PDF",
                "Nie udało się otworzyć pliku w domyślnej aplikacji."
            )

    # CZYSZCZENIE PORÓWNANIA

    def clear_comparison(self):

        if self.engine:
            self.engine.close()
            self.engine = None

        self.page_number = 0

        self.file1_label.setText("Wersja 1  ·  nie wybrano")
        self.file2_label.setText("Wersja 2  ·  nie wybrano")

        self.file1_label.setToolTip("")
        self.file2_label.setToolTip("")

        self.status_label.setText(
            "Wybierz dwa pliki PDF z panelu po lewej stronie"
        )

        self.preview_stack.setCurrentWidget(self.empty_state)

        self.page_label.setText("Strona — / —")
        self.page_badge.setText("STRONA  —")

        self.update_navigation_buttons(False)

    # USUWANIE FOLDERU

    def delete_folder(self, folder):

        if not self.is_inside_workspace(folder):
            QMessageBox.warning(
                self,
                "Usuwanie folderu",
                "Można usuwać tylko foldery znajdujące się "
                "wewnątrz obszaru dokumentacji."
            )
            return

        if not folder.is_dir():
            return

        answer = QMessageBox.question(
            self,
            "Potwierdź usunięcie",
            f"Czy na pewno chcesz usunąć folder „{folder.name}”?\n\n"
            "Zostaną usunięte również wszystkie podfoldery "
            "i pliki PDF, które się w nim znajdują.\n"
            "Tej operacji nie można cofnąć.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.clear_comparison()
            shutil.rmtree(folder)

            self.statusBar().showMessage(
                f"Usunięto folder: {folder.name}",
                5000
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Błąd usuwania folderu",
                f"Nie udało się usunąć folderu:\n{error}"
            )

    # USUWANIE PDF

    def delete_pdf(self, pdf):

        if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
            return

        if not self.is_inside_workspace(pdf):
            QMessageBox.warning(
                self,
                "Usuwanie PDF",
                "Można usuwać tylko pliki znajdujące się "
                "w obszarze dokumentacji."
            )
            return

        answer = QMessageBox.question(
            self,
            "Potwierdź usunięcie",
            f"Czy na pewno chcesz usunąć plik PDF „{pdf.name}”?\n\n"
            "Plik zostanie usunięty z obszaru dokumentacji PDF Compare.\n"
            "Tej operacji nie można cofnąć.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.clear_comparison()
            pdf.unlink()

            self.statusBar().showMessage(
                f"Usunięto plik PDF: {pdf.name}",
                5000
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Błąd usuwania PDF",
                f"Nie udało się usunąć pliku:\n{error}"
            )

    # PORÓWNYWANIE PDF

    def compare_selected(self):

        indexes = self.tree.selectionModel().selectedRows(0)
        paths = []

        for index in indexes:

            path = Path(self.model.filePath(index))

            if path.is_file() and path.suffix.lower() == ".pdf":
                paths.append(path)

        if len(paths) != 2:
            QMessageBox.warning(
                self,
                "Wybór dokumentów",
                "Zaznacz dokładnie dwa pliki PDF."
            )
            return

        try:

            if self.engine:
                self.engine.close()

            self.engine = PDFCompareEngine(
                str(paths[0]),
                str(paths[1])
            )

            self.page_number = 0

            self.file1_label.setText(f"PDF 1  ·  {paths[0].name}")
            self.file2_label.setText(f"PDF 2  ·  {paths[1].name}")

            self.file1_label.setToolTip(str(paths[0]))
            self.file2_label.setToolTip(str(paths[1]))

            self.status_label.setText("Wynik porównania")

            self.preview_stack.setCurrentWidget(self.viewer)

            self.update_comparison()

        except Exception as error:

            self.engine = None

            QMessageBox.critical(
                self,
                "Błąd porównania",
                str(error)
            )

            self.update_navigation_buttons(False)

    def update_comparison(self):

        if not self.engine:
            return

        try:

            image = self.engine.compare_page(self.page_number)
            self.viewer.show_image(image)

            total = self.engine.page_count
            current = self.page_number + 1

            self.page_label.setText(
                f"Strona {current} / {total}"
            )

            self.page_badge.setText(
                f"STRONA  {current} / {total}"
            )

            self.update_navigation_buttons(True)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Błąd wyświetlania strony",
                str(error)
            )

    # NAWIGACJA

    def update_navigation_buttons(self, enabled):

        self.btn_prev.setEnabled(
            enabled and self.page_number > 0
        )

        self.btn_next.setEnabled(
            enabled
            and self.engine is not None
            and self.page_number < self.engine.page_count - 1
        )

        self.btn_zoom_in.setEnabled(enabled)
        self.btn_zoom_out.setEnabled(enabled)
        self.btn_fit.setEnabled(enabled)

    def previous_page(self):

        if self.engine and self.page_number > 0:
            self.page_number -= 1
            self.update_comparison()

    def next_page(self):

        if (
            self.engine
            and self.page_number < self.engine.page_count - 1
        ):
            self.page_number += 1
            self.update_comparison()

    def closeEvent(self, event):

        if self.engine:
            self.engine.close()

        event.accept()


if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    window = PDFCompareApp()
    window.show()

    sys.exit(app.exec())
