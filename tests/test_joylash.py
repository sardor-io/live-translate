"""Asl shrift o'lchami, qalinligi va oilasi to'g'ri topiladimi, tarjima joyidan chiqmaydimi (offscreen)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import numpy as np
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter
from PyQt6.QtWidgets import QApplication
from tarjimon import joylash, ocr
app = QApplication([])
YOZUV = [("Everything your team needs today", 40, True, 60), ("Plan projects and share files with your customers in one place.", 19, False, 160),
         ("Works everywhere without extra setup", 20, True, 240), ("Get started in minutes with ready-made templates for every project", 15, False, 320)]
def rasm(oila):
    im = QImage(1200, 500, QImage.Format.Format_RGB32); im.fill(QColor("white")); p = QPainter(im)
    for s, px, q, y in YOZUV:
        f = QFont(oila); f.setPixelSize(px); f.setBold(q); p.setFont(f); p.drawText(60, y, s)
    p.setPen(QColor("#888")); p.setBrush(QColor("#1a56db")); p.drawRoundedRect(60, 400, 200, 44, 8, 8)
    f = QFont(oila); f.setPixelSize(16); p.setFont(f); p.setPen(QColor("white"))
    p.drawText(QRect(60, 400, 200, 44), int(Qt.AlignmentFlag.AlignCenter), "Create account"); p.end()
    return im
def massiv(im):
    return np.frombuffer(im.bits().asarray(im.sizeInBytes()), np.uint8).reshape(im.height(), im.width(), 4)[:, :, 2::-1].copy()
class T(unittest.TestCase):
    def tekshir(self, oila):
        im = rasm(oila); a = massiv(im); bl = ocr.oqi(a, "eng"); joylash.tayyorla(bl)
        for s, px, q, _ in YOZUV:
            b = next(b for b in bl if b.matn.startswith(s[:12]))
            self.assertAlmostEqual(b.px, px, delta=max(1, px * .06), msg=f"{oila}: {s}"); self.assertEqual(b.qalin, q, f"{oila}: {s}")
        t = next(b for b in bl if "account" in b.matn); self.assertTrue(t.markaz)
        # uzun tarjima ham tugma ichida qoladi
        t.tarjima = "Yangi hisob yaratish uchun bosing"; p = QPainter(im); joylash.chiz(p, [t], 1.0); p.end()
        farq = np.nonzero((massiv(im) != a).any(axis=2)); self.assertGreater(len(farq[0]), 0)
        self.assertTrue(farq[1].min() >= 60 and farq[1].max() <= 260 and farq[0].min() >= 400 and farq[0].max() <= 444, (farq[1].min(), farq[1].max()))
        return bl[0].oila
    def test_liberation(self): self.assertEqual(self.tekshir("Liberation Sans"), "Liberation Sans")
    def test_noto(self): self.assertIn(self.tekshir("Noto Sans"), ("", "Noto Sans"))
unittest.main()
