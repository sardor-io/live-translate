"""Xizmatlar ro'yxati. Yangi API qo'shish: sinf yozing va shu yerga bitta yozuv kiriting,
sozlamalar oynasida o'zi paydo bo'ladi."""
from dataclasses import dataclass, field
from importlib import import_module


@dataclass(frozen=True)
class Tur:
    id: str
    nom: str
    izoh: str
    sinf: str                       # "modul:Sinf"
    rang: str
    maydonlar: tuple = ()           # (kalit, yozuv, maxfiymi, majburiymi)
    havola: str = ""
    standart: dict = field(default_factory=dict)

    def yarat(self, cfg, soz):
        modul, sinf = self.sinf.split(":")
        return getattr(import_module(f".{modul}", __package__), sinf)(cfg, {**self.standart, **soz})

    @property
    def kalitli(self):
        return any(m[3] for m in self.maydonlar)

    def toliq(self, soz):
        return all(soz.get(m[0]) for m in self.maydonlar if m[3])


KALIT = ("kalit", "API kaliti", True, True)
TURLAR = {t.id: t for t in (
    Tur("google", "Google Translate", "Bepul, kalitsiz. Ko'p ishlatilsa vaqtincha cheklaydi",
        "google:Google", "#4285f4"),
    Tur("mymemory", "MyMemory", "Bepul, kalitsiz. Kunlik limiti kichik",
        "mymemory:MyMemory", "#e8710a",
        (("email", "Email (ixtiyoriy): limit 10 baravar oshadi, MyMemory'ga yuboriladi", False, False),)),
    Tur("azure", "Azure Translator", "Tez. Oyiga 2 mln belgi bepul", "azure:Azure", "#0078d4",
        (KALIT, ("region", "Region, masalan westeurope", False, False)), "https://portal.azure.com"),
    Tur("deepl", "DeepL", "Sifatli. Bepul tarifi bor", "deepl:DeepL", "#0f2b46", (KALIT,),
        "https://www.deepl.com/your-account/keys"),
    Tur("google_cloud", "Google Cloud", "Rasmiy Google. Oyiga 500 ming belgi bepul",
        "google_cloud:GoogleCloud", "#34a853", (KALIT,), "https://console.cloud.google.com/apis/credentials"),
    Tur("yandex", "Yandex Translate", "Pullik", "yandex:Yandex", "#fc3f1d",
        (KALIT, ("papka", "Folder ID (ixtiyoriy)", False, False)), "https://console.yandex.cloud"),
    Tur("claude", "Claude", "AI tarjima, pullik", "claude:Claude", "#d97757",
        (KALIT, ("model", "Model", False, False)), "https://platform.claude.com",
        {"model": "claude-haiku-5-5"}),
)}
