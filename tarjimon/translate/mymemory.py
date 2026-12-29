"""MyMemory (bepul, deep-translator). Har matn alohida so'rov, shuning uchun parallel."""
import html
import re
import threading
from concurrent.futures import ThreadPoolExecutor

from deep_translator import MyMemoryTranslator
from deep_translator.exceptions import TooManyRequests

CHEGARA = 480        # xizmat bir so'rovda 500 belgigacha oladi
KODLAR = {"uz": "uz-UZ", "ru": "ru-RU", "en": "en-GB"}


def _manba(t):
    kir = sum("а" <= c <= "я" or c == "ё" for c in t.lower())
    return "ru" if kir > len(t) * 0.3 else "en"


def _bolak(t):
    out, joriy = [], ""
    for g in re.split(r"(?<=[.!?;,]) ", t):
        while len(g) > CHEGARA:
            i = g.rfind(" ", 0, CHEGARA)
            i = i if i > 0 else CHEGARA
            out, joriy, g = out + ([joriy] if joriy else []) + [g[:i]], "", g[i:].strip()
        if joriy and len(joriy) + len(g) + 1 > CHEGARA:
            out.append(joriy)
            joriy = g
        else:
            joriy = f"{joriy} {g}".strip()
    return out + ([joriy] if joriy else [])


class MyMemory:
    nom = "MyMemory"
    birma_bir = True

    def __init__(self, cfg, soz=None):
        self.til = cfg.til

    def _bitta(self, t):
        m = _manba(t)
        if m == self.til:
            return t
        tr = MyMemoryTranslator(source=KODLAR[m], target=KODLAR.get(self.til, self.til))
        j = " ".join(html.unescape(tr.translate(b) or "") for b in _bolak(t))
        if "MYMEMORY WARNING" in j.upper():     # limit xabari tarjima o'rnida keladi
            raise TooManyRequests()
        return j

    def translate(self, lines, har=lambda t, j: None, bekor=None):
        toxta = threading.Event()

        def ish(t):
            if toxta.is_set() or (bekor and bekor.is_set()):
                return ""
            try:
                j = self._bitta(t)
            except Exception:
                toxta.set()         # limit tugagan bo'lsa qolganini behuda yubormaymiz
                raise
            har(t, j)
            return j

        with ThreadPoolExecutor(6) as p:
            return list(p.map(ish, lines))

    def izoh(self, e):
        return "kunlik bepul limit tugagan" if isinstance(e, TooManyRequests) \
            else f"tarjima ishlamadi ({type(e).__name__})"

    def dam(self, e):
        return 1800 if isinstance(e, TooManyRequests) else 20
