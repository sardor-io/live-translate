"""DeepL API v2. Bepul tarif kaliti ":fx" bilan tugaydi va alohida manzilda ishlaydi."""
import requests

from .http import HttpXizmat


class DeepL(HttpXizmat):
    nom = "DeepL"
    chegara_soni, chegara_belgi = 50, 9000

    def __init__(self, cfg, soz):
        bepul = soz.get("kalit", "").endswith(":fx")
        self.url = f"https://api{'-free' if bepul else ''}.deepl.com/v2/translate"
        super().__init__(cfg, soz)

    def sarlavha(self):
        return {"Authorization": f"DeepL-Auth-Key {self.soz.get('kalit', '')}"}

    def sorov(self, qism):
        return None, {"text": qism, "target_lang": {"en": "EN-US"}.get(self.til, self.til.upper()),
                      **({"source_lang": self.manba.upper()} if self.manba else {})}

    def javob(self, j):
        return [x["text"] for x in j["translations"]]

    def izoh(self, e):
        if isinstance(e, requests.HTTPError):
            k = e.response.status_code
            if k in (400, 456):
                return "oylik limit tugagan" if k == 456 else "bu tilga tarjima qilmaydi"
            if k == 403:
                return "kalit noto'g'ri"
        return super().izoh(e)
