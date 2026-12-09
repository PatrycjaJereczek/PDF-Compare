import sys
import shutil
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QGraphicsView, QGraphicsScene,
    QMessageBox, QFrame, QTreeView, QFileSystemModel, QSplitter,
    QInputDialog, QStackedWidget, QSizePolicy
)
from PySide6.QtGui import QPixmap, QImage, QFont
from PySide6.QtCore import Qt, QDir

from pdf_engine import PDFCompareEngine


# Folder przechowywania dokumentacji – niezależny od lokalizacji aplikacji.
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
QPushButton#sideButton {
    background: #34445A;
    color: #EAF0F7;
    text-align: left;
    padding: 10px 12px;
}
QPushButton#sideButton:hover {
    background: #405570;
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
"""


class ImageViewer(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setBackgroundBrush(Qt.GlobalColor.transparent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumSize(400, 300)

    def show_image(self, image):
        height, width, channels = image.shape
        qimage = QImage(
            image.data, width, height, channels * width,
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

        # Górny pasek aplikacji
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

        # Główna część okna
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setChildrenCollapsible(False)
        root.addWidget(splitter, 1)

        # Lewy panel – biblioteka dokumentów
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setMinimumWidth(245)
        sidebar.setMaximumWidth(390)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(16, 20, 16, 16)
        side_layout.setSpacing(11)

        side_title = QLabel("MOJE DOKUMENTY")
        side_title.setObjectName("sideHeading")
        side_hint = QLabel("Foldery i pliki PDF")
        side_hint.setObjectName("sideHint")
        side_layout.addWidget(side_title)
        side_layout.addWidget(side_hint)

        self.model = QFileSystemModel()
        self.model.setRootPath(str(WORKSPACE))
        self.model.setFilter(
            QDir.Filter.AllDirs |
            QDir.Filter.Files |
            QDir.Filter.NoDotAndDotDot
        )
        self.model.setNameFilters(["*.pdf"])
        self.model.setNameFilterDisables(False)

        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(self.model.index(str(WORKSPACE)))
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
        for column in range(1, 4):
            self.tree.hideColumn(column)
        side_layout.addWidget(self.tree, 1)

        self.btn_folder = QPushButton("＋   Utwórz folder")
        self.btn_folder.setObjectName("sideButton")
        self.btn_add = QPushButton("＋   Dodaj pliki PDF")
        self.btn_add.setObjectName("sideButton")
        self.btn_delete_folder = QPushButton("－   Usuń folder")
        self.btn_delete_folder.setObjectName("sideButton")
        self.btn_compare = QPushButton("Porównaj wybrane  →")
        self.btn_compare.setObjectName("compareButton")

        self.btn_folder.clicked.connect(self.create_folder)
        self.btn_add.clicked.connect(self.add_pdfs)
        self.btn_delete_folder.clicked.connect(self.delete_folder)
        self.btn_compare.clicked.connect(self.compare_selected)

        side_layout.addWidget(self.btn_folder)
        side_layout.addWidget(self.btn_add)
        side_layout.addWidget(self.btn_delete_folder)
        side_layout.addSpacing(5)
        side_layout.addWidget(self.btn_compare)

        splitter.addWidget(sidebar)

        # Prawy panel – obszar porównania
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 20, 22, 16)
        content_layout.setSpacing(13)

        heading_row = QHBoxLayout()
        heading_text = QVBoxLayout()
        heading_text.setSpacing(2)

        section_title = QLabel("Porównanie dokumentów")
        section_title.setObjectName("sectionTitle")
        self.status_label = QLabel("Wybierz dwa pliki PDF z panelu po lewej stronie")
        self.status_label.setObjectName("muted")

        heading_text.addWidget(section_title)
        heading_text.addWidget(self.status_label)
        heading_row.addLayout(heading_text)
        heading_row.addStretch()

        self.page_badge = QLabel("STRONA  —")
        self.page_badge.setObjectName("fileChip")
        heading_row.addWidget(self.page_badge)
        content_layout.addLayout(heading_row)

        # Karta z nazwami porównywanych plików i podglądem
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
            "Zaznacz dwa pliki PDF po lewej stronie i kliknij „Porównaj wybrane”."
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

        # Dolny pasek narzędzi podglądu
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

    def get_selected_folder(self):
        indexes = self.tree.selectionModel().selectedRows(0)
        if indexes:
            path = Path(self.model.filePath(indexes[0]))
            return path.parent if path.is_file() else path
        return WORKSPACE

    def create_folder(self):
        name, ok = QInputDialog.getText(
            self, "Nowy folder", "Podaj nazwę folderu:"
        )
        if not ok or not name.strip():
            return

        name = name.strip()
        if (
            name in [".", ".."] or
            name.endswith((".", " ")) or
            any(char in name for char in '<>:"/\\|?*')
        ):
            QMessageBox.warning(
                self, "Nieprawidłowa nazwa",
                "Podana nazwa folderu jest nieprawidłowa."
            )
            return

        folder = self.get_selected_folder() / name
        if folder.exists():
            QMessageBox.warning(
                self, "Folder istnieje",
                "Folder o tej nazwie już istnieje."
            )
            return

        try:
            folder.mkdir(parents=True)
            self.tree.expand(self.model.index(str(folder.parent)))
            self.statusBar().showMessage(f"Utworzono folder: {name}", 4000)
        except Exception as error:
            QMessageBox.critical(self, "Błąd tworzenia folderu", str(error))

    def delete_folder(self):
        indexes = self.tree.selectionModel().selectedRows(0)

        if len(indexes) != 1:
            QMessageBox.warning(
                self, "Usuwanie folderu",
                "Zaznacz dokładnie jeden folder, który chcesz usunąć."
            )
            return

        folder = Path(self.model.filePath(indexes[0]))

        # Nie pozwalaj usuwać głównego folderu dokumentacji ani jego nadrzędnych katalogów.
        try:
            folder_resolved = folder.resolve()
            workspace_resolved = WORKSPACE.resolve()
            if folder_resolved == workspace_resolved or not folder_resolved.is_relative_to(workspace_resolved):
                QMessageBox.warning(
                    self, "Usuwanie folderu",
                    "Można usuwać tylko foldery znajdujące się wewnątrz obszaru dokumentacji."
                )
                return
        except OSError as error:
            QMessageBox.critical(self, "Błąd folderu", str(error))
            return

        if not folder.is_dir():
            QMessageBox.warning(
                self, "Usuwanie folderu",
                "Zaznacz folder, a nie plik PDF."
            )
            return

        answer = QMessageBox.question(
            self,
            "Potwierdź usunięcie",
            f"Czy na pewno chcesz usunąć folder „{folder.name}”?\n\n"
            "Zostaną usunięte również wszystkie podfoldery i pliki PDF, które się w nim znajdują.\n"
            "Tej operacji nie można cofnąć.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            # Zamknij podgląd porównania przed usunięciem plików z folderu.
            if self.engine:
                self.engine.close()
                self.engine = None
                self.page_number = 0
                self.file1_label.setText("Wersja 1  ·  nie wybrano")
                self.file2_label.setText("Wersja 2  ·  nie wybrano")
                self.status_label.setText("Wybierz dwa pliki PDF z panelu po lewej stronie")
                self.preview_stack.setCurrentWidget(self.empty_state)
                self.page_label.setText("Strona — / —")
                self.page_badge.setText("STRONA  —")
                self.update_navigation_buttons(False)

            shutil.rmtree(folder)
            self.statusBar().showMessage(f"Usunięto folder: {folder.name}", 5000)
        except Exception as error:
            QMessageBox.critical(
                self, "Błąd usuwania folderu",
                f"Nie udało się usunąć folderu:\n{error}"
            )

    def add_pdfs(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Dodaj dokumenty PDF", "", "Pliki PDF (*.pdf)"
        )
        if not files:
            return

        destination = self.get_selected_folder()
        added = 0

        for file in files:
            source = Path(file)
            target = destination / source.name
            counter = 2

            while target.exists():
                target = destination / f"{source.stem} ({counter}){source.suffix}"
                counter += 1

            try:
                shutil.copy2(source, target)
                added += 1
            except Exception as error:
                QMessageBox.warning(
                    self, "Błąd kopiowania",
                    f"Nie udało się skopiować {source.name}:\n{error}"
                )

        self.tree.expand(self.model.index(str(destination)))
        self.statusBar().showMessage(f"Dodano dokumentów: {added}", 5000)

    def compare_selected(self):
        indexes = self.tree.selectionModel().selectedRows(0)
        paths = []

        for index in indexes:
            path = Path(self.model.filePath(index))
            if path.is_file() and path.suffix.lower() == ".pdf":
                paths.append(path)

        if len(paths) != 2:
            QMessageBox.warning(
                self, "Wybór dokumentów",
                "Zaznacz dokładnie dwa pliki PDF."
            )
            return

        try:
            if self.engine:
                self.engine.close()

            self.engine = PDFCompareEngine(str(paths[0]), str(paths[1]))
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
            QMessageBox.critical(self, "Błąd porównania", str(error))
            self.update_navigation_buttons(False)

    def update_comparison(self):
        if not self.engine:
            return

        try:
            image = self.engine.compare_page(self.page_number)
            self.viewer.show_image(image)
            total = self.engine.page_count
            current = self.page_number + 1
            self.page_label.setText(f"Strona {current} / {total}")
            self.page_badge.setText(f"STRONA  {current} / {total}")
            self.update_navigation_buttons(True)
        except Exception as error:
            QMessageBox.critical(self, "Błąd wyświetlania strony", str(error))

    def update_navigation_buttons(self, enabled):
        self.btn_prev.setEnabled(
            enabled and self.page_number > 0
        )
        self.btn_next.setEnabled(
            enabled and self.engine is not None and
            self.page_number < self.engine.page_count - 1
        )
        self.btn_zoom_in.setEnabled(enabled)
        self.btn_zoom_out.setEnabled(enabled)
        self.btn_fit.setEnabled(enabled)

    def previous_page(self):
        if self.engine and self.page_number > 0:
            self.page_number -= 1
            self.update_comparison()

    def next_page(self):
        if self.engine and self.page_number < self.engine.page_count - 1:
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
