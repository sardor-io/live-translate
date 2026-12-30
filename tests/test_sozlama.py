"""Sozlamalar: fayl aylanishi, zanjir, dam, oyna (offscreen). Tarmoqqa chiqmaydi."""
import os, stat, sys, tempfile, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests/e2e/stub")]
os.environ.update(DBUS_SESSION_BUS_ADDRESS="unix:path=/yoq", FAKE_LOG=os.devnull, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=tempfile.mkdtemp())
from PyQt6.QtWidgets import QApplication
from tarjimon import config, sozlama
from tarjimon.translate import Tarjimon
from tarjimon.translate.mymemory import KODLAR, MyMemory, _bolak, _manba
from tarjimon.translate.claude import TILLAR as CLAUDE_TILLAR
app = QApplication([])

class T(unittest.TestCase):
    def test_aylanish(self):
        c = config.Config(kutish=0.7, xizmatlar=[{"tur": "azure", "yoqilgan": False, "kalit": 'a"b\\c#\n[x]', "region": "o‘z"}])
        config.saqla(c); d = config.yukla()
        self.assertEqual(vars(c), vars(d)); self.assertEqual(stat.S_IMODE(config.yol().stat().st_mode), 0o600)
        config.saqla(config.Config(xizmatlar=[])); self.assertEqual(config.yukla().xizmatlar, [])
    def test_dam(self):
        os.environ["FAKE_GOOGLE_FAIL"] = "faqat_google"; x = []
        try:
            t = Tarjimon(config.Config(), x.append); self.assertEqual(t.tarjima(["abc"]), ["MM 'cba"])
            b = time.time(); self.assertEqual(t.tarjima(["xyz"]), ["MM 'zyx"]); self.assertLess(time.time() - b, 0.2)
        finally: del os.environ["FAKE_GOOGLE_FAIL"]
        self.assertEqual(len(x), 1); self.assertIn("MyMemory ishlatiladi", x[0])
    def test_bolak(self):
        t = "Bir gap, ikki gap. " * 60; b = _bolak(t.strip())
        self.assertTrue(all(len(i) <= 480 for i in b)); self.assertEqual(" ".join(b), t.strip())
        self.assertEqual("".join(_bolak("x" * 1100)), "x" * 1100)
    def test_oyna(self):
        n = []; o = sozlama.Oyna(config.Config(), lambda: n.append(1)); o.show()
        o.qosh_xizmat("azure"); k = o.kartalar[0]; self.assertEqual(k.tur.id, "azure")
        self.assertEqual(k.maydon["kalit"].echoMode(), k.maydon["kalit"].EchoMode.Password)
        k._sina(); self.assertIn("kalit", k.holat.text())
        k.maydon["kalit"].setText("K"); o.sur(k, 1); o.saqla()
        self.assertEqual([x["tur"] for x in config.yukla().xizmatlar], ["google", "azure", "mymemory"]); self.assertEqual(n, [1])
        o.olib_tashla(k); o.saqla(); self.assertEqual(len(config.yukla().xizmatlar), 2)
        g = o.kartalar[0]; g._sina(); b = time.time()
        while not g.sina.isEnabled() and time.time() - b < 3: app.processEvents(); time.sleep(.01)
        self.assertIn("yopishdan oldin", g.holat.text())
    def test_tillar(self):
        self.assertEqual(set(config.TILLAR), set(KODLAR)); self.assertEqual(set(config.TILLAR), set(CLAUDE_TILLAR))
        self.assertEqual([_manba(x) for x in ("Save your changes", "Погода хорошая", "Bu yerda yozda havo juda issiq bo'ladi")], ["en", "ru", "uz"])
        self.assertEqual(MyMemory(config.Config(til="en")).translate(["Save your changes"]), ["Save your changes"])
    def test_oyna_tilni_bosib_ketmaydi(self):
        config.saqla(config.Config()); o = sozlama.Oyna(config.yukla())
        c = config.yukla(); c.til = "tr"; config.saqla(c)          # paneldan almashtirildi
        o.kutish.setValue(1.0); o.saqla(); self.assertEqual((config.yukla().til, config.yukla().kutish, o.til.currentData()), ("tr", 1.0, "tr"))
        o.til.setCurrentIndex(o.til.findData("ru")); o.saqla(); self.assertEqual(config.yukla().til, "ru")
    def test_tugmalar(self):
        from unittest import mock
        from PyQt6.QtCore import QEvent, Qt
        from PyQt6.QtGui import QKeyEvent
        from PyQt6.QtTest import QTest
        from tarjimon import tugma
        from tarjimon.tugma_oyna import yaroqli
        MM = Qt.KeyboardModifier; ME, SH = MM.MetaModifier, MM.ShiftModifier; kde = {"_launch": 0, "asl": 0, "matn": 0}; tarix = []
        def yoz(a, k): assert not k or k not in kde.values(); kde[a] = k; tarix.append(a)
        o = sozlama.Oyna(config.Config()); self.assertFalse(o.tugma["asl"].isEnabled())     # KDE xizmati yo'q: yiqilmaydi
        with mock.patch.multiple(tugma, oqi=kde.get, yoz=yoz, band=lambda k: ("x", "Peek at Desktop", "kwin", "KWin", "", "") if k == ME.value | ord("D") else None):
            o = sozlama.Oyna(config.Config()); o.show(); m, a = o.tugma["_launch"], o.tugma["asl"]
            def bos(w, k, mod=MM.NoModifier, scan=0):
                QTest.mouseClick(w, Qt.MouseButton.LeftButton); self.assertTrue(w.yozish)
                app.sendEvent(w, QKeyEvent(QEvent.Type.KeyPress, k, mod, scan, 0, 0)); self.assertFalse(w.yozish)
            bos(m, Qt.Key.Key_D, ME); self.assertEqual(m.k, 0); self.assertIn("KWin", o.tugma_xabar["_launch"].text())
            for k, mod in ((Qt.Key.Key_T, MM.NoModifier), (Qt.Key.Key_T, SH), (Qt.Key.Key_Space, MM.NoModifier), (Qt.Key.Key_Left, MM.NoModifier), (Qt.Key.Key_Return, MM.NoModifier)):
                bos(m, k, mod); self.assertEqual(m.k, 0, k); self.assertIn("bilan birga", o.tugma_xabar["_launch"].text())
            for k, mod, s in ((Qt.Key.Key_Y, ME, "✓"), (Qt.Key.Key_T, MM.AltModifier, "boshqa dasturlarda"), (Qt.Key.Key_C, MM.ControlModifier, "boshqa dasturlarda"), (Qt.Key.Key_F9, MM.ControlModifier, "✓")):
                bos(m, k, mod); self.assertEqual(m.k, mod.value | int(k)); self.assertEqual(kde["_launch"], m.k); self.assertIn(s, o.tugma_xabar["_launch"].text())
            bos(m, 0x415, ME | SH, 28); self.assertEqual(m.k, (ME | SH).value | ord("T"))      # ruscha yozuvda "Е"
            bos(a, Qt.Key.Key_T, ME | SH); self.assertEqual(a.k, 0); self.assertIn("tanlangan", o.tugma_xabar["asl"].text())
            bos(a, Qt.Key.Key_Exclam, ME | SH, 10); self.assertEqual(a.k, 0); self.assertIn("Shift bilan", o.tugma_xabar["asl"].text())
            bos(a, Qt.Key.Key_1, ME, 10); self.assertEqual(a.k, ME.value | ord("1"))
            bos(m, Qt.Key.Key_Escape); self.assertEqual(m.k, (ME | SH).value | ord("T"))
            self.assertEqual(kde, {"_launch": m.k, "asl": a.k, "matn": 0}); self.assertFalse(o.saqla_t.isEnabled())       # Saqlash bosilmasdan yozildi
            tab = o.findChild(sozlama.QTabWidget); pastki = lambda: [b.text() for b in o.findChildren(sozlama.QPushButton) if b.isVisible() and b.text() in ("Yopish", "Saqlash")]
            for i, kerak in ((1, []), (2, ["Saqlash", "Yopish"]), (0, ["Saqlash", "Yopish"]), (1, [])): tab.setCurrentIndex(i); self.assertEqual(sorted(pastki()), kerak)
            if r := os.environ.get("TUGMA_RASM"): bos(m, Qt.Key.Key_D, ME); app.processEvents(); o.grab().save(r)
            o._tugma_tanlandi("asl", 0); self.assertEqual((kde["asl"], a.k), (0, 0))
            with mock.patch.object(tugma, "yoz", side_effect=ValueError("x")): bos(a, Qt.Key.Key_Z, ME); self.assertEqual(a.k, 0); self.assertIn("saqlanmadi", o.tugma_xabar["asl"].text())
        self.assertEqual([bool(yaroqli(int(k))) for k in (Qt.Key.Key_F9, Qt.Key.Key_Pause, Qt.Key.Key_Print, Qt.Key.Key_Return, Qt.Key.Key_Left)], [False, False, False, True, True])
unittest.main()
