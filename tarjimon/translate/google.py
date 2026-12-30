"""Google (bepul, deep-translator). Hamma matn iloji boricha bitta so'rovda ketadi."""
from deep_translator import GoogleTranslator
from deep_translator.exceptions import TooManyRequests

CHEGARA = 4500   # bitta so'rovdagi belgilar


class Google:
    nom = "Google"

    def __init__(self, cfg, soz=None):
        self.til, self.manba = cfg.til, getattr(cfg, "manba", "")

    def translate(self, lines):
        qismlar, joriy, uzun = [], [], 0
        for t in (" ".join(l.split())[:CHEGARA] for l in lines):
            if joriy and uzun + len(t) + 1 > CHEGARA:
                qismlar.append(joriy)
                joriy, uzun = [], 0
            joriy.append(t)
            uzun += len(t) + 1
        if joriy:
            qismlar.append(joriy)
        out = []
        for q in qismlar:
            j = GoogleTranslator(source=self.manba or "auto", target=self.til).translate("\n".join(q))
            j = [x.strip() for x in (j or "").split("\n")]
            if len(j) != len(q):
                raise ValueError("qatorlar soni mos emas")
            out += j
        return out

    def izoh(self, e):
        if isinstance(e, TooManyRequests):
            return "so'rovlar cheklangan (429)"
        return f"tarjima ishlamadi ({type(e).__name__})"

    def dam(self, e):
        return 600 if isinstance(e, TooManyRequests) else 20
