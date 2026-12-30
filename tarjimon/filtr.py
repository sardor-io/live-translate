"""OCR qatorlarini saralash: axlatni va o'zbekcha matnni tarjimaga yubormaslik."""
import re
from difflib import SequenceMatcher

MIN_CONF = 60        # qatorning o'rtacha ishonchi
MIN_HARF_ULUSHI = 0.6

_APOSTROF = re.compile("[\u2018\u2019\u02bb\u02bc`\u00b4']+")
_SOZ = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")

# Ingliz tilida uchramaydigan, tez-tez ishlatiladigan o'zbekcha so'zlar
_UZ_SOZLAR = set("""
va uchun bilan ham emas yoki lekin ammo agar bu shu ular biz siz men uning
bo'lib bo'ladi bo'lgan bo'lsa bo'ldi kerak mumkin yo'q juda faqat hamma barcha
keyin oldin hozir bugun kun yil esa edi ekan deb kabi qadar orqali haqida
yangi katta kichik yaxshi qanday nima qayerda sozlamalar saqlash bekor qilish
salom assalomu alaykum rahmat iltimos xayr qalay qalaysan qalaysiz yaxshimisiz qayerda qayerga qachon nega
dunyo
o'chirish ochish yopish chiqish kirish qidirish fayl oyna qo'shish
""".split())
_UZ_QOSHIMCHA = re.compile(
    r"(lar|lari|larni|larning|larga|larda|lardan|ning|dagi|moqda|digan|"
    r"yap(?:man|san|siz|miz)|asan|aysan|asiz|aysiz|misiz|misan|"
    r"ishi|yapti|adi|ydi|gan|dir|shda|shga|imiz|ingiz)$")
# inglizcha/turkcha-lotin tasodifiy mosliklar (began, organ, similar...)
_ISTISNO = set("""began organ slogan pagan vegan hogan dollar similar solar collar
popular regular particular scholar cellar pillar polar evening opening planning
morning learning running warning meaning beginning burning turning nadir""".split())


def tozala(t):
    return _APOSTROF.sub("'", t)


def ozbekcha(t):
    """Matn (lotin) o'zbekcha ko'rinsa True. Paragraf darajasida chaqirilgani ma'qul."""
    sozlar = [s.lower() for s in _SOZ.findall(tozala(t))]
    if not sozlar:
        return False
    ball = 0
    for s in sozlar:
        if s in _UZ_SOZLAR or re.search(r"[og]'[a-z]", s) and not s.startswith("o'"):
            ball += 1
        elif s.startswith("o'") and len(s) > 3:
            ball += 0.5
        elif len(s) > 5 and s not in _ISTISNO and _UZ_QOSHIMCHA.search(s):
            ball += 0.7
    return ball / len(sozlar) >= 0.25


def axlat(t, conf):
    """Belgi, soat, panel kabi noto'g'ri o'qilgan qatorlar uchun True."""
    belgilar = [c for c in t if not c.isspace()]
    harflar = sum(c.isalpha() for c in belgilar)
    if conf < MIN_CONF or harflar < 3 or harflar / len(belgilar) < MIN_HARF_ULUSHI:
        return True
    # kamida bitta haqiqiy so'z bo'lsin (3+ harf)
    return not any(len(s) >= 3 for s in _SOZ.findall(tozala(t)))


def bir_xil(asl, tarjima):
    """Tarjima asldan deyarli farq qilmasa, uni chizishning foydasi yo'q."""
    a, b = tozala(asl).lower().strip(), tozala(tarjima).lower().strip()
    return a == b or SequenceMatcher(None, a, b).ratio() > 0.9
