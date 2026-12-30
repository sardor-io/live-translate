"""Tarjima: kesh va xizmatlar zanjiri (birinchisi ishlamasa keyingisi)."""
import time
from collections import OrderedDict

from .. import filtr, lugat
from .royxat import TURLAR

KESH_CHEGARA = 5000


class Tarjimon:
    def __init__(self, cfg, ogohlantir=print):
        self.cfg, self.ogohlantir = cfg, ogohlantir
        self.kesh = OrderedDict()
        self.dam = {}               # xizmat nomi -> qachongacha chaqirilmaydi
        self.qoldi = []             # oxirgi chaqiruvda tarjima bo'lmagan matnlar
        self.xato = ""              # oxirgi muvaffaqiyatsizlik sababi (panel uchun)
        self.zanjir = []
        for x in cfg.xizmatlar:
            t = TURLAR.get(x.get("tur"))
            if t is None:
                ogohlantir(f"Noma'lum xizmat: {x.get('tur')}")
            elif x.get("yoqilgan", True):
                if t.toliq(x):
                    self.zanjir.append(t.yarat(cfg, x))
                else:
                    ogohlantir(f"{t.nom}: kalit kiritilmagan")
        if not self.zanjir:
            ogohlantir("Birorta tarjima xizmati yoqilmagan. Sozlamalarni oching")

    def _kalit(self, b, t):
        return (b.nom, self.cfg.til, t)

    def tarjima(self, matnlar, har=lambda matn, tarjima: None, bekor=None):
        """Har bir matn uchun tarjima yoki None (tarjima qilib bo'lmadi).

        har(matn, tarjima) har bir matn tayyor bo'lishi bilan chaqiriladi (istalgan oqimdan).
        bekor o'rnatilsa, hali yuborilmagan so'rovlar yuborilmaydi.
        """
        natija = {}
        self.xato = "" if self.zanjir else "tarjima xizmati yoqilmagan"

        def tayyor(b, t, j):
            if j:
                natija[t] = self.kesh[self._kalit(b, t)] = j
                if not filtr.bir_xil(t, j):
                    har(t, j)

        for t in dict.fromkeys(matnlar):        # tayyor yozuvlar: darhol va limitsiz
            if j := lugat.top(t, self.cfg.til):
                natija[t] = j
                if not filtr.bir_xil(t, j):
                    har(t, j)

        for i, b in enumerate(self.zanjir):
            for t in matnlar:
                if t not in natija and (k := self._kalit(b, t)) in self.kesh:
                    self.kesh.move_to_end(k)
                    tayyor(b, t, self.kesh[k])
            yangi = [t for t in dict.fromkeys(matnlar) if t not in natija]
            if not yangi or (bekor and bekor.is_set()):
                break
            if time.monotonic() < self.dam.get(b.nom, 0):
                self.xato = self.xato or f"{b.nom} vaqtincha cheklangan"
                continue
            try:
                if getattr(b, "birma_bir", False):
                    javob = b.translate(yangi, lambda t, j, b=b: tayyor(b, t, j), bekor)
                else:
                    javob = b.translate(yangi)
                if len(javob) != len(yangi):
                    raise ValueError("qatorlar soni mos emas")
            except Exception as e:
                print(f"{b.nom} xatosi: {type(e).__name__}", flush=True)
                self.xato = f"{b.nom}: {b.izoh(e)}"
                self.dam[b.nom] = time.monotonic() + b.dam(e)
                keyingi = self.zanjir[i + 1].nom if i + 1 < len(self.zanjir) else None
                self.ogohlantir(f"{b.nom}: {b.izoh(e)}" +
                                (f". {keyingi} ishlatiladi" if keyingi else ""))
                continue
            for t, j in zip(yangi, javob):
                if t not in natija:
                    tayyor(b, t, j)
            while len(self.kesh) > KESH_CHEGARA:
                self.kesh.popitem(last=False)
            break
        self.qoldi = [t for t in dict.fromkeys(matnlar) if t not in natija]
        return [None if (j := natija.get(t)) is None or filtr.bir_xil(t, j) else j
                for t in matnlar]
