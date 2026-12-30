"""MyMemory (bepul, deep-translator). Matnlar 480 belgilik paketlarda, parallel."""
import html
import re
import threading
from concurrent.futures import ThreadPoolExecutor

from deep_translator import MyMemoryTranslator
from deep_translator.exceptions import TooManyRequests

from .. import filtr

CHEGARA = 480        # xizmat bir so'rovda 500 belgigacha oladi
KODLAR = {"uz": "uz-UZ", "ru": "ru-RU", "en": "en-GB", "tr": "tr-TR", "kk": "kk-KZ", "ky": "ky-KG",
          "de": "de-DE", "fr": "fr-FR", "es": "es-ES", "it": "it-IT", "ko": "ko-KR"}


def _manba(t):
    kir = sum("а" <= c <= "я" or c == "ё" for c in t.lower())
    return "ru" if kir > len(t) * 0.3 else "uz" if filtr.ozbekcha(t) else "en"


def _bolak(t, chegara=CHEGARA):
    out, joriy = [], ""
    for g in re.split(r"(?<=[.!?;,]) ", t):
        while len(g) > chegara:
            i = g.rfind(" ", 0, chegara)
            i = i if i > 0 else chegara
            out, joriy, g = out + ([joriy] if joriy else []) + [g[:i]], "", g[i:].strip()
        if joriy and len(joriy) + len(g) + 1 > chegara:
            out.append(joriy)
            joriy = g
        else:
            joriy = f"{joriy} {g}".strip()
    return out + ([joriy] if joriy else [])


def _soz(t):
    """Taqqoslash uchun: tinish belgisi va bosh harfsiz."""
    return re.sub(r"[\W_]+", " ", t).strip().casefold()


def _tinish(t):
    t = t.strip(" \"'“”«»")
    return t[-1] if t and t[-1] in ".,:;!?" else ""


def _tanla(matn, javob):
    """Xotiradagi variantlardan ishonchlisi. Birinchi o'rinda ko'pincha tasodifiy hujjatdan olingani
    turadi: thanks -> "Xonimlar va Janoblar:", friend -> "Fransuzcha", hello -> "hello"."""
    if isinstance(javob, str) or not javob:
        return javob or ""
    asl, eng = _soz(matn), None
    for m in javob[1:]:
        s, t = html.unescape(m.get("segment") or ""), html.unescape(m.get("translation") or "").strip()
        if not t or _soz(s) != asl or _soz(t) == asl:
            continue
        ball = (2 * (_tinish(s) == _tinish(t)) + 2 * str(m.get("created-by", "")).startswith("MT")
                + (str(m.get("quality") or "0") != "0") + 0.5 * (s.strip() == matn))
        if eng is None or ball > eng[0]:
            eng = (ball, s, t)
    if eng is None:
        return javob[0] or ""
    _, s, t = eng
    if _tinish(t) and _tinish(t) == _tinish(s) != _tinish(matn):
        t = t[:-1] + _tinish(matn)      # "Thanks!" -> "Rahmat!": so'ralgan matnda undov yo'q edi
    return t[:1].upper() + t[1:] if matn[:1].isupper() else t


class MyMemory:
    nom = "MyMemory"
    birma_bir = True

    def __init__(self, cfg, soz=None):
        self.til, self.manba = cfg.til, getattr(cfg, "manba", "")
        # ixtiyoriy: xizmatga har so'rovda yuboriladi, evaziga kunlik limit 5 000 emas, 50 000 belgi
        self.email = (soz or {}).get("email", "").strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            self.email = None

    def _sorov(self, matn, manba):
        tr = MyMemoryTranslator(source=KODLAR[manba], target=KODLAR.get(self.til, self.til),
                                email=self.email)
        j = html.unescape(_tanla(matn, tr.translate(matn, return_all=True)))
        if "MYMEMORY WARNING" in j.upper():     # limit xabari tarjima o'rnida keladi
            raise TooManyRequests()
        if "INVALID EMAIL" in j.upper():
            raise ValueError("email")
        return j

    def _paket(self, manba, matnlar):
        """Bir nechta qisqa matn bitta so'rovda, yangi qator bilan ajratilgan."""
        if len(matnlar) > 1:
            j = [x.strip() for x in self._sorov("\n".join(matnlar), manba).split("\n")]
            if len(j) == len(matnlar) and all(j):
                return j
        return [" ".join(self._sorov(b, manba) for b in _bolak(t)) for t in matnlar]

    def translate(self, lines, har=lambda t, j: None, bekor=None):
        toxta, natija, paketlar, ochiq = threading.Event(), {}, [], {}
        for t in lines:
            m = self.manba or _manba(t)
            if m == self.til:
                natija[t] = t
                continue
            t1 = " ".join(t.split())
            p = ochiq.get(m)
            if p is None or p[2] + len(t1) + 1 > CHEGARA:
                p = ochiq[m] = [m, [], 0]
                paketlar.append(p)
            p[1].append((t, t1))
            p[2] += len(t1) + 1

        def ish(p):
            if toxta.is_set() or (bekor and bekor.is_set()):
                return
            try:
                j = self._paket(p[0], [t1 for _, t1 in p[1]])
            except Exception:
                toxta.set()         # limit tugagan bo'lsa qolganini behuda yubormaymiz
                raise
            for (t, _), x in zip(p[1], j):
                natija[t] = x
                har(t, x)

        with ThreadPoolExecutor(6) as e:
            list(e.map(ish, paketlar))
        return [natija.get(t, "") for t in lines]

    def izoh(self, e):
        if isinstance(e, ValueError) and str(e) == "email":
            return "email qabul qilinmadi"
        return "kunlik bepul limit tugagan" if isinstance(e, TooManyRequests) \
            else f"tarjima ishlamadi ({type(e).__name__})"

    def dam(self, e):
        return 1800 if isinstance(e, TooManyRequests) else 20
