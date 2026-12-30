"""Panel tugmalari haqiqiy sichqoncha hodisasiga javob beradimi (offscreen)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from tarjimon.config import TILLAR, Config
from tarjimon.overlay import Overlay
app = QApplication([]); o = Overlay(Config()); p = o.panel; n = []
p.almash.connect(lambda: n.append("almash")); p.sozlama.connect(lambda: n.append("sozlama")); p.matn.connect(lambda: n.append("matn")); p.chiq.connect(lambda: n.append("chiq"))
class T(unittest.TestCase):
    def bos(self, x, y): QTest.mouseClick(p, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(x), int(y)))
    def test_tugmalar(self):
        QTest.qWait(100); w = p.width()
        self.bos(60, 30); self.bos(w - 134, 30); self.bos(w - 82, 30); self.bos(w - 30, 30)
        self.assertEqual(n, ["almash", "matn", "sozlama", "chiq"])
    def test_holat(self):
        a = p.width(); o.faol(True); o.holat("Tarjima qilinmoqda... 3/12", "ish"); QTest.qWait(100)
        self.assertGreater(p.width(), a); self.assertFalse(o.oyna.property("xira"))
        o.faol(False); self.assertFalse(o.oyna.property("xira"))
    def test_til(self):
        t = []; p.tilTanla.connect(t.append); o.faol(False); o.holat("", "kutish"); QTest.qWait(100)
        def markaz(nom):
            i = next(i for i in topish(p.contentItem()) if i.objectName() == nom); q = i.mapToScene(QPointF(i.width() / 2, i.height() / 2)); return q.x(), q.y()
        def topish(i): return [i] + [y for x in i.childItems() for y in topish(x)]
        nomi = lambda: next(i for i in topish(p.contentItem()) if i.objectName() == "tilNomi").property("text")
        self.assertEqual(nomi(), "O'zbekcha"); past = p.height()
        self.bos(*markaz("tilTugma")); QTest.qWait(150); self.assertTrue(p.property("royxat")); self.assertGreater(p.height(), past + 200)
        if r := os.environ.get("PANEL_RASM"): p.grabWindow().save(r)
        for k in TILLAR:
            x, y = markaz("til_" + k); self.assertTrue(0 < x < p.width() and 0 < y < p.height(), k)
        self.bos(*markaz("til_ru")); QTest.qWait(150); self.assertEqual(t, ["ru"]); self.assertFalse(p.property("royxat")); self.assertEqual(p.height(), past)
        o.til("ru"); self.assertEqual(nomi(), "Ruscha")
        self.bos(*markaz("tilTugma")); QTest.qWait(150); self.bos(*markaz("til_ru")); QTest.qWait(50); self.assertEqual(t, ["ru"])   # o'sha til: hech narsa
        self.bos(*markaz("tilTugma")); QTest.qWait(150); self.bos(5, 5); QTest.qWait(50); self.assertFalse(p.property("royxat"))   # chetini bosish yopadi
unittest.main()
