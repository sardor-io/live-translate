"""Ikonka va belgilarni topish: ular OCR'dan yashiriladi, aks holda "@", "W" kabi o'qiladi."""
import numpy as np

KICHIK, KATTA = 9, 100          # belgi tomoni, piksel
KESKIN = 28                     # chet hisoblanadigan rang farqi


def _qismlar(m, bolak=False):
    """Bog'langan sohalar qutilari [(x1, y1, x2, y2)] (qator bo'laklari + union-find)."""
    H, W = m.shape
    z = np.zeros((H, W + 2), np.int8)
    z[:, 1:-1] = m
    d = np.diff(z, axis=1)
    y, a = np.nonzero(d == 1)
    b = np.nonzero(d == -1)[1]
    n = len(y)
    if not n:
        return np.zeros((0, 4), int)
    # har bir bo'lakning keyingi qatordagi unga tegib turgan bo'laklari
    K = W + 2
    past = np.searchsorted(y * K + b, (y + 1) * K + a, side="right")
    oxir = np.searchsorted(y * K + a, (y + 1) * K + b, side="left")
    ota = list(range(n))

    def ildiz(i):
        while ota[i] != i:
            ota[i] = ota[ota[i]]
            i = ota[i]
        return i

    for i in np.nonzero(oxir > past)[0].tolist():
        for j in range(past[i], oxir[i]):
            p, q = ildiz(i), ildiz(j)
            if p != q:
                ota[max(p, q)] = min(p, q)
    r = np.array([ildiz(i) for i in range(n)])
    _, r = np.unique(r, return_inverse=True)
    k = r.max() + 1
    q = np.stack([np.full(k, W), np.full(k, H), np.zeros(k, int), np.zeros(k, int)], 1)
    np.minimum.at(q[:, 0], r, a)
    np.minimum.at(q[:, 1], r, y)
    np.maximum.at(q[:, 2], r, b)
    np.maximum.at(q[:, 3], r, y + 1)
    return (q, r, y, a, b) if bolak else q


def _kengay(m, n, oq):
    """Maskani n piksel o'ngga/pastga cho'zish: yaqin harflar qo'shiladi."""
    out = m.copy()
    for i in range(1, n + 1):
        if oq:
            out[:, i:] |= m[:, :-i]
        else:
            out[i:] |= m[:-i]
    return out


def _rangli(p):
    """Bir necha rangdan iborat (matn esa fon -> bitta rang chizig'ida yotadi)."""
    p = p.astype(float)
    # LCD tekislash harf chetini qizil/ko'k qiladi: qo'shni piksellar bilan o'rtachalansa yo'qoladi
    p = sum(p[:, i:p.shape[1] - 4 + i] for i in range(5)).reshape(-1, 3) / 5
    chet = p - np.median(p, axis=0)
    kuch = (chet ** 2).sum(1)
    if kuch.max() < 900:
        return False
    v = np.linalg.svd(chet, full_matrices=False)[2][0]
    qoldiq = np.sqrt(np.maximum(kuch - (chet @ v) ** 2, 0))
    return bool((qoldiq > 32).mean() > 0.12)


def _tola(p, tashqi):
    """Ichi to'la yirik shakl bormi: harflar ingichka chiziqlardan iborat, unda bunday joy yo'q."""
    g = p.astype(int).sum(axis=2)
    # fon keng atrofdan olinadi: yirik "o" teshigi atrofida faqat harfning o'zi bor
    farq = np.abs(g - np.median(tashqi.astype(int).sum(axis=2)))
    n = max(5, int(0.5 * len(g)))
    if farq.max() < 90 or min(g.shape) <= n:
        return False
    s = np.pad((farq > farq.max() * 0.5).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return bool((s[n:, n:] - s[:-n, n:] - s[n:, :-n] + s[:-n, :-n] == n * n).any())


def _qatorda(yozuv, x1, y1, x2, y2):
    """Yonidagi so'z bilan bir chiziqda va bir bo'yda: demak bu ham so'z."""
    h = y2 - y1
    yon = yozuv[(yozuv[:, 0] < x2 + h) & (yozuv[:, 2] > x1 - h) & (yozuv[:, 1] < y2) & (yozuv[:, 3] > y1)
                & ((yozuv[:, 0] >= x2) | (yozuv[:, 2] <= x1))]
    boy = yon[:, 3] - yon[:, 1]
    chiziq = np.minimum(np.abs(yon[:, 3] - y2), np.abs(yon[:, 1] - y1)) <= 1 + 0.05 * h
    return bool((chiziq & (h <= 1.15 * boy + 1) & (boy < 3 * h)).any())


def topish(img):
    """Ikonkalar qutilari [(x1, y1, x2, y2)]."""
    a = img.astype(np.int16)
    m = np.zeros(img.shape[:2], bool)
    m[:, 1:] |= np.abs(np.diff(a, axis=1)).max(2) > KESKIN
    m[1:] |= np.abs(np.diff(a, axis=0)).max(2) > KESKIN
    q = _qismlar(_kengay(_kengay(m, 2, True), 2, False))
    q[:, 2] -= 2
    q[:, 3] -= 2
    en, boy = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]
    nomzod = ((en >= KICHIK) & (boy >= KICHIK) & (en <= KATTA) & (boy <= KATTA)
              & (en < 2.2 * boy) & (boy < 1.8 * en))
    yozuv = q[(boy >= 5) & (boy <= KATTA) & (en >= 3)]
    out = []
    for x1, y1, x2, y2 in q[nomzod].tolist():
        h, w = y2 - y1, x2 - x1
        # yirik "o" harfining ichki teshigi: o'zidan biroz katta shakl ichida yotadi
        if ((q[:, 0] < x1) & (q[:, 1] < y1) & (q[:, 2] > x2) & (q[:, 3] > y2)
                & (en < 3 * w) & (boy < 3 * h)).any():
            continue
        # o'ng tomondagi shu qatordagi yozuv
        o = yozuv[(yozuv[:, 0] >= x2) & (yozuv[:, 0] < x2 + 4 * h)
                  & (yozuv[:, 1] < y2) & (yozuv[:, 3] > y1)]
        belgi = False
        if len(o):
            oraliq = o[:, 0].min() - x2
            o = o[o[:, 0] < x2 + oraliq + 2.5 * h]
            # belgi yozuvdan ham yuqoriga, ham pastga chiqadi; bosh harf esa asos chizig'ida turadi
            # (a, o, s kabi dumaloq harflar ham qo'shnisidan 1 px chiqadi, shuning uchun zaxira bor)
            chiqiq = min(o[:, 1].min() - y1, y2 - o[:, 3].max())
            belgi = oraliq >= max(3, 0.2 * h) and chiqiq >= max(2, int(0.1 * h))
        p = img[y1:y2, x1:x2]
        tashqi = img[max(y1 - h, 0):y2 + h, max(x1 - h, 0):x2 + h]
        if belgi or (((h >= 14 and _tola(p, tashqi)) or _rangli(p)) and not _qatorda(yozuv, x1, y1, x2, y2)):
            out.append((x1, y1, x2, y2))
    return out


def ramkasiz(g):
    """Tekislangan suratdan (qora yozuv, oq fon) tugma ramkalari va uzun chiziqlarni o'chirish.

    Ramka ichidagi yozuvni tesseract ko'pincha rasm deb o'tkazib yuboradi.
    """
    m = g < 190
    if not m.any():
        return g
    q, r, y, a, b = _qismlar(m, True)
    en, boy = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]
    siyoh = np.bincount(r, b - a)
    chiziq = ((boy <= 3) & (en > 60)) | ((en <= 3) & (boy > 60))
    ramka = np.zeros(len(q), bool)
    for i in np.nonzero((en >= 30) & (boy >= 18) & (siyoh < 0.4 * en * boy))[0]:
        x1, y1, x2, y2 = q[i]
        ichida = (q[:, 0] > x1) & (q[:, 1] > y1) & (q[:, 2] < x2) & (q[:, 3] < y2) & (boy >= 6)
        ramka[i] = ichida.sum() >= 2
    ochir = (chiziq | ramka)[r]
    if not ochir.any():
        return g
    g = g.copy()
    for i, j, k in zip(y[ochir].tolist(), a[ochir].tolist(), b[ochir].tolist()):
        g[i, max(j - 1, 0):k + 1] = 255
    return g


def yozuvlar(g):
    """Tekislangan suratdagi yozuvga o'xshash qatorlar [(x1, y1, x2, y2)]."""
    m = g < 170
    q = _qismlar(_kengay(_kengay(m, 8, True), 2, False))
    q[:, 2] -= 8
    q[:, 3] -= 2
    en, boy = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]
    q = q[(boy >= 7) & (boy <= 60) & (en >= 16) & (en > 1.3 * boy)]
    return [t for t in q.tolist() if 0.08 < m[t[1]:t[3], t[0]:t[2]].mean() < 0.65]


def yashir(kul, qutilar):
    """Belgilarni atrofidagi fon bilan bo'yash (kulrang surat nusxasi)."""
    g = kul.copy()
    H, W = g.shape
    for x1, y1, x2, y2 in qutilar:
        a, b, c, d = max(x1 - 2, 0), max(y1 - 2, 0), min(x2 + 2, W), min(y2 + 2, H)
        chet = np.concatenate([kul[b, a:c], kul[d - 1, a:c], kul[b:d, a], kul[b:d, c - 1]])
        g[max(y1 - 1, 0):y2 + 1, max(x1 - 1, 0):x2 + 1] = np.median(chet)
    return g
