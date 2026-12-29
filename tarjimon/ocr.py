"""Suratdan matn bloklarini (abzatslarni) joylashuvi va ranglari bilan ajratish."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pytesseract
from PIL import Image, ImageFilter

from . import belgi, filtr

SOZ_CONF = 50
BOLAK = max(1, min(4, (os.cpu_count() or 2) // 2))   # parallel tesseract jarayonlari
ZICH = 0.02                                          # keskin o'tishlar ulushi
QOLGAN = 60                                          # ikkinchi marta o'qiladigan joylar chegarasi
USTMA = 48                                           # bo'laklar ustma-ustligi, piksel
# har bir jarayon bitta oqimda: o'zaro talashish parallel ishni sekinlashtiradi
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


@dataclass
class Blok:
    matn: str
    qatorlar: list            # [(x1, y1, x2, y2), ...] asl qatorlar
    sozlar: list              # har qator uchun [(x1, y1, x2, y2, so'z, ishonch), ...]
    px: float = 14.0          # asl shrift o'lchami (joylash.tayyorla aniqlaydi)
    qalin: bool = False
    siyoh: float = 0.0        # birinchi qator qutisining bo'yalgan ulushi
    markaz: bool = False      # matn tugma kabi joyning o'rtasida turibdi
    olchandi: bool = False
    oila: str = ""
    iz: object = None         # o'qilgan paytdagi kulrang parcha: matn o'zgarganini bilish uchun
    fon: tuple = (255, 255, 255)
    rang: tuple = (0, 0, 0)
    murakkab: bool = False    # fon bir xil emas
    chap: int = 0             # matn atrofidagi bo'sh joy chegaralari
    ong: int = 0
    past: int = 0
    tarjima: str = ""
    conf: float = 0.0
    quti: tuple = field(init=False)

    def __post_init__(self):
        q = self.qatorlar
        self.quti = (min(r[0] for r in q), min(r[1] for r in q),
                     max(r[2] for r in q), max(r[3] for r in q))

    def sur(self, dx, dy):
        """Qism suratdagi joyni to'liq ekran koordinatalariga o'tkazish."""
        self.qatorlar = [(a + dx, b + dy, c + dx, d + dy) for a, b, c, d in self.qatorlar]
        self.sozlar = [[(s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy, *s[4:]) for s in q]
                       for q in self.sozlar]
        self.chap, self.ong, self.past = self.chap + dx, self.ong + dx, self.past + dy
        self.__post_init__()


_YAKKA = set("aioAIO") | set("авикосуяоАВИКОСУЯ")      # bir harfli haqiqiy so'zlar


_OXSHASH = dict(zip("авеикмнорстухАВЕКМНОРСТХУ", "aBeukmhopctyxABEKMHOPCTXY")) | {"с": "c", "т": "t"}


def _kirill(t):
    """Yozuvning ko'p harfi kirillchami."""
    harf = [c for c in t if c.isalpha()]
    return sum("\u0400" <= c <= "\u04ff" for c in harf) * 2 > len(harf)


def _alifbo(sozlar):
    """Lotincha qatorda kirillcha o'qilgan "а", "о" kabi bir xil ko'rinishli so'zlarni tuzatish."""
    if len(sozlar) < 2 or _kirill(" ".join(s[4] for s in sozlar)):
        return sozlar
    return [(*s[:4], "".join(_OXSHASH[c] for c in s[4]), *s[5:])
            if s[4] and all(c in "аеорсухАВЕКМНОРСТХУ" for c in s[4]) else s for s in sozlar]


def _chet_tozala(sozlar):
    """Qator chetidagi ikonka qoldiqlarini tashlash: "= =", "№", "ЕЁ Keyboard", "Q Search"."""
    while sozlar and not any(c.isalnum() for c in sozlar[-1][4]):
        sozlar = sozlar[:-1]
    while sozlar:
        s, qolgan = sozlar[0], sozlar[1:]
        harf = [c for c in s[4] if c.isalnum()]
        if harf:
            if not qolgan or len(harf) > 2 or len(s[4]) > 3 or s[4][0].isdigit():
                break
            h = float(np.median([x[3] - x[1] for x in qolgan]))
            boshqa = _kirill(s[4]) != _kirill(" ".join(x[4] for x in qolgan))
            yakka = len(harf) == 1 and harf[0] not in _YAKKA
            uzoq = qolgan[0][0] - s[2] > 0.7 * h        # oddiy so'z oralig'idan keng
            if not (boshqa or yakka or uzoq):
                break
        sozlar = qolgan
    return sozlar


def _bolaklar(d, kesik=None):
    """Tesseract so'zlari -> qator bo'laklari (ustun/menyu oralig'ida bo'linadi)."""
    qatorlar = {}
    for i, w in enumerate(d["text"]):
        if w.strip() and float(d["conf"][i]) > SOZ_CONF:
            k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            x, y = d["left"][i], d["top"][i]
            if kesik and (min(x, y) <= 1 or x + d["width"][i] >= kesik[1] - 1
                          or y + d["height"][i] >= kesik[0] - 1):
                continue        # surat chetida yarmi kesilgan so'z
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
    return [(k, t) for k, s in out if (t := _chet_tozala(_alifbo(s)))]


def _quti(sozlar):
    return (min(s[0] for s in sozlar), min(s[1] for s in sozlar),
            max(s[2] for s in sozlar), max(s[3] for s in sozlar))


def _yigish(bolaklar):
    """Ketma-ket qatorlarni abzatsga birlashtirish.

    Ustunlar aralash kelishi mumkin, shuning uchun qator chap cheti mos eng yaqin guruhga
    solishtiriladi. Menyu va ro'yxat bandlari alohida qoladi: keyingi qator kichik harfdan
    boshlansa yoki oldingi qator to'lib o'ralgan bo'lsagina davomi hisoblanadi.
    """
    q_h = [(s, _quti(s), float(np.median([w[3] - w[1] for w in s]))) for _, s in bolaklar]
    q_h.sort(key=lambda x: x[1][1])
    guruh = []      # {"q": [(so'zlar, quti, h)], "oraliq": qator oralig'i}
    for s, q, h in q_h:
        eng = None
        for g in reversed(guruh[-40:]):
            _, o, h1 = g["q"][-1]
            H = max(h, h1)
            qadam = (q[1] + q[3] - o[1] - o[3]) / 2
            if (abs(o[0] - q[0]) < 1.2 * H and 0.8 * H < qadam < 2.2 * H
                    and (g["oraliq"] is None or abs(qadam - g["oraliq"]) < 0.3 * H)
                    and min(h, h1) > 0.6 * H and o[2] - o[0] > 10 * H):
                eng = (g, o, H, qadam)
                break
        if eng:
            g, o, H, qadam = eng
            ustun = [x[1][2] for x in q_h if abs(x[1][0] - q[0]) < 1.2 * H
                     and abs(x[1][1] - q[1]) < 12 * H]
            boshi, oxiri = s[0][4], g["q"][-1][0][-1][4]
            davomi = boshi[:1].islower() and oxiri[-1] not in ".!?"
            oralgan = o[2] + (s[0][2] - s[0][0]) + 0.8 * H > max(ustun) and qadam < 1.9 * H
            if davomi or oralgan:
                g["q"].append((s, q, h))
                g["oraliq"] = qadam
                continue
        guruh.append({"q": [(s, q, h)], "oraliq": None})
    return [[x[0] for x in g["q"]] for g in guruh]


def _aniq(g, q):
    """Qator qutisini haqiqiy harf chegarasigacha aniqlash (g: kulrang surat)."""
    x1, y1, x2, y2 = q
    H, W = g.shape
    # tesseract ba'zan qutini bir necha piksel katta yoki kichik beradi
    a, c, d, e = max(x1 - 2, 0), max(y1 - 3, 0), min(x2 + 2, W), min(y2 + 3, H)
    z = g[c:e, a:d].astype(np.int16)
    if z.size == 0:
        return q
    farq = np.abs(z - np.median(z))
    kuch = farq.max()
    if kuch < 40:
        return q
    siyoh = farq > kuch * 0.45
    qator = siyoh.sum(axis=1)
    if qator.max() > 0.9 * siyoh.shape[1]:      # chiziq yoki tugma cheti aralashgan
        return q
    # harflar yadrosidan boshlab uzluksiz qatorlar: tagidagi chiziq va qo'shni yozuv kirmasin
    m = int(np.argmax(qator))
    t = b = m
    while t > 0 and qator[t - 1] > 0:
        t -= 1
    while b < len(qator) - 1 and qator[b + 1] > 0:
        b += 1
    if b - t < max(4, 0.3 * (y2 - y1)):
        return q
    xs = np.nonzero(siyoh[t:b + 1].any(axis=0))[0]
    return (a + int(xs[0]), c + t, a + int(xs[-1]) + 1, c + b + 1)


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

    # siyoh ulushi: asl yozuv qalinmi, joylash.tayyorla shu bilan solishtiradi
    a, c, d, e = b.qatorlar[0]
    rang = np.array(b.rang, int) - np.array(b.fon, int)
    if (kv := int((rang * rang).sum())) > 0:
        q = (img[c:e, a:d].astype(int) - np.array(b.fon, int)) @ rang / kv
        b.siyoh = float(np.clip(q, 0, 1).mean())

    b.chap, b.ong, b.past = x1, x2, y2
    if b.murakkab:
        return
    f = np.array(b.fon, int)

    def boshi(yol, oq):
        """Fondan farq qiladigan birinchi ustun/qatorgacha masofa."""
        d = np.abs(yol.astype(int) - f).max(axis=2)
        # yo aniq belgi, yo butun bo'y bo'ylab och chiziq (kartochka cheti)
        band = np.nonzero((d > 24).any(axis=oq) | ((d > 5).mean(axis=oq) > 0.8))[0]
        return int(band[0]) if len(band) else yol.shape[1 - oq]

    uz, h = max(x2 - x1, 160), y2 - y1
    o = boshi(img[y1:y2, x2 + 2:min(W, x2 + uz)], 0)
    l = boshi(img[y1:y2, max(0, x1 - uz):max(0, x1 - 2)][:, ::-1], 0)
    b.ong, b.chap = max(x2, x2 + 2 + o - 8), min(x1, x1 - 2 - l + 8)
    b.past = max(y2, y2 + 2 + boshi(img[y2 + 2:min(H, y2 + 6 * 24), x1:x2], 1) - 5)
    # ikki tomonda ham chegara bor va masofa teng: tugma yoki yorliq
    b.markaz = len(b.qatorlar) == 1 and 6 < o < uz - 4 and 6 < l < uz - 4 and abs(o - l) <= max(6, 0.35 * h)


def _tesseract(rasm, tillar, k, y0, sozlama=""):
    if k != 1:      # mayda interfeys matni kattalashtirilsa aniqroq o'qiladi
        rasm = rasm.resize((round(rasm.width * k), round(rasm.height * k)), Image.BICUBIC)
    d = pytesseract.image_to_data(rasm, lang=tillar, config=sozlama, output_type=pytesseract.Output.DICT)
    for c in ("left", "top", "width", "height"):
        d[c] = [round(v / k) for v in d[c]]
    d["top"] = [v + y0 for v in d["top"]]
    return d


def _tekisla(rasm):
    """Istalgan fondagi yozuvni oq fondagi qora yozuvga aylantirish.

    Tesseract butun suratga bitta yorug'lik chegarasini qo'llaydi: qora oynada va aralash fonda
    matnning yarmi yo'qolardi. Fon = atrofdagi mediana (kichraytirilgan suratda, tez).
    """
    kich = rasm.resize((max(rasm.width // 4, 1), max(rasm.height // 4, 1)), Image.NEAREST)
    fon = kich.filter(ImageFilter.MedianFilter(7)).resize(rasm.size, Image.NEAREST)
    farq = np.abs(np.asarray(rasm).astype(np.int16) - np.asarray(fon))
    return Image.fromarray((255 - np.minimum(farq * 2, 255)).astype(np.uint8))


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


def _qolganlar(g, out, tillar, k, kesik):
    """Tesseract tashlab ketgan yoki yomon o'qigan yozuvlar bitta suratga terilib, qayta o'qiladi.
    Yangilari qo'shilgan to'liq ro'yxatni qaytaradi."""
    oqilgan = np.zeros(g.shape, bool)
    for _, sozlar in out:
        if sum(s[5] for s in sozlar) < 80 * len(sozlar):
            continue            # shubhali o'qilgan: yana bir urinib ko'ramiz
        x1, y1, x2, y2 = _quti(sozlar)
        oqilgan[max(y1, 0):y2, max(x1, 0):x2] = True
    joy = [q for q in belgi.yozuvlar(g) if oqilgan[q[1]:q[3], q[0]:q[2]].mean() < 0.3]
    joy = sorted(joy, key=lambda q: q[0] - q[2])[:QOLGAN]
    if not joy:
        return out
    CH = 14         # har bir yozuv atrofidagi oq joy
    en = max(q[2] - q[0] for q in joy) + 2 * CH
    varaq = np.full((sum(q[3] - q[1] + CH for q in joy) + CH, en), 255, np.uint8)
    y, orin = CH, []
    for x1, y1, x2, y2 in joy:
        varaq[y:y + y2 - y1, CH:CH + x2 - x1] = g[y1:y2, x1:x2]
        orin.append((y - CH // 2, y + y2 - y1 + CH // 2, x1 - CH, y1 - y))
        y += y2 - y1 + CH
    d = _tesseract(Image.fromarray(varaq), tillar, k, 0, "--psm 6")
    yangi = []
    for _, sozlar in _bolaklar(d):
        q = _quti(sozlar)
        # bu joylarda rasm bo'lagi ham bo'lishi mumkin: faqat aniq o'qilgani olinadi
        if min(s[5] for s in sozlar) < 80:
            continue
        for i, (a, b, dx, dy) in enumerate(orin):
            if a <= (q[1] + q[3]) / 2 < b:
                s2 = [(s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy, *s[4:]) for s in sozlar]
                t = _quti(s2)
                if not kesik or (min(t[:2]) > 1 and t[2] < kesik[1] - 1 and t[3] < kesik[0] - 1):
                    yangi.append(((("q", i), 0), s2))
                break
    def ustida(s):
        a = _quti(s)
        for _, t in yangi:
            b = _quti(t)
            if a[0] < b[2] and b[0] < a[2] and b[1] < (a[1] + a[3]) / 2 < b[3]:
                return True
        return False

    return [x for x in out if not ustida(x[1])] + yangi


def _parallel(img, tillar, k, qism=False):
    """(qator bo'laklari [((bo'lak, blok, abzats), so'zlar)], ikonkalari yashirilgan kulrang surat)."""
    # kulrang: rangli suratda tesseract qora fondagi matnni tashlab ketadi
    # ikonkalar yashiriladi: harf deb o'qilmasin va yozuv balandligini buzmasin
    g = belgi.yashir(np.asarray(Image.fromarray(img).convert("L")), belgi.topish(img))
    kul = g
    g = belgi.ramkasiz(np.asarray(_tekisla(Image.fromarray(g))))
    rasm = Image.fromarray(g)
    n = _bolak_soni(g)
    chet = _kesimlar(g, n)

    def ish(i):
        # bo'laklar bir oz ustma-ust; qator markazi qaysi bo'lakda bo'lsa, o'sha oladi
        a, b = max(chet[i] - USTMA, 0), min(chet[i + 1] + USTMA, rasm.height)
        d = _tesseract(rasm.crop((0, a, rasm.width, b)), tillar, k, a)
        out = []
        for (blok, par), s in _bolaklar(d, img.shape if qism else None):
            q = _quti(s)
            if chet[i] <= (q[1] + q[3]) / 2 < chet[i + 1]:
                out.append((((i, blok), par), s))
        return out

    with ThreadPoolExecutor(n) as p:
        out = [x for q in p.map(ish, range(n)) for x in q]
    return _qolganlar(g, out, tillar, k, img.shape if qism else None), kul


def oqi(img, tillar, maqsad="uz", masshtab=1.5, qism=False):
    """img: RGB numpy massiv -> tarjima qilinadigan Blok ro'yxati. qism: img ekranning bir bo'lagi."""
    bolaklar, kul = _parallel(img, tillar, masshtab, qism)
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
        qutilar = [_aniq(kul, _quti(q)) for q in qatorlar]
        b = Blok(matn, qutilar, qatorlar, conf=conf)
        _ranglar(img, b)
        # rasm ustida faqat aniq o'qilgan jumla: logo va mayda suratlar o'z holicha qoladi
        if b.murakkab and (conf < 80 or len(sozlar) < 2):
            continue
        bloklar.append(b)
    return bloklar
