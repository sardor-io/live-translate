"""Chrome'da chizilgan (o'ylab topilgan) sahifadagi har bir yozuv to'liq o'qilsin."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from tarjimon import ocr
KERAK = """Products|Pricing|Documentation|Blog|Sign in|Home|Packages|Favorites|Settings|Team members|Billing and plans|Need help?|Contact us|Latest news
Getting started with your first project|Build faster with your whole team|Create a new project from a template|Invite people by email address
Publish your changes with one click|We have opened a new office in Berlin.|Our support team answers most questions within one hour.|Plan|Storage|Price|Free|Business""".replace("\n", "|").split("|")
class T(unittest.TestCase):
    def test_veb(self):
        im = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "namuna/veb.png")).convert("RGB"))
        bor = [b.matn for b in ocr.oqi(im, "eng+rus")]
        self.assertEqual([k for k in KERAK if k not in bor], []); self.assertLessEqual(len(bor), 36)
unittest.main()
