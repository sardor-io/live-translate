import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tarjimon import lugat, ocr
from tarjimon.config import Config
from tarjimon.translate import Tarjimon
class T(unittest.TestCase):
    def test_top(self):
        self.assertEqual(lugat.top("Search…"), "Qidirish..."); self.assertEqual(lugat.top("SETTINGS"), "SOZLAMALAR")
        self.assertEqual(lugat.top("Language:"), "Til:"); self.assertEqual(lugat.top("Настройки"), "Sozlamalar")
        self.assertIsNone(lugat.top("Open the settings page")); self.assertIsNone(lugat.top("Home", "ru"))
    def test_zanjir(self):
        class X:
            nom = "X"; ol = []
            def translate(self, q): self.ol += q; return ["T:" + "z" * len(x) for x in q]
        t = Tarjimon(Config(), lambda m: None); x = X(); t.zanjir = [x]
        self.assertEqual(t.tarjima(["Home", "Some other text"])[0], "Bosh sahifa"); self.assertEqual(x.ol, ["Some other text"])
    def test_alifbo(self):
        q = lambda *m: [(i * 50, 0, i * 50 + 40, 10, s, 90) for i, s in enumerate(m)]
        self.assertEqual([s[4] for s in ocr._alifbo(q("We", "opened", "а", "new"))], ["We", "opened", "a", "new"])
        self.assertEqual([s[4] for s in ocr._alifbo(q("Мы", "а", "они"))], ["Мы", "а", "они"])
unittest.main()
