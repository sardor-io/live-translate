"""Render a synthetic 1920x1080 page (English, Russian, Uzbek, panel junk) for OCR tests."""
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRect, Qt

app = QGuiApplication([])
im = QImage(1920, 1080, QImage.Format.Format_RGB32)
im.fill(QColor("white"))
p = QPainter(im)

def text(x, y, w, h, s, px, color="#202124", bold=False):
    f = QFont("Noto Sans"); f.setPixelSize(px); f.setBold(bold)
    p.setFont(f); p.setPen(QColor(color))
    p.drawText(QRect(x, y, w, h), int(Qt.TextFlag.TextWordWrap), s)

text(120, 60, 1200, 60, "How to learn a new language faster", 40, bold=True)
text(120, 150, 1100, 200, "Learning a new language takes time, but small daily habits make a big "
     "difference. Read short articles every morning, write down unknown words and "
     "review them before you go to sleep. After a few months you will notice that "
     "reading becomes much easier.", 20)
text(120, 340, 1100, 100, "Погода сегодня хорошая, поэтому мы решили пойти в парк и погулять "
     "вместе с друзьями до самого вечера.", 20)
text(120, 460, 1100, 160, "O‘zbekiston Markaziy Osiyoda joylashgan davlat bo‘lib, uning poytaxti "
     "Toshkent shahridir. Bu yerda yozda havo juda issiq bo‘ladi, qishda esa sovuq va "
     "qorli kunlar ham uchraydi.", 20)
p.fillRect(120, 640, 1100, 160, QColor("#1e293b"))
text(150, 665, 1040, 120, "Save your progress before closing the window. Unsaved changes will be "
     "lost and cannot be recovered later.", 22, "#f1f5f9")
text(120, 830, 400, 40, "Settings", 20)
# panel with icon-like junk
p.fillRect(0, 1036, 1920, 44, QColor("#2a2e32"))
for i, c in enumerate(["#3daee9", "#f67400", "#27ae60", "#da4453", "#9b59b6"]):
    p.setBrush(QColor(c)); p.setPen(QColor("white"))
    p.drawEllipse(12 + i * 48, 1042, 32, 32); p.drawLine(18 + i*48, 1050, 36 + i*48, 1066)
    p.drawRect(22 + i * 48, 1050, 10, 14)
text(1560, 1044, 330, 30, "▲ ◆ ≡ 87% || EN  20:45", 18, "white")
p.end()
im.save(sys.argv[1])
