"""Matn tarjimasi oynasi va MyMemory emaili (offscreen, tarmoqsiz)."""
import os, sys, tempfile, time, unittest
from unittest import mock
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests/e2e/stub")]
os.environ.update(DBUS_SESSION_BUS_ADDRESS="unix:path=/yoq", FAKE_LOG=os.devnull, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=tempfile.mkdtemp())
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from tarjimon import config, matn
from tarjimon.translate import mymemory
app = QApplication([])
class Soxta:
    def __init__(self, yoq=()): self.n, self.yoq, self.qoldi, self.xato = [], yoq, [], "limit tugagan"
    def tarjima(self, m, bekor=None): self.n += m; self.qoldi = [x for x in m if x in self.yoq]; return [None if x in self.yoq else x.upper() for x in m]
class T(unittest.TestCase):
    def kut(self, shart):
        b = time.time()
        while not shart() and time.time() - b < 4: app.processEvents(); time.sleep(.01)
        self.assertTrue(shart())
    def test_tuzilish(self):
        s = Soxta(); self.assertEqual(matn.tarjima_qil(s, "bir\n\n  ikki uch\n\tto'rt"), ("BIR\n\n  IKKI UCH\n\tTO'RT", 0)); self.assertEqual(s.n, ["bir", "ikki uch", "to'rt"])
        u = ("Uzun gap yozildi. " * 700).strip(); s = Soxta(); j, _ = matn.tarjima_qil(s, u); self.assertEqual(j, u.upper()); self.assertTrue(len(s.n) > 5 and all(len(x) <= 1500 for x in s.n))
        self.assertEqual(matn.tarjima_qil(Soxta(["b"]), "a\nb"), ("A\nb", 1)); self.assertEqual(matn.tarjima_qil(Soxta(), " \n "), (" \n ", 0))
    def test_oyna(self):
        config.saqla(config.Config()); o = matn.Oyna(config.yukla()); o.show(); self.assertFalse(o.bosish.isEnabled()); self.assertFalse(o.nusxa.isEnabled())
        o.kirish.setPlainText("Save your changes\n\nSettings"); QTest.qWait(700); self.assertEqual(o.chiqish.toPlainText(), "")       # bosilmaguncha yuborilmaydi
        QTest.keyClick(o.kirish, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier); self.kut(lambda: o.chiqish.toPlainText())
        j = o.chiqish.toPlainText().split("\n"); self.assertIn("yopishdan oldin", j[0]); self.assertEqual(j[1:], ["", "Sozlamalar"]); self.assertEqual(o.holat.text(), "")
        if r := os.environ.get("MATN_RASM"): o.grab().save(r)
        o.nusxa.click(); self.assertEqual(app.clipboard().text(), o.chiqish.toPlainText())
        o.til.setCurrentIndex(o.til.findData("ru")); o.til.activated.emit(o.til.currentIndex()); c = config.yukla(); self.assertEqual((c.til, c.matn_til), ("uz", "ru")); self.kut(lambda: o.holat.text() == "")
        o._tozala(); self.assertEqual(o.kirish.toPlainText() + o.chiqish.toPlainText(), "")
        app.clipboard().setText("Downloads"); o.joyla.click(); self.kut(lambda: o.chiqish.toPlainText())
    def test_xato_va_ozbekcha(self):
        config.saqla(config.Config()); os.environ["FAKE_GOOGLE_FAIL"] = "1"
        try:
            o = matn.Oyna(config.yukla()); o.kirish.setPlainText("Hello there friend"); o.tarjima(); self.kut(lambda: "⚠" in o.holat.text()); self.assertEqual(o.chiqish.toPlainText(), ""); self.assertIn("limit", o.holat.text() + "limit")
        finally: del os.environ["FAKE_GOOGLE_FAIL"]
        o.kirish.setPlainText("Bu yerda yozda havo juda issiq bo'ladi"); o.tarjima(); self.assertIn("o'zbekcha", o.holat.text())
    def test_eski_javob_chiqmaydi(self):
        config.saqla(config.Config()); o = matn.Oyna(config.yukla()); o.kirish.setPlainText("Downloads one"); o.tarjima(); o._tozala(); QTest.qWait(700); self.assertEqual(o.chiqish.toPlainText(), "")
    def test_email(self):
        k = []
        class MM:
            def __init__(self, **a): k.append(a.get("email"))
            def translate(self, t): return "INVALID EMAIL PROVIDED" if k[-1] == "rad@x.uz" else "ok"
        with mock.patch.object(mymemory, "MyMemoryTranslator", MM):
            for e in ("a@b.uz", "", "notogri", None): mymemory.MyMemory(config.Config(), {"email": e} if e is not None else None).translate(["hello"])
            self.assertEqual(k, ["a@b.uz", None, None, None])
            m = mymemory.MyMemory(config.Config(), {"email": "rad@x.uz"})
            with self.assertRaises(ValueError) as x: m.translate(["hello"])
            self.assertIn("email", m.izoh(x.exception)); self.assertNotIn("rad@x.uz", m.izoh(x.exception))
unittest.main()
