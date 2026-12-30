"""Kalitli HTTP xizmatlar uchun umumiy asos: ulanish, bo'laklash, qayta urinish, xato izohi."""
import os
import threading

import requests


class HttpXizmat:
    nom, url, isitish = "", "", ""
    chegara_soni, chegara_belgi = 100, 9000

    def __init__(self, cfg, soz):
        self.manba = getattr(cfg, "manba", "")     # asl matn tili, bo'sh: xizmat o'zi aniqlaydi
        self.til, self.timeout, self.soz = cfg.til, min(cfg.timeout, 5.0), soz
        self.url = os.environ.get(f"TARJIMON_URL_{type(self).__name__.upper()}", self.url)
        self.s = requests.Session()         # ulanish ochiq turadi: keyingi so'rovlar tezroq
        self.s.headers.update(self.sarlavha())
        # birinchi ulanish sekin (~2 s): uni OCR ketayotganda ochib qo'yamiz, matn yuborilmaydi
        threading.Thread(target=self._isit, daemon=True).start()

    # --- har bir xizmat o'zi to'ldiradi ---
    def sarlavha(self):
        return {}

    def sorov(self, qism):
        """(params, json)"""
        raise NotImplementedError

    def javob(self, j):
        raise NotImplementedError

    # --- umumiy ---
    def _isit(self):
        try:
            self.s.head(self.url, timeout=self.timeout)
        except requests.RequestException:
            pass

    def _yubor(self, qism):
        params, tana = self.sorov(qism)
        for urinish in (1, 2):
            try:
                r = self.s.post(self.url, params=params, json=tana, timeout=self.timeout)
                if r.status_code < 500 or urinish == 2:
                    r.raise_for_status()
                    return [t.strip() for t in self.javob(r.json())]
            except (requests.ConnectionError, requests.Timeout):
                if urinish == 2:
                    raise

    def translate(self, lines):
        out, qism, uzun = [], [], 0
        for t in lines:
            t = t[:self.chegara_belgi]
            if qism and (len(qism) >= self.chegara_soni or uzun + len(t) > self.chegara_belgi):
                out += self._yubor(qism)
                qism, uzun = [], 0
            qism.append(t)
            uzun += len(t)
        return out + (self._yubor(qism) if qism else [])

    def izoh(self, e):
        if isinstance(e, requests.HTTPError):
            k = e.response.status_code
            return {400: "so'rov rad etildi, kalitni tekshiring", 401: "kalit noto'g'ri",
                    403: "ruxsat yo'q yoki limit tugagan",
                    429: "so'rovlar cheklangan"}.get(k, f"xizmat xatosi ({k})")
        if isinstance(e, requests.Timeout):
            return "javob kechikdi"
        if isinstance(e, requests.ConnectionError):
            return "internet aloqasi yo'q"
        return f"javob yaroqsiz ({type(e).__name__})"

    def dam(self, e):
        """Xatodan keyin necha soniya bu xizmatni bezovta qilmaslik."""
        return 600 if isinstance(e, requests.HTTPError) and e.response.status_code < 500 else 20
