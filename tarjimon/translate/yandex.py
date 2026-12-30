"""Yandex Cloud Translate v2."""
from .http import HttpXizmat


class Yandex(HttpXizmat):
    nom = "Yandex"
    url = "https://translate.api.cloud.yandex.net/translate/v2/translate"
    chegara_soni, chegara_belgi = 500, 9500

    def sarlavha(self):
        return {"Authorization": f"Api-Key {self.soz.get('kalit', '')}"}

    def sorov(self, qism):
        tana = {"texts": qism, "targetLanguageCode": self.til, "format": "PLAIN_TEXT"}
        if self.manba:
            tana["sourceLanguageCode"] = self.manba
        if self.soz.get("papka"):
            tana["folderId"] = self.soz["papka"]
        return None, tana

    def javob(self, j):
        return [x["text"] for x in j["translations"]]
