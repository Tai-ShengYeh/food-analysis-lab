"""Render an Orange workflow (.ows) canvas to a 1400 px wide PNG, like orange/img/OR*.png.

Usage:  python scripts/render_orange_flow.py orange/OR12_pca_oils.ows orange/img/OR12_pca_oils.png
Needs Orange3 (and Orange-Spectroscopy for Spectra widgets). Does not run the widgets.
"""
import sys
from AnyQt.QtWidgets import QApplication
from AnyQt.QtGui import QImage, QPainter, QColor, QFont, QFontDatabase
from AnyQt.QtCore import QRectF, Qt

app = QApplication.instance() or QApplication(sys.argv[:1])
from orangecanvas.registry import WidgetRegistry
from orangewidget.workflow.discovery import WidgetDiscovery
from Orange.canvas.config import Config
from orangecanvas.scheme import readwrite, Scheme
from orangecanvas.canvas.scene import CanvasScene

src, dst = sys.argv[1], sys.argv[2]
QFontDatabase.addApplicationFont("C:/Windows/Fonts/msjh.ttc")
app.setFont(QFont("Microsoft JhengHei", 9))
reg = WidgetRegistry()
WidgetDiscovery(reg).run(Config.widgets_entry_points())
sch = Scheme()
with open(src, "rb") as fh:
    readwrite.scheme_load(sch, fh, registry=reg)
scene = CanvasScene()
scene.set_registry(reg)
scene.set_scheme(sch)
app.processEvents()
scene.clearSelection()
rect = scene.itemsBoundingRect().adjusted(-20, -20, 20, 20)
width = 1400
img = QImage(width, int(rect.height() * width / rect.width()), QImage.Format_ARGB32)
img.fill(QColor("white"))
p = QPainter(img)
p.setRenderHint(QPainter.Antialiasing)
p.setRenderHint(QPainter.TextAntialiasing)
scene.render(p, QRectF(img.rect()), rect, Qt.KeepAspectRatio)
p.end()
img.save(dst)
print(f"wrote {dst}: {img.width()}x{img.height()}; {len(sch.nodes)} widgets, {len(sch.links)} links, {len(sch.annotations)} notes")
