"""Tarjima: kesh va xizmatlar zanjiri (birinchisi ishlamasa keyingisi)."""
import time
from collections import OrderedDict

from .. import filtr
from .royxat import TURLAR

KESH_CHEGARA = 5000


class Tarjimon:
    def __init__(self, cfg, ogohlantir=print):
        self.cfg, self.ogohlantir = cfg, ogohlantir
        self.kesh = OrderedDict()
        self.dam = {}               # xizmat nomi -> qachongacha chaqirilmaydi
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

    def tarjima(self, matnlar):
        """Har bir matn uchun tarjima yoki None (tarjima qilib bo'lmadi)."""
        natija = {}
        for i, b in enumerate(self.zanjir):
            for t in matnlar:
                if t not in natija and (k := self._kalit(b, t)) in self.kesh:
                    self.kesh.move_to_end(k)
                    natija[t] = self.kesh[k]
            yangi = [t for t in dict.fromkeys(matnlar) if t not in natija]
            if not yangi:
                break
            if time.monotonic() < self.dam.get(b.nom, 0):
                continue
            try:
                javob = b.translate(yangi)
                if len(javob) != len(yangi):
                    raise ValueError("qatorlar soni mos emas")
            except Exception as e:
                print(f"{b.nom} xatosi: {type(e).__name__}", flush=True)
                self.dam[b.nom] = time.monotonic() + b.dam(e)
                keyingi = self.zanjir[i + 1].nom if i + 1 < len(self.zanjir) else None
                self.ogohlantir(f"{b.nom}: {b.izoh(e)}" +
                                (f". {keyingi} ishlatiladi" if keyingi else ""))
                continue
            for t, j in zip(yangi, javob):
                if j:
                    natija[t] = self.kesh[self._kalit(b, t)] = j
            while len(self.kesh) > KESH_CHEGARA:
                self.kesh.popitem(last=False)
            break
        return [None if (j := natija.get(t)) is None or filtr.bir_xil(t, j) else j
                for t in matnlar]
