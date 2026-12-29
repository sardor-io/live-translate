"""Tarjimani asl matn ko'rinishida joylash: o'sha o'lcham, qalinlik, qator chizig'i."""
import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter

OLCHOV = 100            # shrift nisbatlari shu o'lchamda hisoblanadi
YAQIN = 0.10            # o'lchami shuncha farq qiladigan bloklar bir xil deb olinadi
OILALAR = ("Liberation Sans", "Roboto", "Open Sans", "Ubuntu", "DejaVu Sans", "Noto Serif",
           "Liberation Serif", "DejaVu Serif", "Noto Sans Mono", "Liberation Mono", "Hack")
SIQIQ = 80              # shrift shu foizgacha eniga siqiladi, bo'yi o'zgarmaydi


def _shrift(px, oila="", qalin=False, siqish=100):
    f = QFont(oila) if oila else QFont()
    f.setPixelSize(max(6, round(px)))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if qalin:
        f.setWeight(QFont.Weight.Bold)
    if siqish != 100:
        f.setStretch(int(siqish))
    return f


def _siyoh(matn, f, en, boy):
    """Matn qutisining qancha ulushi bo'yalishi (qalinlikni aniqlash uchun)."""
    t = QFontMetricsF(f).tightBoundingRect(matn)
    if t.width() < 1 or t.height() < 1:
        return 0.0
    im = QImage(max(1, round(en)), max(1, round(boy)), QImage.Format.Format_Grayscale8)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.scale(im.width() / t.width(), im.height() / t.height())
    p.setFont(f)
    p.setPen(QColor("white"))
    p.drawText(QPointF(-t.x(), -t.y()), matn)
    p.end()
    b = im.bits().asarray(im.sizeInBytes())
    a = np.frombuffer(b, np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width()]
    return float(a.mean()) / 255


def _olcham(b, fm):
    """(balandlik bo'yicha px, en bo'yicha px): shrift mos bo'lsa ikkalasi teng chiqadi."""
    boy, en, n = [], [], []
    for s, q in zip(b.sozlar, b.qatorlar):
        m = " ".join(x[4] for x in s)
        t = fm.tightBoundingRect(m)
        if t.height() > OLCHOV * 0.4 and t.width() > 0:
            boy.append(OLCHOV * (q[3] - q[1]) / t.height())
            en.append(OLCHOV * (q[2] - q[0]) / t.width())
            n.append(len(m))
    return (float(np.average(boy, weights=n)), float(np.average(en, weights=n))) if n else None


def _farq(sozlar, quti, fm):
    """Qator shu shriftdagidan qancha farq qiladi: so'zlar joylashuvi va harf bo'yi/eni nisbati."""
    x0, matn, bor, kerak = sozlar[0][0], "", [], []
    for s in sozlar:
        boshi = fm.horizontalAdvance(matn)
        matn += s[4]
        bor += [s[0] - x0, s[2] - x0]
        kerak += [boshi, fm.horizontalAdvance(matn)]
        matn += " "
    bor, kerak = np.array(bor, float), np.array(kerak)
    A = np.stack([kerak, np.ones(len(kerak))], 1)
    k, *_ = np.linalg.lstsq(A, bor, rcond=None)
    joy = np.sqrt(np.mean((A @ k - bor) ** 2)) / max(bor[-1], 1)
    t = fm.tightBoundingRect(" ".join(s[4] for s in sozlar))
    nisbat = np.log((quti[2] - quti[0]) / t.width() * t.height() / (quti[3] - quti[1]))
    return float(joy + 0.03 * abs(nisbat))      # bo'yda 1 px xato bo'ladi, shuning uchun vazni kichik


def shrift_tanla(bloklar):
    """Ekrandagi yozuvga eng o'xshash o'rnatilgan shrift.

    Asosan so'zlarning qatordagi joylashuvi solishtiriladi: mayda yozuvda ham aniq.
    """
    qatorlar = sorted(((q, k) for b in bloklar for q, k in zip(b.sozlar, b.qatorlar)
                       if len(q) >= 3), key=lambda x: x[1][0] - x[1][2])[:20]
    if len(qatorlar) < 4:       # qisqa yozuvlar shriftni ishonchli ajratmaydi
        return ""
    bor, eng = set(QFontDatabase.families()), None
    for oila in ["", *(o for o in OILALAR if o in bor)]:
        fmlar = [QFontMetricsF(_shrift(OLCHOV, oila, v)) for v in (False, True)]
        x = float(np.median([min(_farq(q, k, fm) for fm in fmlar) for q, k in qatorlar]))
        if oila == "":
            x *= 0.9            # teng bo'lsa tizim shrifti qoladi
        if eng is None or x < eng[0]:
            eng = (x, oila)
    return eng[1]


def tayyorla(bloklar, oila=""):
    """Asl shrift o'lchami va qalinligini aniqlab, o'xshash bloklarni tenglashtiradi.
    Ishlatiladigan shrift oilasini qaytaradi."""
    yangi = [b for b in bloklar if not b.olchandi]
    if not yangi:
        return bloklar[0].oila if bloklar else oila
    oila = oila or next((b.oila for b in bloklar if b.olchandi), None)
    if oila is None:
        oila = shrift_tanla(bloklar)
    for b in yangi:
        b.oila = oila
        o = _olcham(b, QFontMetricsF(_shrift(OLCHOV, oila)))
        if o is None:
            continue
        b.px = o[0]
        matn, (x1, y1, x2, y2) = " ".join(s[4] for s in b.sozlar[0]), b.qatorlar[0]
        oddiy, qalin = (_siyoh(matn, _shrift(b.px, oila, v), x2 - x1, y2 - y1) for v in (False, True))
        chegara = 0.8 if len(matn) > 5 else 1.0       # juda qisqa so'zda o'lchov ishonchsiz
        b.qalin = bool(b.siyoh > oddiy + (qalin - oddiy) * chegara and qalin > oddiy)
        # en bo'yicha o'lchov aniqroq (1 px xato uzun qatorda sezilmaydi); balandlik nazorat
        o = _olcham(b, QFontMetricsF(_shrift(OLCHOV, oila, b.qalin)))
        # quti faqat kattalashib ketishi mumkin (chiziq, ikonka qo'shilsa): katta farqda enga ishonamiz
        b.px = o[1] if o[0] > 1.25 * o[1] else min(max(o[1], o[0] * 0.9), o[0] * 1.1)
    # o'lchov xatosi tufayli 15/16/17 bo'lib qolgan bir xil yozuvlarni tenglashtirish
    guruh = []
    for b in sorted(bloklar, key=lambda b: b.px):
        if guruh and b.px <= guruh[-1][0].px * (1 + YAQIN):
            guruh[-1].append(b)
        else:
            guruh.append([b])
    for g in guruh:
        og = [len(b.matn) for b in g]
        tartib = np.repeat([b.px for b in g], og)
        for b in g:
            b.px, b.olchandi = float(np.median(tartib)), True
    return oila


def _orash(matn, fm, en):
    out = []
    for s in matn.split():
        if out and fm.horizontalAdvance(f"{out[-1]} {s}") <= en:
            out[-1] += " " + s
        else:
            out.append(s)
    return out or [""]


def _asoslar(b, k, oila):
    """Har bir asl qatorning asos chizig'i (y). Quti balandligi harflarga bog'liq: "g" pastga tushadi."""
    fm = QFontMetricsF(_shrift(b.px * k, oila, b.qalin))
    out = []
    for s, q in zip(b.sozlar, b.qatorlar):
        t = fm.tightBoundingRect(" ".join(x[4] for x in s))
        out.append((q[1] * k - t.top() + q[3] * k - t.bottom()) / 2)
    return out


def _tanla(b, k, oila, asoslar):
    """(shrift, metrika, qatorlar, qator oralig'i)."""
    x1, y1, x2, y2 = (v * k for v in b.quti)
    px, n = b.px * k, len(b.qatorlar)
    qadam = (asoslar[-1] - asoslar[0]) / (n - 1) if n > 1 else px * 1.3
    en = (b.ong * k - x1) if n == 1 else max(x2, min(b.ong * k, x2 + px)) - x1
    if n == 1 and b.markaz:
        en = (b.ong - b.chap) * k
    sigim = n + max(0, int(((b.past - b.quti[3]) * k + px * 0.2) // qadam))
    # tartib: aynan o'sha ko'rinish -> eniga siqish -> yangi qator -> eng oxiri kichraytirish
    urinish = [(1, 100, n), (1, 92, n), (1, 86, n), (1, 100, sigim), (1, SIQIQ, sigim)]
    urinish += [(m, SIQIQ, sigim) for m in (0.93, 0.86, 0.79, 0.72, 0.65, 0.58)]
    for m, siqish, chegara in urinish:
        f = _shrift(px * m, oila, b.qalin, siqish)
        fm = QFontMetricsF(f)
        q = _orash(b.tarjima, fm, en)
        if len(q) <= chegara and max(fm.horizontalAdvance(s) for s in q) <= en + 1:
            break
    return f, fm, q, qadam * m if m < 1 and len(q) > n else qadam


def chiz(p, bloklar, k, rejim="aralash"):
    """bloklar surat pikselida, k: surat pikseli -> ekran birligi."""
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    chizma = []
    for b in bloklar:
        oila = b.oila
        asoslar = _asoslar(b, k, oila)
        f, fm, qatorlar, qadam = _tanla(b, k, oila, asoslar)
        x1, y1, x2, y2 = (v * k for v in b.quti)
        r = [QRectF(q[0] * k, q[1] * k, (q[2] - q[0]) * k, (q[3] - q[1]) * k) for q in b.qatorlar]
        joy = []
        for i, s in enumerate(qatorlar):
            w, y = fm.horizontalAdvance(s), asoslar[0] + i * qadam
            x = (x1 + x2 - w) / 2 if b.markaz and len(b.qatorlar) == 1 else x1
            joy.append((QPointF(x, y), s))
            r.append(QRectF(x, y - fm.capHeight() * 1.1, w, fm.capHeight() * 1.1 + fm.descent() * 0.9))
        hammasi = r[0]
        for i in r[1:]:
            hammasi = hammasi.united(i)
        chizma.append((b, f, joy, hammasi.adjusted(-2, -2, 2, 2)))
    # avval hamma qoplama, keyin hamma matn: qo'shni qoplama yozuvni kesib qo'ymaydi
    for b, _, _, r in chizma:
        quti = rejim == "quticha" or (rejim == "aralash" and b.murakkab)
        if quti:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 225))
            p.drawRoundedRect(r.adjusted(-3, -1, 3, 1), 5, 5)
        else:
            p.fillRect(r, QColor(*b.fon))
    for b, f, joy, _ in chizma:
        quti = rejim == "quticha" or (rejim == "aralash" and b.murakkab)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255) if quti else QColor(*b.rang))
        for nuqta, s in joy:
            p.drawText(nuqta, s)
