"""Suratdan matn bloklarini (abzatslarni) joylashuvi va ranglari bilan ajratish."""
import os
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pytesseract
from PIL import Image, ImageFilter

from . import belgi, filtr

SOZ_CONF = 50
SHOVQIN = 15
BOLAK = max(1, min(4, (os.cpu_count() or 2) // 2))   # parallel tesseract jarayonlari
KESH = 4000                                          # eslab qolinadigan qatorlar
SHUBHALI = 75                                        # so'z ishonchi bundan past bo'lsa qayta o'qiladi
QOLGAN = 60                                          # qayta o'qiladigan qatorlar chegarasi
QATOR_CHEGARA = 400                                  # fotosuratda soxta qatorlar ko'payib ketmasin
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
        self.sozlar = [_sur(q, dx, dy) for q in self.sozlar]
        self.chap, self.ong, self.past = self.chap + dx, self.ong + dx, self.past + dy
        self.__post_init__()


_YAKKA = set("aioAIO") | set("авикосуяоАВИКОСУЯ")      # bir harfli haqiqiy so'zlar


_OXSHASH = dict(zip("авеикмнорстухАВЕКМНОРСТХУ", "aBeukmhopctyxABEKMHOPCTXY")) | {"с": "c", "т": "m"}


def _kirill(t):
    """Yozuvning ko'p harfi kirillchami."""
    harf = [c for c in t if c.isalpha()]
    return sum("\u0400" <= c <= "\u04ff" for c in harf) * 2 > len(harf)


def _alifbo(sozlar, lotin=False):
    """Lotincha qatorda kirillcha o'qilgan "а", "о" kabi bir xil ko'rinishli so'zlarni tuzatish."""
    if not lotin and (len(sozlar) < 2 or _kirill(" ".join(s[4] for s in sozlar))):
        return sozlar
    return [(*s[:4], "".join(_OXSHASH[c] for c in s[4]), *s[5:])
            if s[4] and all(c in "аеорстухАВЕКМНОРСТХУ" for c in s[4]) else s for s in sozlar]


def _chet_tozala(sozlar):
    """Qator chetidagi ikonka qoldiqlarini tashlash: "= =", "№", "ЕЁ Keyboard", "Q Search"."""
    while sozlar and not any(c.isalnum() for c in sozlar[-1][4]):
        sozlar = sozlar[:-1]
    while sozlar:
        s, qolgan = sozlar[0], sozlar[1:]
        harf = [c for c in s[4] if c.isalnum()]
        if harf:
            if (not qolgan or len(harf) > 2 or len(s[4]) > 3 or s[4].strip(".,:)(").isdigit()
                    or (s[4][0].isdigit() and s[5] > 85)):
                break
            h = float(np.median([x[3] - x[1] for x in qolgan]))
            boshqa = _kirill(s[4]) != _kirill(" ".join(x[4] for x in qolgan))
            yakka = len(harf) == 1 and harf[0] not in _YAKKA     # "Q Search", "3% Settings"
            uzoq = qolgan[0][0] - s[2] > 0.7 * h        # oddiy so'z oralig'idan keng
            if not (boshqa or yakka or uzoq):
                break
        sozlar = qolgan
    if sozlar and (t := sozlar[-1][4])[-1] in "]|)" and not any(c in s[4] for s in sozlar for c in "[|("):
        sozlar = [*sozlar[:-1], (*sozlar[-1][:4], t[:-1], sozlar[-1][5])]      # tugma cheti
    return sozlar


def _bolaklar(d):
    """Tesseract so'zlari -> qator bo'laklari (ustun/menyu oralig'ida bo'linadi)."""
    qatorlar = {}
    for i, w in enumerate(d["text"]):
        if w.strip() and float(d["conf"][i]) > SHOVQIN:
            k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            x, y = d["left"][i], d["top"][i]
            qatorlar.setdefault(k, []).append(
                (x, y, x + d["width"][i], y + d["height"][i], w, float(d["conf"][i])))
    out = []
    for sozlar in qatorlar.values():
        # noaniq so'z faqat gap o'rtasida qoldiriladi: tashlansa gap ikkiga bo'linardi
        while sozlar and sozlar[0][5] <= SOZ_CONF:
            sozlar = sozlar[1:]
        while sozlar and sozlar[-1][5] <= SOZ_CONF:
            sozlar = sozlar[:-1]
        if not sozlar:
            continue

        h = float(np.median([s[3] - s[1] for s in sozlar]))
        joriy = [sozlar[0]]
        for s in sozlar[1:]:
            if s[0] - joriy[-1][2] > 2.3 * h:
                out.append(joriy)
                joriy = []
            joriy.append(s)
        out.append(joriy)
    return [t for s in out if (t := _chet_tozala(_alifbo(s)))]


def _quti(sozlar):
    return (min(s[0] for s in sozlar), min(s[1] for s in sozlar),
            max(s[2] for s in sozlar), max(s[3] for s in sozlar))


def _yigish(bolaklar):
    """Ketma-ket qatorlarni abzatsga birlashtirish.

    Ustunlar aralash kelishi mumkin, shuning uchun qator chap cheti mos eng yaqin guruhga
    solishtiriladi. Menyu va ro'yxat bandlari alohida qoladi: keyingi qator kichik harfdan
    boshlansa yoki oldingi qator to'lib o'ralgan bo'lsagina davomi hisoblanadi.
    """
    q_h = [(s, _quti(s), float(np.median([w[3] - w[1] for w in s]))) for s in bolaklar]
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


def _tesseract(rasm, tillar, k):
    if k != 1:      # mayda interfeys matni kattalashtirilsa aniqroq o'qiladi
        rasm = rasm.resize((round(rasm.width * k), round(rasm.height * k)), Image.BICUBIC)
    d = pytesseract.image_to_data(rasm, lang=tillar, config="--psm 6",
                                  output_type=pytesseract.Output.DICT)
    for c in ("left", "top", "width", "height"):
        d[c] = [round(v / k) for v in d[c]]
    return d


def _tekisla(rasm):
    """Istalgan fondagi yozuvni oq fondagi qora yozuvga aylantirish.

    Tesseract butun suratga bitta yorug'lik chegarasini qo'llaydi: qora oynada va aralash fonda
    matnning yarmi yo'qolardi. Fon = atrofdagi mediana (kichraytirilgan suratda, tez).
    """
    kich = rasm.resize((max(rasm.width // 4, 1), max(rasm.height // 4, 1)), Image.NEAREST)
    fon = kich.filter(ImageFilter.MedianFilter(7))
    g = np.asarray(rasm)

    def ayirma(f):
        f = np.asarray(f.resize(rasm.size, Image.NEAREST))
        return np.maximum(g, f) - np.minimum(g, f)      # uint8'da: tez

    farq = ayirma(fon)
    # quti chetida taxminiy fon bir necha piksel siljiydi va soxta "yozuv" qoladi: bunday
    # piksel qo'shni fonlardan biriga teng bo'ladi
    for f in (ImageFilter.MinFilter(3), ImageFilter.MaxFilter(3)):
        np.minimum(farq, ayirma(fon.filter(f)), out=farq)
    return Image.fromarray(255 - np.minimum(farq, 127) * 2)


def _sur(sozlar, dx, dy):
    return [(s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy, *s[4:]) for s in sozlar]


def _varaq(g, qatorlar, tillar, k, boy=0):
    """Qatorlarni bitta varaqqa ustma-ust terib o'qish: ([(qator, so'zlar)], shubhali qatorlar).

    k: kattalashtirish; boy berilsa har qator shu balandlikka keltiriladi.
    """
    CH = 12 if not boy else 16
    qism, orin, y = [], [], CH
    for q in qatorlar:
        x1, y1, x2, y2 = q
        r = Image.fromarray(g[y1:y2, x1:x2])
        m = min(max(boy / (y2 - y1), 0.7), 2.2) if boy else 1
        if m != 1:
            r = r.resize((max(round(r.width * m), 1), max(round(r.height * m), 1)), Image.BICUBIC)
        qism.append((r, y))
        orin.append((y - CH / 2, y + r.height + CH / 2, y, m, q))
        y += r.height + CH
    varaq = Image.new("L", (max(r.width for r, _ in qism) + 2 * CH, y), 255)
    for r, t in qism:
        varaq.paste(r, (CH, t))
    d = _tesseract(varaq, tillar, 1 if boy else k)
    out, shubha = [], {q for *_, q in orin}
    aniq = {}
    for w, c, t, h in zip(d["text"], d["conf"], d["top"], d["height"]):
        if any(x.isalnum() for x in w):
            for t1, t2, _, _, q in orin:
                if t1 <= t + h / 2 < t2:
                    aniq[q] = min(aniq.get(q, 100), float(c))
                    break
    shubha -= {q for q, c in aniq.items() if c >= SHUBHALI}
    for sozlar in _bolaklar(d):
        a = _quti(sozlar)
        for t1, t2, t, m, q in orin:
            if t1 <= (a[1] + a[3]) / 2 < t2:
                out.append((q, [(round((s[0] - CH) / m) + q[0], round((s[1] - t) / m) + q[1],
                                 round((s[2] - CH) / m) + q[0], round((s[3] - t) / m) + q[1], *s[4:])
                                for s in sozlar]))
                break
    return out, shubha


_kesh = OrderedDict()       # qator surati -> so'zlari (faqat xotirada, diskka yozilmaydi)


def _taqsim(qatorlar, hajm):
    """Qatorlarni (uzunidan boshlab) teng yukli varaqlarga bo'lish: hammasi bir vaqtda tugasin."""
    n = max(1, min(BOLAK, round(sum(q[2] - q[0] + 120 for q in qatorlar) / hajm)))
    varaqlar, tola = [[] for _ in range(n)], [0] * n
    for q in qatorlar:
        i = tola.index(min(tola))
        varaqlar[i].append(q)
        tola[i] += q[2] - q[0] + 120
    return [v for v in varaqlar if v]


def _oqish(img, tillar, k, qism=False, maqsad=""):
    """(o'qilgan qatorlar, ikonkalari yashirilgan kulrang surat).

    Qatorlarni o'zimiz topib, ixcham varaqlarda parallel o'qitamiz: sahifa tuzilishini
    tesseract'ning o'zi tahlil qilganidan ikki baravar tez va yozuv tushib qolmaydi.
    """
    # ikonkalar yashiriladi: harf deb o'qilmasin va yozuv balandligini buzmasin
    kul = belgi.yashir(np.asarray(Image.fromarray(img).convert("L")), belgi.topish(img))
    g = belgi.ramkasiz(np.asarray(_tekisla(Image.fromarray(kul))))
    qatorlar = sorted(belgi.yozuvlar(g), key=lambda q: q[0] - q[2])[:QATOR_CHEGARA]
    if not qatorlar:
        return [], kul
    # aylantirilganda ko'p qator o'sha-o'sha qoladi: ular qayta o'qilmaydi
    kalit = {q: (tillar, k, maqsad == "uz", q[2] - q[0], hash(kul[q[1]:q[3], q[0]:q[2]].tobytes())) for q in qatorlar}
    tayyor = []
    for q in qatorlar:
        if kalit[q] in _kesh:
            _kesh.move_to_end(kalit[q])
            tayyor += [(q, _sur(s, q[0], q[1])) for s in _kesh[kalit[q]]]
    qatorlar = [q for q in qatorlar if kalit[q] not in _kesh]
    with ThreadPoolExecutor(BOLAK) as p:
        out, shubha = [], set()
        for a, b in p.map(lambda v: _varaq(g, v, tillar, k), _taqsim(qatorlar, 1500)):
            out += a
            shubha |= b
        # o'qilmagan yoki shubhali qatorlar boshqa o'lchamda yana bir marta
        def ball(qismlar):      # ko'proq harfni ishonchliroq o'qigani yutadi
            return sum((x[5] - SOZ_CONF) * len(x[4]) for s in qismlar for x in s)

        # o'zbekcha qator baribir tarjima qilinmaydi
        if maqsad == "uz":
            matn = {}
            for q, s in out:
                matn[q] = matn.get(q, "") + " " + " ".join(x[4] for x in s)
            shubha -= {q for q, m in matn.items() if filtr.ozbekcha(m)}
        yomon = [q for q in qatorlar if q in shubha and q[2] - q[0] >= 16][:QOLGAN]
        if yomon:
            qayta = {}
            for v, _ in p.map(lambda v: _varaq(g, v, tillar, k, 36), _taqsim(yomon, 600)):
                for q, s in v:
                    qayta.setdefault(q, []).append(s)
            for q, yangi in qayta.items():
                if ball(yangi) > ball(s for t, s in out if t == q):
                    out = [x for x in out if x[0] != q] + [(q, s) for s in yangi]
    for q in qatorlar:
        _kesh[kalit[q]] = [_sur(s, -q[0], -q[1]) for t, s in out if t == q]
    while len(_kesh) > KESH:
        _kesh.popitem(last=False)
    sozlar = [s for _, s in tayyor + out]
    # lotincha sahifadagi yakka "Ноте" aslida "Home"
    if not _kirill(" ".join(x[4] for s in sozlar for x in s)):
        sozlar = [_alifbo(s, True) for s in sozlar]
    if qism:        # surat chetida yarmi kesilgan so'zlar tashlanadi
        H, W = g.shape
        sozlar = [t for s in sozlar if (t := [x for x in s if min(x[:2]) > 1 and x[2] < W - 1 and x[3] < H - 1])]
    return sozlar, kul


def oqi(img, tillar, maqsad="uz", masshtab=1.5, qism=False):
    """img: RGB numpy massiv -> tarjima qilinadigan Blok ro'yxati. qism: img ekranning bir bo'lagi."""
    qatorlar_, kul = _oqish(img, tillar, masshtab, qism, maqsad)
    bloklar = []
    for qatorlar in _yigish(qatorlar_):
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
