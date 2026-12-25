"""Digonto Preview - a fast, light picture viewer (the image viewer of Digonto OS). PySide6 only.

Open a picture and look through the whole folder: next / previous, zoom, fit, rotate, flip, slideshow,
full screen, file information, copy, print, move to the bin. Animated GIF / WebP play. Nothing runs in the
background and nothing goes online."""
try:
    from digonto_i18n import tr as _t
except ImportError:  # pragma: no cover
    def _t(s):
        return s

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import QFile, QFileInfo, QMimeData, QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (QAction, QColor, QImageReader, QKeySequence, QMovie, QPainter, QPixmap, QTransform)
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

import digonto_ui as ui

APP_NAME = "Digonto Preview"
SLUG = "digonto-preview"
VERSION = "1.0.19"
EXTS = {".png", ".jpg", ".jpeg", ".jpe", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg", ".svgz", ".ico", ".icns",
        ".tga", ".wbmp", ".pbm", ".pgm", ".ppm", ".xbm", ".xpm", ".jfif"}
BG = QColor("#120C28")


def is_picture(path):
    return os.path.splitext(path)[1].lower() in EXTS


def nice_size(n):
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024


class Canvas(QWidget):
    """draws the picture: fit to the window or a fixed zoom, drag to move, wheel to zoom"""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.img = None             # QImage (the frame on screen)
        self.zoom = 1.0
        self.fit = True
        self.off = QPointF(0, 0)    # pan offset from the centre
        self.rot = 0
        self.flip_h = False
        self.flip_v = False
        self._drag = None
        self.message = ""
        self.setMouseTracking(False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._checker = self._make_checker()

    @staticmethod
    def _make_checker():
        pm = QPixmap(16, 16)
        pm.fill(QColor("#2A2440"))
        p = QPainter(pm)
        p.fillRect(0, 0, 8, 8, QColor("#342D4E"))
        p.fillRect(8, 8, 8, 8, QColor("#342D4E"))
        p.end()
        return pm

    def transformed(self):
        if self.img is None:
            return None
        t = QTransform()
        if self.rot:
            t.rotate(self.rot)
        if self.flip_h or self.flip_v:
            t.scale(-1 if self.flip_h else 1, -1 if self.flip_v else 1)
        if t.isIdentity():
            return self.img
        return self.img.transformed(t, Qt.SmoothTransformation)

    def set_image(self, img, keep_view=False):
        self.img = img
        self.message = ""
        self._cache = None
        if not keep_view:
            self.rot, self.flip_h, self.flip_v = 0, False, False
            self.fit = True
            self.off = QPointF(0, 0)
        self.update()

    def shown(self):
        if getattr(self, "_cache", None) is None:
            self._cache = self.transformed()
        return self._cache

    def fit_scale(self):
        im = self.shown()
        if im is None or im.width() == 0 or im.height() == 0:
            return 1.0
        s = min((self.width() - 24) / im.width(), (self.height() - 24) / im.height())
        return min(s, 1.0) if im.width() > 64 or im.height() > 64 else min(s, 8.0)

    def scale(self):
        return self.fit_scale() if self.fit else self.zoom

    def set_zoom(self, z, anchor=None):
        z = max(0.02, min(z, 40.0))
        old = self.scale()
        if anchor is not None and old:
            c = QPointF(self.width() / 2, self.height() / 2) + self.off
            self.off += (anchor - c) * (1 - z / old)
        self.fit = False
        self.zoom = z
        self.update()
        self.win.update_status()

    def zoom_by(self, f, anchor=None):
        self.set_zoom(self.scale() * f, anchor)

    def fit_window(self):
        self.fit = True
        self.off = QPointF(0, 0)
        self.update()
        self.win.update_status()

    def actual_size(self):
        self.off = QPointF(0, 0)
        self.set_zoom(1.0)

    def changed_geometry(self):
        self._cache = None
        self.update()
        self.win.update_status()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), BG)
        im = self.shown()
        if im is None:
            p.setPen(QColor("#BBA6CF"))
            p.drawText(self.rect(), Qt.AlignCenter, self.message or "Open a picture (Ctrl+O) or drop one here")
            return
        s = self.scale()
        w, h = im.width() * s, im.height() * s
        c = QPointF(self.width() / 2, self.height() / 2) + self.off
        r = QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
        if im.hasAlphaChannel():
            p.fillRect(r, self._checker)
        p.setRenderHint(QPainter.SmoothPixmapTransform, s < 4)
        p.drawImage(r, im)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.win.update_status()

    def wheelEvent(self, e):
        d = e.angleDelta().y()
        if not d:
            return
        if e.modifiers() & Qt.ControlModifier or self.win.wheel_zooms:
            self.zoom_by(1.15 if d > 0 else 1 / 1.15, e.position())
        else:
            self.win.step(-1 if d > 0 else 1)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.shown() is not None:
            self._drag = (e.position(), QPointF(self.off))
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            start, off = self._drag
            self.off = off + (e.position() - start)
            self.update()

    def mouseReleaseEvent(self, e):
        self._drag = None
        self.setCursor(Qt.ArrowCursor)

    def mouseDoubleClickEvent(self, e):
        self.win.toggle_full()


class Main(QMainWindow):
    def __init__(self, path=None):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.icon = ui.app_icon(HERE, SLUG)
        self.setWindowIcon(self.icon)
        self.setAcceptDrops(True)
        self.files = []
        self.idx = -1
        self.path = None
        self.movie = None
        self.wheel_zooms = True
        self.slide = QTimer(self, interval=3000, timeout=lambda: self.step(1, wrap=True))
        self.canvas = Canvas(self)
        self.build_menu()

        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        bar = self.build_bar()
        self.rail = ui.Rail([("open", "open", "Open a picture (Ctrl+O)", self.open_dialog), None, bar],
                            [("settings", "settings", "Settings and help", self.settings_menu)])
        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self.rail)
        h.addWidget(self.canvas, 1)
        v.addLayout(h, 1)
        self.status = QLabel("")
        self.status.setStyleSheet("color:#C9B6DA; padding:5px 12px; font-size:12px;")
        v.addWidget(self.status)
        hd = ui.make_header(APP_NAME, "Look at pictures", self.icon, self.about)
        ui.wrap_with_header(self, hd, body)
        ui.fit_window(self, 1100, 760)
        self.setMinimumSize(420, 320)
        if path:
            self.open_path(path)
        self.update_status()

    # ------------------------------------------------------------------ tool bar
    def build_bar(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        dgf = getattr(ui, "_dg_frame", None)

        def b(glyph, tip, fn, checkable=False):
            x = QPushButton()
            if dgf is not None:
                x.setIcon(dgf.stroke_icon(glyph, 18, "#F3EAF7", 1.8))
            x.setIconSize(QSize(18, 18))
            x.setToolTip(tip)
            x.setFixedSize(36, 32)
            x.setStyleSheet("padding:0;")
            x.setCheckable(checkable)
            x.setFocusPolicy(Qt.NoFocus)
            x.clicked.connect(fn)
            h.addWidget(x)
            return x
        b("M15 5l-7 7 7 7", "Previous picture (Left)", lambda: self.step(-1))
        b("M9 5l7 7-7 7", "Next picture (Right)", lambda: self.step(1))
        h.addSpacing(8)
        b("M5 12h14", "Zoom out (-)", lambda: self.canvas.zoom_by(1 / 1.25))
        self.zoom_lbl = QLabel(_t("Fit"))
        self.zoom_lbl.setFixedWidth(52)
        self.zoom_lbl.setAlignment(Qt.AlignCenter)
        self.zoom_lbl.setStyleSheet("color:#C9B6DA; font-size:13px;")
        h.addWidget(self.zoom_lbl)
        b("M12 5v14M5 12h14", "Zoom in (+)", lambda: self.canvas.zoom_by(1.25))
        b("M4 8V4h4M20 8V4h-4M4 16v4h4M20 16v4h-4", "Fit to the window (F)", self.canvas.fit_window)
        b("M7 7h10v10H7z", "Real size 100 % (1)", self.canvas.actual_size)
        h.addSpacing(8)
        b("M4 12a8 8 0 1 0 2.3-5.7M4 4v4h4", "Turn left (Ctrl+L)", lambda: self.rotate(-90))
        b("M20 12a8 8 0 1 1-2.3-5.7M20 4v4h-4", "Turn right (Ctrl+R)", lambda: self.rotate(90))
        b("M12 3v18M8 7l-5 5 5 5M16 7l5 5-5 5", "Mirror (H)", lambda: self.flip(True))
        h.addSpacing(8)
        self.b_slide = b("M7 5l12 7-12 7z", "Slideshow (F5)", self.toggle_slideshow, True)
        b("M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", "Full screen (F11)", self.toggle_full)
        b("M12 8h.01M11 12h1v5h1M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "File information (I)", self.info)
        return w

    # ------------------------------------------------------------------ menus
    def build_menu(self):
        mb = self.menuBar()

        def act(menu, text, fn, key=None):
            a = QAction(text, self)
            if key:
                a.setShortcuts([QKeySequence(k) for k in (key if isinstance(key, (list, tuple)) else [key])])
            a.triggered.connect(lambda _=False: fn())
            menu.addAction(a)
            self.addAction(a)
            return a
        fm = mb.addMenu(_t("File"))
        act(fm, "Open ...", self.open_dialog, "Ctrl+O")
        act(fm, "Open with another program ...", self.open_with)
        act(fm, "Show in the folder", self.show_in_folder)
        fm.addSeparator()
        act(fm, "Save a copy as ...", self.save_copy, "Ctrl+Shift+S")
        act(fm, "Print ...", self.print_it, "Ctrl+P")
        fm.addSeparator()
        act(fm, "Move to the bin", self.trash, "Delete")
        fm.addSeparator()
        act(fm, "Close", self.close, "Ctrl+W")
        em = mb.addMenu(_t("Edit"))
        act(em, "Copy the picture", self.copy_image, "Ctrl+C")
        act(em, "Copy the file path", lambda: QApplication.clipboard().setText(self.path or ""), "Ctrl+Shift+C")
        em.addSeparator()
        act(em, "Turn left", lambda: self.rotate(-90), "Ctrl+L")
        act(em, "Turn right", lambda: self.rotate(90), ["Ctrl+R", "R"])
        act(em, "Mirror", lambda: self.flip(True), "H")
        act(em, "Flip upside down", lambda: self.flip(False), "V")
        vm = mb.addMenu(_t("View"))
        act(vm, "Previous picture", lambda: self.step(-1), ["Left", "PgUp", "Backspace"])
        act(vm, "Next picture", lambda: self.step(1), ["Right", "PgDown", "Space"])
        act(vm, "First picture", lambda: self.go(0), "Home")
        act(vm, "Last picture", lambda: self.go(len(self.files) - 1), "End")
        vm.addSeparator()
        act(vm, "Zoom in", lambda: self.canvas.zoom_by(1.25), ["+", "=", "Ctrl++", "Ctrl+="])
        act(vm, "Zoom out", lambda: self.canvas.zoom_by(1 / 1.25), ["-", "Ctrl+-"])
        act(vm, "Fit to the window", self.canvas.fit_window, ["F", "Ctrl+0"])
        act(vm, "Real size (100 %)", self.canvas.actual_size, "1")
        a = QAction(_t("Mouse wheel zooms (off: wheel goes to the next picture)"), self, checkable=True, checked=True)
        a.toggled.connect(lambda on: setattr(self, "wheel_zooms", on))
        vm.addAction(a)
        vm.addSeparator()
        act(vm, "Slideshow", self.toggle_slideshow, "F5")
        act(vm, "Full screen", self.toggle_full, "F11")
        act(vm, "File information", self.info, "I")
        esc = QAction(self)
        esc.setShortcut(QKeySequence("Escape"))
        esc.triggered.connect(self.leave_full)
        self.addAction(esc)
        ui.install_help_menu(self, APP_NAME, self.about)

    def settings_menu(self):
        m = QMenu(self)
        for a in self.menuBar().actions():
            if a.menu():
                m.addMenu(a.menu())
        b = self.rail.button("settings")
        m.exec(b.mapToGlobal(b.rect().bottomLeft()))

    # ------------------------------------------------------------------ files
    def open_dialog(self):
        start = os.path.dirname(self.path) if self.path else os.path.expanduser("~/Pictures")
        if not os.path.isdir(start):
            start = os.path.expanduser("~")
        pats = " ".join("*" + e for e in sorted(EXTS))
        p, _ = QFileDialog.getOpenFileName(self, _t("Open a picture"), start, f"Pictures ({pats});;All files (*)")
        if p:
            self.open_path(p)

    def open_path(self, path):
        path = os.path.abspath(path)
        if os.path.isdir(path):
            self.scan(path)
            if self.files:
                self.go(0)
            else:
                self.canvas.message = "No pictures in this folder"
                self.canvas.set_image(None)
            return
        self.scan(os.path.dirname(path))
        if path not in self.files:
            self.files.append(path)
        self.go(self.files.index(path))
        ui.add_recent(SLUG, path)

    def scan(self, folder):
        try:
            names = os.listdir(folder)
        except OSError:
            names = []
        files = [os.path.join(folder, n) for n in names if is_picture(n) and not n.startswith(".")]
        files.sort(key=lambda s: os.path.basename(s).lower())
        self.files = files

    def go(self, i):
        if not self.files:
            return
        i = max(0, min(i, len(self.files) - 1))
        self.idx = i
        self.load(self.files[i])

    def step(self, d, wrap=False):
        if not self.files:
            return
        i = self.idx + d
        if wrap:
            i %= len(self.files)
        if 0 <= i < len(self.files):
            self.go(i)

    def load(self, path):
        self.path = path
        if self.movie is not None:
            self.movie.stop()
            self.movie.deleteLater()
            self.movie = None
        reader = QImageReader(path)
        reader.setAutoTransform(True)                    # photos from phones: the right way up (EXIF)
        if reader.supportsAnimation() and reader.imageCount() > 1:
            self.movie = QMovie(path)
            self.movie.frameChanged.connect(lambda _=0: self.canvas.set_image(self.movie.currentImage(), keep_view=True))
            self.movie.start()
            img = self.movie.currentImage()
        else:
            img = reader.read()
        if img is None or img.isNull():
            self.canvas.message = f"This picture can't be shown:\n{os.path.basename(path)}\n{reader.errorString()}"
            self.canvas.set_image(None)
        else:
            self.canvas.set_image(img)
        self.update_status()

    def update_status(self):
        name = os.path.basename(self.path) if self.path else ""
        fr = getattr(self, "_dg_frame", None)
        if fr is not None:
            fr.set_subtitle(name)
        self.setWindowTitle(f"{name} - {APP_NAME}" if name else APP_NAME)
        if not hasattr(self, "zoom_lbl"):
            return
        im = self.canvas.shown() if self.canvas.img is not None else None
        self.zoom_lbl.setText(_t("Fit") if self.canvas.fit and im is None else f"{round(self.canvas.scale() * 100)} %")
        if im is None or not self.path:
            self.status.setText("")
            return
        try:
            size = nice_size(os.path.getsize(self.path))
        except OSError:
            size = ""
        pos = f"{self.idx + 1} / {len(self.files)}" if self.files else ""
        self.status.setText(f"{pos}    {im.width()} × {im.height()}    {size}    {name}")

    # ------------------------------------------------------------------ tools
    def rotate(self, deg):
        c = self.canvas
        c.rot = (c.rot + deg) % 360
        c.changed_geometry()

    def flip(self, horizontal):
        c = self.canvas
        if c.rot % 180 and horizontal or not c.rot % 180 and not horizontal:
            c.flip_v = not c.flip_v
        else:
            c.flip_h = not c.flip_h
        c.changed_geometry()

    def toggle_slideshow(self):
        if self.slide.isActive():
            self.slide.stop()
        elif self.files:
            self.slide.start()
        self.b_slide.setChecked(self.slide.isActive())

    def toggle_full(self):
        if self.isFullScreen():
            self.leave_full()
        else:
            self._was_max = self.isMaximized()
            self.showFullScreen()

    def leave_full(self):
        if self.slide.isActive():
            self.toggle_slideshow()
        if self.isFullScreen():
            self.showMaximized() if getattr(self, "_was_max", False) else self.showNormal()

    def info(self):
        if not self.path:
            return
        fi = QFileInfo(self.path)
        im = self.canvas.img
        reader = QImageReader(self.path)
        rows = [("Name", fi.fileName()), ("Folder", fi.absolutePath()), ("Size", nice_size(fi.size())),
                ("Picture", f"{im.width()} × {im.height()} pixels" if im is not None else "-"),
                ("Type", bytes(reader.format()).decode().upper() or fi.suffix().upper()),
                ("Changed", fi.lastModified().toString("dd.MM.yyyy HH:mm"))]
        for key in ("DateTime", "Model", "Make"):
            t = reader.text(key)
            if t:
                rows.append((key, t))
        html = "<table cellspacing=6>" + "".join(f"<tr><td style='color:#BBA6CF'>{k}</td><td>{v}</td></tr>"
                                                  for k, v in rows) + "</table>"
        QMessageBox.information(self, _t("File information"), html)

    def copy_image(self):
        im = self.canvas.shown()
        if im is None:
            return
        md = QMimeData()
        md.setImageData(im)
        if self.path:
            md.setUrls([QUrl.fromLocalFile(self.path)])
        QApplication.clipboard().setMimeData(md)

    def save_copy(self):
        im = self.canvas.shown()
        if im is None:
            return
        base = os.path.splitext(self.path or "picture")[0] + " copy.png"
        p, _ = QFileDialog.getSaveFileName(self, _t("Save a copy as"), base, "PNG (*.png);;JPEG (*.jpg *.jpeg);;WebP (*.webp)")
        if p:
            if not os.path.splitext(p)[1]:
                p += ".png"
            if not im.save(p, quality=95):
                QMessageBox.warning(self, APP_NAME, "The picture could not be saved there.")

    def print_it(self):
        im = self.canvas.shown()
        if im is None:
            return

        def render(i, painter, page_rect):
            r = QRectF(page_rect)
            s = min(r.width() / im.width(), r.height() / im.height())
            w, h = im.width() * s, im.height() * s
            painter.drawImage(QRectF(r.x() + (r.width() - w) / 2, r.y() + (r.height() - h) / 2, w, h), im)
        ui.print_pages(self, 1, render, APP_NAME)

    def open_with(self):
        if self.path:
            ui.open_external(self.path)

    def show_in_folder(self):
        if self.path:
            ui.open_external(os.path.dirname(self.path))

    def trash(self):
        if not self.path:
            return
        name = os.path.basename(self.path)
        if QMessageBox.question(self, APP_NAME, f"Move “{name}” to the bin?") != QMessageBox.Yes:
            return
        if not QFile.moveToTrash(self.path):
            QMessageBox.warning(self, APP_NAME, "This file could not be moved to the bin.")
            return
        i = self.idx
        self.files.pop(i)
        if self.files:
            self.go(min(i, len(self.files) - 1))
        else:
            self.path, self.idx = None, -1
            self.canvas.set_image(None)
            self.update_status()

    def about(self):
        QMessageBox.about(self, f"About {APP_NAME}",
                          f"<h3>{APP_NAME} {VERSION}</h3><p>A fast, light picture viewer: PNG, JPEG, GIF, WebP, SVG, "
                          "TIFF, BMP, ICO and more. Look through a whole folder, zoom, turn, mirror, slideshow and full "
                          "screen.</p><p>Part of the Digonto family of programs. Nothing goes online.</p>")

    # ------------------------------------------------------------------ drop
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            if u.isLocalFile():
                self.open_path(u.toLocalFile())
                break


def main():
    if "--version" in sys.argv:
        print(VERSION)
        return
    ui.mac_app_name(APP_NAME)
    app = QApplication(sys.argv)
    if ui.forward_to_running(SLUG, sys.argv[1:]):
        os._exit(0)
    ui.setup_app(app, APP_NAME, SLUG, ui.app_icon(HERE, SLUG))
    path = next((a for a in sys.argv[1:] if os.path.exists(a)), None)
    w = Main(path)
    w.show()
    _extra = []

    def _new_window(p):
        if p:                                   # a picture from the desktop: show it in the open window
            w.open_path(p)
            w.raise_()
            w.activateWindow()
            return w
        x = Main(p)
        x.show()
        _extra.append(x)
        return x
    ui.serve_single(SLUG, w, _new_window)
    rc = app.exec()
    os._exit(rc)


if __name__ == "__main__":
    main()
