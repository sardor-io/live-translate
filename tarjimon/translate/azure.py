"""Azure Translator (Microsoft): rasmiy, tez, kalit bilan. Ko'p matn bitta so'rovda."""
import os
import threading

import requests

MANZIL = "https://api.cognitive.microsofttranslator.com"
CHEGARA_SONI, CHEGARA_BELGI = 900, 45000    # xizmat chegarasi: 1000 ta, 50 000 belgi


class Azure:
    nom = "Azure"

    def __init__(self, cfg):
        self.til, self.timeout = cfg.til, min(cfg.timeout, 5.0)
        self.asos = os.environ.get("AZURE_TRANSLATOR_URL", MANZIL)
        self.manzil = self.asos + "/translate"
        self.s = requests.Session()         # ulanish ochiq turadi: keyingi so'rovlar tezroq
        self.s.headers["Ocp-Apim-Subscription-Key"] = cfg.azure_kaliti
        if cfg.azure_region:
            self.s.headers["Ocp-Apim-Subscription-Region"] = cfg.azure_region

        # birinchi ulanish sekin (~2 s): uni OCR ketayotganda ochib qo'yamiz, matn yuborilmaydi
        threading.Thread(target=self._isit, daemon=True).start()

    def _isit(self):
        try:
            self.s.get(self.asos + "/languages", timeout=self.timeout,
                       params={"api-version": "3.0", "scope": "translation"})
        except requests.RequestException:
            pass

    def _sorov(self, qism):
        for urinish in (1, 2):
            try:
                r = self.s.post(self.manzil, params={"api-version": "3.0", "to": self.til},
                                json=[{"Text": t} for t in qism], timeout=self.timeout)
                if r.status_code < 500 or urinish == 2:
                    r.raise_for_status()
                    return [x["translations"][0]["text"].strip() for x in r.json()]
            except (requests.ConnectionError, requests.Timeout):
                if urinish == 2:
                    raise

    def translate(self, lines):
        out, qism, uzun = [], [], 0
        for t in lines:
            t = t[:CHEGARA_BELGI]
            if qism and (len(qism) >= CHEGARA_SONI or uzun + len(t) > CHEGARA_BELGI):
                out += self._sorov(qism)
                qism, uzun = [], 0
            qism.append(t)
            uzun += len(t)
        return out + (self._sorov(qism) if qism else [])

    def izoh(self, e):
        if isinstance(e, requests.HTTPError):
            k = e.response.status_code
            return {401: "kalit yoki region noto'g'ri", 403: "bepul limit tugagan yoki ruxsat yo'q",
                    429: "so'rovlar cheklangan"}.get(k, f"xizmat xatosi ({k})")
        if isinstance(e, requests.Timeout):
            return "javob kechikdi"
        if isinstance(e, requests.ConnectionError):
            return "internet aloqasi yo'q"
        return f"javob yaroqsiz ({type(e).__name__})"
