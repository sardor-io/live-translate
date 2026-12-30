"""Ikonkalar: Material Icons (Apache 2.0). Tizim mavzusiga bog'liq emas, rangi palitradan."""
from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon, QImage, QPalette, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel

YOLLAR = {
    "ochirish": "M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z",
    "tayyor": "M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z",
    "yoqish": "M13 3h-2v10h2V3zm4.83 2.17l-1.42 1.42C17.99 7.86 19 9.81 19 12c0 3.87-3.13 7-7 7s-7-3.13-7-7c0-2.19 1.01-4.14 2.58-5.42L6.17 5.17C4.23 6.82 3 9.26 3 12c0 4.97 4.03 9 9 9s9-4.03 9-9c0-2.74-1.23-5.18-3.17-6.83z",
    "chaqmoq": "M7 2v11h3v9l7-12h-4l4-8z",
}


def surat(nom, rang=None, px=20, shaffof=1.0):
    rang = rang or QApplication.palette().color(QPalette.ColorRole.WindowText).name()
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{px * 3}' height='{px * 3}' viewBox='0 0 24 24'>"
           f"<path fill='{rang}' fill-opacity='{shaffof}' d='{YOLLAR[nom]}'/></svg>")
    p = QPixmap.fromImage(QImage.fromData(svg.encode(), "SVG"))
    p.setDevicePixelRatio(3)
    return p


def ikon(nom, rang=None):
    i = QIcon(surat(nom, rang))
    i.addPixmap(surat(nom, rang, shaffof=0.3), QIcon.Mode.Disabled)
    return i


def yorliq(nom, izoh="", rang=None, px=20):
    q = QLabel()
    q.setPixmap(surat(nom, rang, px))
    q.setFixedSize(QSize(px + 2, px + 2))
    q.setToolTip(izoh)
    q.setAccessibleName(izoh)
    return q
