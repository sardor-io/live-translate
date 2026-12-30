"""Azure Translator (Microsoft)."""
from .http import HttpXizmat


class Azure(HttpXizmat):
    nom = "Azure"
    url = "https://api.cognitive.microsofttranslator.com/translate"
    chegara_soni, chegara_belgi = 900, 45000

    def sarlavha(self):
        h = {"Ocp-Apim-Subscription-Key": self.soz.get("kalit", "")}
        if self.soz.get("region"):
            h["Ocp-Apim-Subscription-Region"] = self.soz["region"]
        return h

    def sorov(self, qism):
        return {"api-version": "3.0", "to": self.til, **({"from": self.manba} if self.manba else {})}, [{"Text": t} for t in qism]

    def javob(self, j):
        return [x["translations"][0]["text"] for x in j]
