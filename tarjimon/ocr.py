"""Suratdan matn bloklarini (abzatslarni) joylashuvi va ranglari bilan ajratish."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pytesseract
from PIL import Image

from . import filtr

SOZ_CONF = 50
BOLAK = max(1, min(4, (os.cpu_count() or 2) // 2))   # parallel tesseract jarayonlari
ZICH = 0.02                                          # keskin o'tishlar ulushi
USTMA = 48                                           # bo'laklar ustma-ustligi, piksel
# har bir jarayon bitta oqimda: o'zaro talashish parallel ishni sekinlashtiradi
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


@dataclass
class Blok:
    matn: str
    qatorlar: list            # [(x1, y1, x2, y2), ...] asl qatorlar
    px: float                 # taxminiy shrift o'lchami
    fon: tuple = (255, 255, 255)
    rang: tuple = (0, 0, 0)
    murakkab: bool = False    # fon bir xil emas
    ong: int = 0              # matnni o'ngga shu x gacha kengaytirish mumkin
    tarjima: str = ""
    conf: float = 0.0
    quti: tuple = field(init=False)

    def __post_init__(self):
        q = self.qatorlar
        self.quti = (min(r[0] for r in q), min(r[1] for r in q),
                     max(r[2] for r in q), max(r[3] for r in q))


def _bolaklar(d):
    """Tesseract so'zlari -> qator bo'laklari (ustun/menyu oralig'ida bo'linadi)."""
    qatorlar = {}
    for i, w in enumerate(d["text"]):
        if w.strip() and float(d["conf"][i]) > SOZ_CONF:
            k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            x, y = d["left"][i], d["top"][i]
            qatorlar.setdefault(k, []).append(
                (x, y, x + d["width"][i], y + d["height"][i], w, float(d["conf"][i])))
    out = []
    for k, sozlar in qatorlar.items():
        h = float(np.median([s[3] - s[1] for s in sozlar]))
        joriy = [sozlar[0]]
        for s in sozlar[1:]:
            if s[0] - joriy[-1][2] > 2.3 * h:
                out.append((k[:2], joriy))
                joriy = []
            joriy.append(s)
        out.append((k[:2], joriy))
    return out


def _px(matn, h):
    """Qator qutisi balandligidan shrift o'lchami: qutida qaysi harflar borligiga bog'liq."""
    past = any(c in "gjpqyQруцщфдЩЦД,;()[]" for c in matn)
    baland = any(c.isupper() or c.isdigit() or c in "bdfhklтйёбt" for c in matn)
    return h / ((0.74 if baland else 0.55) + (0.2 if past else 0.0))


def _quti(sozlar):
    return (min(s[0] for s in sozlar), min(s[1] for s in sozlar),
            max(s[2] for s in sozlar), max(s[3] for s in sozlar))


def _yigish(bolaklar):
    """Ketma-ket qatorlarni abzatsga birlashtirish.

    Qator keyingisiga faqat "o'ralgan" bo'lsa qo'shiladi: keyingi qatorning birinchi
    so'zi unga sig'mas edi. Menyu va ro'yxat bandlari alohida qoladi.
    """
    ong = {}
    for (blok, _), s in bolaklar:
        ong[blok] = max(ong.get(blok, 0), _quti(s)[2])
    guruh = []      # [blok, qatorlar, qator oralig'i]
    for (blok, _), s in bolaklar:
        q = _quti(s)
        if guruh:     # tesseract bitta abzatsni ikki blokka bo'lishi mumkin
            oldingi, oraliq = guruh[-1][1][-1], guruh[-1][2]
            o = _quti(oldingi)
            h1, h2 = (float(np.median([w[3] - w[1] for w in x])) for x in (oldingi, s))
            h, qadam = max(h1, h2), (q[1] + q[3] - o[1] - o[3]) / 2
            if (abs(o[0] - q[0]) < 1.5 * h and 0.8 * h < qadam < 2.2 * h
                    and (oraliq is None or abs(qadam - oraliq) < 0.3 * h)
                    and min(h1, h2) > 0.6 * h
                    and o[2] - o[0] > 12 * h
                    and o[2] + (s[0][2] - s[0][0]) + 0.8 * h > max(ong[blok], ong[guruh[-1][0]])):
                guruh[-1][1].append(s)
                guruh[-1][2] = qadam
                continue
        guruh.append([blok, [s], None])
    return [g[1] for g in guruh]


def _ranglar(img, b):
    """Fon, matn rangi, fon murakkabligi va o'ngdagi bo'sh joy."""
    H, W = img.shape[:2]
    x1, y1, x2, y2 = b.quti
    a1, c1, a2, c2 = max(x1 - 4, 0), max(y1 - 4, 0), min(x2 + 4, W), min(y2 + 4, H)
    hoshiya = np.concatenate([img[c1:c1 + 2, a1:a2].reshape(-1, 3),
                              img[c2 - 2:c2, a1:a2].reshape(-1, 3),
                              img[c1:c2, a1:a1 + 2].reshape(-1, 3),
                              img[c1:c2, a2 - 2:a2].reshape(-1, 3)]).astype(int)
    fon = np.median(hoshiya, axis=0)
    farq = np.abs(hoshiya - fon).max(axis=1)
    b.murakkab = bool((farq > 24).mean() > 0.25)
    b.fon = tuple(int(c) for c in fon)

    ichki = img[y1:y2, x1:x2].reshape(-1, 3).astype(int)
    masofa = np.abs(ichki - fon).sum(axis=1)
    chegara = np.percentile(masofa, 97)
    if chegara > 90:
        b.rang = tuple(int(c) for c in np.median(ichki[masofa >= chegara], axis=0))
    else:
        b.rang = (0, 0, 0) if sum(b.fon) > 380 else (255, 255, 255)

    b.ong = x2
    if not b.murakkab:
        chet = min(W, x2 + max(int((x2 - x1) * 1.0), 120))
        yol = np.abs(img[y1:y2, x2 + 2:chet].astype(int) - fon).max(axis=2)
        band = np.nonzero((yol > 24).any(axis=0))[0] if yol.size else []
        b.ong = max(x2, (x2 + 2 + int(band[0]) - 8) if len(band) else chet - 8)


def _tesseract(rasm, tillar, k, y0):
    if k != 1:      # mayda interfeys matni kattalashtirilsa aniqroq o'qiladi
        rasm = rasm.resize((round(rasm.width * k), round(rasm.height * k)), Image.BICUBIC)
    d = pytesseract.image_to_data(rasm, lang=tillar, output_type=pytesseract.Output.DICT)
    for c in ("left", "top", "width", "height"):
        d[c] = [round(v / k) for v in d[c]]
    d["top"] = [v + y0 for v in d["top"]]
    return d


def _bolak_soni(g):
    """Siyrak ekranda ko'p jarayon ochish foyda bermaydi (o'lchangan)."""
    zichlik = (np.abs(np.diff(g[::2].astype(np.int16), axis=1)) > 40).mean()
    return BOLAK if zichlik > ZICH else min(BOLAK, 2)


def _kesimlar(g, n):
    """Ekranni n ta gorizontal bo'lakka bo'lish: iloji boricha matnsiz qatorlardan."""
    H = g.shape[0]
    shovqin = np.abs(np.diff(g[:, ::2].astype(np.int16), axis=1)).sum(axis=1)
    out = [0]
    for i in range(1, n):
        a, b = int(H * i / n - H / n / 4), int(H * i / n + H / n / 4)
        out.append(a + int(np.argmin(shovqin[a:b])))
    return out + [H]


def _parallel(img, tillar, k):
    """Qator bo'laklari: [((bo'lak, blok, abzats), so'zlar)]."""
    # kulrang: rangli suratda tesseract qora fondagi matnni tashlab ketadi
    rasm = Image.fromarray(img).convert("L")
    g = np.asarray(rasm)
    n = _bolak_soni(g)
    chet = _kesimlar(g, n)

    def ish(i):
        # bo'laklar bir oz ustma-ust; qator markazi qaysi bo'lakda bo'lsa, o'sha oladi
        a, b = max(chet[i] - USTMA, 0), min(chet[i + 1] + USTMA, rasm.height)
        d = _tesseract(rasm.crop((0, a, rasm.width, b)), tillar, k, a)
        out = []
        for (blok, par), s in _bolaklar(d):
            q = _quti(s)
            if chet[i] <= (q[1] + q[3]) / 2 < chet[i + 1]:
                out.append((((i, blok), par), s))
        return out

    with ThreadPoolExecutor(n) as p:
        return [x for q in p.map(ish, range(n)) for x in q]


def oqi(img, tillar, maqsad="uz", masshtab=1.5):
    """img: RGB numpy massiv -> tarjima qilinadigan Blok ro'yxati."""
    bolaklar = _parallel(img, tillar, masshtab)
    par_matn = {}
    for k, s in bolaklar:
        par_matn.setdefault(k, []).extend(x[4] for x in s)
    ozbek = {k for k, m in par_matn.items() if filtr.ozbekcha(" ".join(m))} \
        if maqsad == "uz" else set()

    bloklar = []
    for qatorlar in _yigish([b for b in bolaklar if b[0] not in ozbek]):
        sozlar = [s for q in qatorlar for s in q]
        matn = " ".join(s[4] for s in sozlar)
        conf = sum(s[5] for s in sozlar) / len(sozlar)
        if filtr.axlat(matn, conf) or (maqsad == "uz" and filtr.ozbekcha(matn)):
            continue
        qutilar = [_quti(q) for q in qatorlar]
        px = float(np.median([_px(" ".join(s[4] for s in q), k[3] - k[1])
                              for q, k in zip(qatorlar, qutilar)]))
        b = Blok(matn, qutilar, max(px, 9), conf=conf)
        _ranglar(img, b)
        bloklar.append(b)
    return bloklar
