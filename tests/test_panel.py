"""Panel tugmalari haqiqiy sichqoncha hodisasiga javob beradimi (offscreen)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from tarjimon.config import Config
from tarjimon.overlay import Overlay
app = QApplication([]); o = Overlay(Config()); p = o.panel; n = []
p.almash.connect(lambda: n.append("almash")); p.sozlama.connect(lambda: n.append("sozlama")); p.chiq.connect(lambda: n.append("chiq"))
class T(unittest.TestCase):
    def bos(self, x, y): QTest.mouseClick(p, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(x), int(y)))
    def test_tugmalar(self):
        QTest.qWait(100); w = p.width()
        self.bos(60, 30); self.bos(w - 82, 30); self.bos(w - 30, 30)
        self.assertEqual(n, ["almash", "sozlama", "chiq"])
    def test_holat(self):
        a = p.width(); o.faol(True); o.holat("Tarjima qilinmoqda... 3/12", "ish"); QTest.qWait(100)
        self.assertGreater(p.width(), a); self.assertFalse(o.oyna.property("xira"))
        o.faol(False); self.assertFalse(o.oyna.property("xira"))
unittest.main()
