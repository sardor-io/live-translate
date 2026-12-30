"""Soxta Google: tarmoqqa chiqmaydi. FAKE_GOOGLE_FAIL=1 bo'lsa 429 beradi."""
import os, time
from .exceptions import TooManyRequests
J = {"How to learn": "Yangi tilni qanday tezroq o'rganish mumkin",
     "Learning a new": "Yangi tilni o'rganish vaqt talab qiladi, lekin kichik kundalik odatlar katta farq qiladi. Har kuni ertalab qisqa maqolalar o'qing, notanish so'zlarni yozib oling va uxlashdan oldin ularni takrorlang. Bir necha oydan keyin o'qish ancha osonlashganini sezasiz.",
     "Погода": "Bugun ob-havo yaxshi, shuning uchun do'stlar bilan parkka borib, kechgacha sayr qilishga qaror qildik.",
     "Save your": "Oynani yopishdan oldin ishingizni saqlang. Saqlanmagan o'zgarishlar yo'qoladi va ularni keyin tiklab bo'lmaydi.",
     "Click here": "Hisob sozlamalarini o'zgartirish uchun bosing", "Settings": "Sozlamalar", "Downloads": "Yuklab olinganlar", "Privacy and security": "Maxfiylik va xavfsizlik",
     "Chapter": "Bob: kitob o'qish haqida yana bir foydali abzats", "Search history": "Qidiruv tarixi", "Beautiful": "Tog'lar ustida go'zal quyosh botishi"}
class GoogleTranslator:
    def __init__(self, target="uz", **k): self.til = target[:2]
    def translate(self, t):
        time.sleep(0.4)
        if os.environ.get("FAKE_GOOGLE_FAIL"): raise TooManyRequests()
        q = t.split("\n")
        with open(os.environ["FAKE_LOG"], "a") as f: f.write("REQUEST\n" + "".join(f"  {x}\n" for x in q))
        return "\n".join(next((v for k, v in J.items() if x.startswith(k)), "tarjima: " + x) for x in q)
class MyMemoryTranslator(GoogleTranslator):
    def translate(self, t, return_all=False):
        if os.environ.get("FAKE_GOOGLE_FAIL") == "1": raise TooManyRequests()
        if self.til != "uz":
            with open(os.environ["FAKE_LOG"], "a") as f: f.write(f"MM {self.til}\n")
        return "\n".join(("MM &#39;" if self.til == "uz" else f"{self.til} ") + x[::-1] for x in t.split("\n"))
