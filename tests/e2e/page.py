"""Sinov sahifasi. Buyruqlar stdin orqali: scroll N | full | video 0/1 | quit"""
import sys
from PyQt6.QtCore import QSocketNotifier, QRect, QTimer, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter
from PyQt6.QtWidgets import QApplication, QWidget

class Page(QWidget):
    y0, video, n, ust, izoh = 0, False, 0, -1, False
    def paintEvent(self, e):
        p = QPainter(self); p.fillRect(self.rect(), QColor("white")); p.translate(0, -self.y0)
        def t(x, y, w, h, s, px, c="#202124", bold=False):
            f = QFont("Noto Sans"); f.setPixelSize(px); f.setBold(bold); p.setFont(f); p.setPen(QColor(c))
            p.drawText(QRect(x, y, w, h), int(Qt.TextFlag.TextWordWrap), s)
        t(420, 60, 1200, 60, "How to learn a new language faster", 36, bold=True)
        for i, s in enumerate(["Settings", "Downloads", "Privacy and security", "Search history"]):
            if i == self.ust: p.fillRect(50, 156 + i * 34, 300, 32, QColor("#1d6fd0"))
            t(60, 160 + i * 34, 300, 30, s, 14, "white" if i == self.ust else "#202124")
        t(420, 150, 900, 200, "Learning a new language takes time, but small daily habits make a big difference. Read short articles every morning, write down unknown words and review them before you go to sleep. After a few months you will notice that reading becomes much easier.", 16)
        t(420, 290, 900, 100, "Погода сегодня хорошая, поэтому мы решили пойти в парк и погулять вместе с друзьями до самого вечера.", 16)
        t(420, 370, 900, 100, "O‘zbekiston Markaziy Osiyoda joylashgan davlat bo‘lib, uning poytaxti Toshkent shahridir. Bu yerda yozda havo juda issiq bo‘ladi, qishda esa sovuq va qorli kunlar ham uchraydi.", 16)
        p.fillRect(420, 470, 900, 120, QColor("#1e293b"))
        t(450, 495, 840, 90, "Save your progress before closing the window. Unsaved changes will be lost and cannot be recovered later.", 18, "#f1f5f9")
        g = QLinearGradient(420, 640, 1320, 640)
        for i in range(13): g.setColorAt(i / 12, QColor("#c2410c" if i % 2 else "#1d4ed8"))
        p.fillRect(420, 640, 900, 120, g)
        t(450, 680, 840, 50, "Beautiful sunset over the mountains", 24, "white", True)
        for i in range(12):
            t(420, 1100 + i * 70, 900, 40, f"Chapter {i + 1}: another useful paragraph about reading books", 16)
        p.resetTransform()
        if self.izoh:
            p.fillRect(300, 170, 330, 70, QColor("#fff3c4")); t(312, 180, 310, 50, "Click here to change your account options", 15)
        if self.video:
            p.fillRect(1400, 200, 460, 400, QColor.fromHsv(self.n * 37 % 360, 200, 200))
        p.fillRect(0, 1036, 1920, 44, QColor("#2a2e32"))
        f = QFont("Noto Sans"); f.setPixelSize(16); p.setFont(f); p.setPen(QColor("white")); p.drawText(1600, 1064, "▲ ◆ ≡ 87% || EN  20:45")

a = QApplication([]); w = Page(); w.setWindowFlags(Qt.WindowType.FramelessWindowHint); w.resize(1920, 1080); w.show()
tm = QTimer(); tm.timeout.connect(lambda: (setattr(w, "n", w.n + 1), w.video and w.update())); tm.start(100)
def cmd():
    c = sys.stdin.readline().split()
    if not c or c[0] == "quit": a.quit()
    elif c[0] == "scroll": w.y0 = int(c[1]); w.update()
    elif c[0] == "ust": w.ust = int(c[1]); w.update()
    elif c[0] == "izoh": w.izoh = c[1] == "1"; w.update()
    elif c[0] == "full": w.showFullScreen()
    elif c[0] == "video": w.video = c[1] == "1"; w.update()
n = QSocketNotifier(0, QSocketNotifier.Type.Read); n.activated.connect(cmd); a.exec()
