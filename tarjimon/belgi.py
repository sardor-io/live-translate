"""Ikonka va belgilarni topish: ular OCR'dan yashiriladi, aks holda "@", "W" kabi o'qiladi."""
import numpy as np

KICHIK, KATTA = 9, 100          # belgi tomoni, piksel
KESKIN = 28                     # chet hisoblanadigan rang farqi


def _qismlar(m):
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
    return q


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
    p = p.reshape(-1, 3).astype(float)
    chet = p - np.median(p, axis=0)
    kuch = (chet ** 2).sum(1)
    if kuch.max() < 900:
        return False
    v = np.linalg.svd(chet, full_matrices=False)[2][0]
    qoldiq = np.sqrt(np.maximum(kuch - (chet @ v) ** 2, 0))
    return bool((qoldiq > 32).mean() > 0.12)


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
        h = y2 - y1
        # o'ng tomondagi shu qatordagi yozuv
        o = yozuv[(yozuv[:, 0] >= x2) & (yozuv[:, 0] < x2 + 4 * h)
                  & (yozuv[:, 1] < y2) & (yozuv[:, 3] > y1)]
        belgi = False
        if len(o):
            oraliq = o[:, 0].min() - x2
            o = o[o[:, 0] < x2 + oraliq + 2.5 * h]
            # belgi yozuvdan ham yuqoriga, ham pastga chiqadi; bosh harf esa asos chizig'ida turadi
            belgi = oraliq >= max(3, 0.2 * h) and y1 < o[:, 1].min() and y2 > o[:, 3].max()
        if belgi or _rangli(img[y1:y2, x1:x2]):
            out.append((x1, y1, x2, y2))
    return out


def yashir(kul, qutilar):
    """Belgilarni atrofidagi fon bilan bo'yash (kulrang surat nusxasi)."""
    g = kul.copy()
    H, W = g.shape
    for x1, y1, x2, y2 in qutilar:
        a, b, c, d = max(x1 - 2, 0), max(y1 - 2, 0), min(x2 + 2, W), min(y2 + 2, H)
        chet = np.concatenate([kul[b, a:c], kul[d - 1, a:c], kul[b:d, a], kul[b:d, c - 1]])
        g[max(y1 - 1, 0):y2 + 1, max(x1 - 1, 0):x2 + 1] = np.median(chet)
    return g
