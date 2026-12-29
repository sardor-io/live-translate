"""Ikonkalar matnga qo'shilmasin, ustiga yozilmasin; qora oynadagi matn to'liq o'qilsin (offscreen)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import numpy as np
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PyQt6.QtWidgets import QApplication
from tarjimon import belgi, joylash, ocr
app = QApplication([])
BAND = ["Mouse settings", "Keyboard", "Multimedia", "Game Controller", "Sound", "Printers", "Accessibility", "Notifications"]
def massiv(im):
    return np.frombuffer(im.bits().asarray(im.sizeInBytes()), np.uint8).reshape(im.height(), im.width(), 4)[:, :, 2::-1].copy()
def rasm(fon, matn):
    im = QImage(1920, 1080, QImage.Format.Format_RGB32); im.fill(QColor("black")); p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillRect(500, 200, 900, 640, QColor(fon)); q = []
    for i, s in enumerate(BAND):
        y = 220 + i * 40; q.append((510, y, 532, y + 22)); r = QRect(511, y + 1, 20, 20)
        if i % 2:       # bir rangli doira ("@" bo'lib o'qiladigan)
            p.setPen(QPen(QColor(matn), 2)); p.setBrush(QColor(fon)); p.drawEllipse(r); p.drawEllipse(r.adjusted(6, 6, -6, -6))
        else:           # rangli ikonka
            p.fillRect(r, QColor("#e91e63")); p.fillRect(r.adjusted(4, 4, -4, -8), QColor("#00bcd4")); p.fillRect(r.adjusted(4, 14, -8, -2), QColor("#ffeb3b"))
        f = QFont("Noto Sans"); f.setPixelSize(13); p.setFont(f); p.setPen(QColor(matn)); p.drawText(538, y + 16, s)
    p.end(); return im, q
class T(unittest.TestCase):
    def tekshir(self, fon, matn):
        im, ikonka = rasm(fon, matn); a = massiv(im); bl = ocr.oqi(a, "eng+rus")
        self.assertEqual(sorted(b.matn.lower() for b in bl), sorted(s.lower() for s in BAND))
        joylash.tayyorla(bl)
        for b in bl:
            self.assertAlmostEqual(b.px, 13, delta=1, msg=b.matn); self.assertFalse(b.qalin, b.matn); b.tarjima = "Uzunroq tarjima matni"
        p = QPainter(im); joylash.chiz(p, bl, 1.0); p.end(); y = massiv(im)
        for x1, y1, x2, y2 in ikonka:
            self.assertTrue((y[y1:y2, x1:x2] == a[y1:y2, x1:x2]).all(), "ikonka ustiga yozildi")
    def test_qora(self): self.tekshir("#1b1e20", "#fcfcfc")
    def test_oq(self): self.tekshir("#ffffff", "#232629")
    def test_harf_belgi_emas(self):
        """Yirik sarlavha harflari ikonka deb yashirilmaydi."""
        im = QImage(1200, 300, QImage.Format.Format_RGB32); im.fill(QColor("white")); p = QPainter(im); p.setPen(QColor("black"))
        for i, (s, px) in enumerate((("Quick guide: A new way to Jump", 44), ("I am Quite Good at Javascript", 28))):
            f = QFont("Noto Sans"); f.setPixelSize(px); f.setBold(not i); p.setFont(f); p.drawText(40, 80 + i * 100, s)
        p.end(); self.assertEqual(belgi.topish(massiv(im)), [])
    def test_oddiy_matn(self):
        """Oddiy matnning hech bir so'zi yashirilmaydi: har xil shrift, o'lcham va rang."""
        for oila in ("Noto Sans", "Liberation Sans", "DejaVu Serif", "Ubuntu"):
            for matn, fon in (("#202124", "#ffffff"), ("#f1f5f9", "#1e293b"), ("#ffffff", "#1a56db")):
                im = QImage(4500, 620, QImage.Format.Format_RGB32); im.fill(QColor(fon)); p = QPainter(im); p.scale(3, 1); p.setPen(QColor(matn)); y = 10
                for px in (11, 13, 14, 16, 18, 24, 36, 44):
                    for q in (False, True):
                        f = QFont(oila); f.setPixelSize(px); f.setBold(q); p.setFont(f); y += int(px * 1.55)
                        p.drawText(20, y, "How to learn a new language: small daily habits go on, so you say a joy is big")
                p.end(); a = massiv(im).astype(float)
                self.assertEqual(belgi.topish(a.reshape(620, 1500, 3, 3).mean(2).astype(np.uint8)), [], f"{oila} {fon}")
                # LCD tekislash: har kanal o'z subpikselidan, FreeType kabi 5 nuqtali filtr bilan
                k = sum(np.roll(a, i, 1) * v for i, v in zip(range(-2, 3), (.03, .3, .34, .3, .03)))
                lcd = np.stack([k[:, c::3, c] for c in range(3)], 2).round().astype(np.uint8)
                self.assertEqual(belgi.topish(lcd), [], f"LCD {oila} {fon}")
unittest.main()
