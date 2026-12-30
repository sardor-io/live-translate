"""Google Cloud Translation v2: rasmiy, kalit bilan."""
from .http import HttpXizmat


class GoogleCloud(HttpXizmat):
    nom = "Google Cloud"
    url = "https://translation.googleapis.com/language/translate/v2"
    chegara_soni, chegara_belgi = 120, 25000

    def sarlavha(self):
        return {"X-goog-api-key": self.soz.get("kalit", "")}

    def sorov(self, qism):
        return None, {"q": qism, "target": self.til, "format": "text", **({"source": self.manba} if self.manba else {})}

    def javob(self, j):
        return [x["translatedText"] for x in j["data"]["translations"]]
