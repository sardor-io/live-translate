"""Sozlamalar: fayl aylanishi, zanjir, dam, oyna (offscreen). Tarmoqqa chiqmaydi."""
import os, stat, sys, tempfile, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests/e2e/stub")]
os.environ.update(FAKE_LOG=os.devnull, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=tempfile.mkdtemp())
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
unittest.main()
