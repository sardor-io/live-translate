"""Ikonkalar: Material Icons (Apache 2.0). Tizim mavzusiga bog'liq emas, rangi palitradan."""
from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon, QImage, QPalette, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel

YOLLAR = {
    "pastga": "M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z",
    "tarjima": "M12.87 15.07l-2.54-2.51.03-.03c1.74-1.94 2.98-4.17 3.71-6.53H17V4h-7V2H8v2H1v1.99h11.17C11.5 7.92 10.44 9.75 9 11.35 8.07 10.32 7.3 9.19 6.69 8h-2c.73 1.63 1.73 3.17 2.98 4.56l-5.09 5.02L4 19l5-5 3.11 3.11.76-2.04zM18.5 10h-2L12 22h2l1.12-3h4.75L21 22h2l-4.5-12zm-2.62 7l1.62-4.33L19.12 17h-3.24z",
    "matn": "M5 4v3h5.5v12h3V7H19V4z",
    "almashtirish": "M6.99 11L3 15l3.99 4v-3H14v-2H6.99v-3zM21 9l-3.99-4v3H10v2h7.01v3L21 9z",
    "nusxa": "M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z",
    "joylash": "M19 2h-4.18C14.4.84 13.3 0 12 0c-1.3 0-2.4.84-2.82 2H5c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-7 0c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zm7 18H5V4h2v3h10V4h2v16z",
    "yopish": "M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z",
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
