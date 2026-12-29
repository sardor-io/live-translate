import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tarjimon import filtr

UZ = ["O'’zbekiston Markaziy Osiyoda joylashgan davlat bo'lib, uning poytaxti Toshkent",
      "Fayllarni saqlash uchun tugmani bosing", "Bu yerda yozda havo juda issiq bo‘ladi",
      "Sozlamalar", "Yangi oyna ochish"]
BOSHQA = ["How to learn a new language faster", "Погода сегодня хорошая",
          "Don't worry, it's similar to the regular evening meaning", "Settings",
          "The organ began playing popular songs this morning", "Save as",
          "O'Reilly and O'Connor don't agree", "Rock 'n' roll isn't dead",
          "Las casas particulares son muy bonitas", "Madagascar and Afghanistan"]

class T(unittest.TestCase):
    def test_uz(self):
        for t in UZ:
            with self.subTest(t): self.assertTrue(filtr.ozbekcha(t))
    def test_boshqa(self):
        for t in BOSHQA:
            with self.subTest(t): self.assertFalse(filtr.ozbekcha(t))
    def test_axlat(self):
        for t, c in [("7% | | EN", 92), ("20:45", 95), ("@ ® = a", 80), ("Settings", 40), ("Oo eS", 70)]:
            with self.subTest(t): self.assertTrue(filtr.axlat(t, c))
        for t in ["Settings", "Save as", "becomes much easier.", "Погода сегодня"]:
            with self.subTest(t): self.assertFalse(filtr.axlat(t, 95))
    def test_bir_xil(self):
        self.assertTrue(filtr.bir_xil("Firefox", "Firefox"))
        self.assertFalse(filtr.bir_xil("Settings", "Sozlamalar"))

unittest.main()
