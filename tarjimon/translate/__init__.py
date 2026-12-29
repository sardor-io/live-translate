"""Tarjima: kesh, backend tanlash va zaxiraga o'tish."""
from collections import OrderedDict

from .. import filtr
from .azure import Azure
from .claude import Claude
from .google import Google

KESH_CHEGARA = 5000


def _qisqa(e):
    return type(e).__name__


class Tarjimon:
    def __init__(self, cfg, ogohlantir=print):
        self.cfg, self.ogohlantir = cfg, ogohlantir
        self.kesh = OrderedDict()
        google = Google(cfg.til)
        b = cfg.backend
        if b not in ("auto", "azure", "google", "claude"):
            raise SystemExit(f"Noma'lum backend: {b}")
        if b == "auto":
            b = "azure" if cfg.azure_kaliti else "claude" if cfg.kalit else "google"
        if b == "azure" and cfg.azure_kaliti:
            self.zanjir = [Azure(cfg), google]
        elif b == "claude" and cfg.kalit:
            self.zanjir = [Claude(cfg), google]
        else:
            if b != "google":
                ogohlantir(f"{b} kaliti kiritilmagan, Google ishlatiladi")
            self.zanjir = [google]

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
            try:
                javob = b.translate(yangi)
                if len(javob) != len(yangi):
                    raise ValueError("qatorlar soni mos emas")
            except Exception as e:
                print(f"{b.nom} xatosi: {_qisqa(e)}", flush=True)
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
