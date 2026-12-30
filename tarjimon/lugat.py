"""Interfeysda ko'p uchraydigan qisqa yozuvlar: tarjimon kontekstsiz so'zda adashadi.

Faqat butun yozuv lug'atdagi bilan aynan mos kelsa ishlatiladi, gap ichidagi so'zga tegmaydi.
"""
_MATN = """
hello=Salom|hi=Salom|thanks=Rahmat|thank you=Rahmat|good morning=Xayrli tong|good evening=Xayrli kech|good night=Xayrli tun|goodbye=Xayr|bye=Xayr|please=Iltimos|sorry=Uzr|welcome=Xush kelibsiz|how are you=Qalaysiz|how are you?=Qalaysiz?|привет=Salom|здравствуйте=Assalomu alaykum|спасибо=Rahmat|пожалуйста=Iltimos|пока=Xayr
search=Qidirish|search...=Qidirish...|home=Bosh sahifa|back=Orqaga|forward=Oldinga|next=Keyingi|previous=Oldingi
settings=Sozlamalar|preferences=Sozlamalar|options=Parametrlar|quick settings=Tezkor sozlamalar|general=Umumiy|advanced=Kengaytirilgan
file=Fayl|edit=Tahrirlash|view=Ko'rinish|go=O'tish|tools=Asboblar|help=Yordam|window=Oyna|about=Dastur haqida|insert=Qo'yish|format=Format
open=Ochish|close=Yopish|save=Saqlash|save as=Boshqa nom bilan saqlash|new=Yangi|new file=Yangi fayl|new folder=Yangi papka|new tab=Yangi varaq|new window=Yangi oyna
cancel=Bekor qilish|apply=Qo'llash|reset=Tiklash|defaults=Standart holat|ok=OK|yes=Ha|no=Yo'q|done=Tayyor|continue=Davom etish|submit=Yuborish|send=Yuborish
copy=Nusxalash|cut=Kesib olish|paste=Joylash|delete=O'chirish|remove=Olib tashlash|rename=Nomini o'zgartirish|undo=Bekor qilish|redo=Qaytarish|select all=Hammasini tanlash|move to trash=Savatga tashlash
print=Chop etish|share=Ulashish|download=Yuklab olish|downloads=Yuklanganlar|upload=Yuklash|install=O'rnatish|uninstall=O'chirib tashlash|update=Yangilash|updates=Yangilanishlar|refresh=Yangilash|reload=Qayta yuklash
sign in=Kirish|signin=Kirish|log in=Kirish|login=Kirish|sign up=Ro'yxatdan o'tish|sign out=Chiqish|log out=Chiqish|quit=Chiqish|exit=Chiqish|create account=Hisob yaratish|account=Hisob|profile=Profil|password=Parol|username=Foydalanuvchi nomi|email=Elektron pochta
documents=Hujjatlar|pictures=Rasmlar|images=Rasmlar|photos=Suratlar|music=Musiqa|videos=Videolar|desktop=Ish stoli|trash=Savat|folder=Papka|folders=Papkalar|files=Fayllar|places=Joylar|remote=Masofaviy|network=Tarmoq|recent=So'nggi|recent files=So'nggi fayllar|recent locations=So'nggi joylar|devices=Qurilmalar|split=Bo'lish
input & output=Kiritish va chiqarish|mouse & touchpad=Sichqoncha va sensorli panel|mouse=Sichqoncha|keyboard=Klaviatura|touchscreen=Sensorli ekran|multimedia=Multimedia|game controller=O'yin pulti|sound=Ovoz|display & monitor=Ekran va monitor|display=Ekran|accessibility=Maxsus imkoniyatlar|connected devices=Ulangan qurilmalar|disks & cameras=Disklar va kameralar|printers=Printerlar|networking=Tarmoq|wi-fi & internet=Wi-Fi va internet|push notifications=Push-bildirishnomalar|notifications=Bildirishnomalar
appearance & style=Tashqi ko'rinish va uslub|appearance=Tashqi ko'rinish|wallpaper=Fon rasmi|colors & themes=Ranglar va mavzular|global theme=Umumiy mavzu|theme=Mavzu|theme:=Mavzu:|text & fonts=Matn va shriftlar|fonts=Shriftlar|animations=Animatsiyalar|animation speed:=Animatsiya tezligi:|slow=Sekin|fast=Tez|instant=Bir zumda|automatic=Avtomatik|light=Yorug'|dark=Qorong'i
apps & windows=Ilovalar va oynalar|default applications=Standart ilovalar|applications=Ilovalar|apps=Ilovalar|window management=Oynalarni boshqarish|window behavior=Oyna xatti-harakati|general behavior=Umumiy xatti-harakat|activities=Faoliyatlar|workspace=Ish maydoni|virtual desktops=Virtual ish stollari|shortcuts=Tezkor tugmalar|language=Til|region & language=Mintaqa va til|security & privacy=Xavfsizlik va maxfiylik|privacy=Maxfiylik|security=Xavfsizlik|users=Foydalanuvchilar|system=Tizim|date & time=Sana va vaqt|power management=Quvvatni boshqarish
history=Tarix|bookmarks=Xatcho'plar|favorites=Tanlanganlar|filter=Saralash|sort by=Saralash|sort=Saralash|date=Sana|name=Nomi|size=Hajmi|type=Turi|modified=O'zgartirilgan|properties=Xususiyatlar|details=Tafsilotlar|more=Ko'proq|show more=Ko'proq ko'rsatish|show less=Kamroq ko'rsatish|see all=Hammasini ko'rish|learn more=Batafsil|read more=Batafsil|all=Hammasi|none=Hech biri|today=Bugun|yesterday=Kecha|loading...=Yuklanmoqda...|error=Xato|warning=Ogohlantirish
products=Mahsulotlar|pricing=Narxlar|documentation=Hujjatlar|docs=Hujjatlar|contact=Aloqa|contact us=Biz bilan bog'lanish|contact sales=Savdo bo'limi bilan bog'lanish|about us=Biz haqimizda|support=Yordam|features=Imkoniyatlar|storage=Xotira|plan=Tarif|free=Bepul|blog=Blog|news=Yangiliklar|privacy policy=Maxfiylik siyosati|terms of service=Foydalanish shartlari|get started=Boshlash|try it free=Bepul sinash|subscribe=Obuna bo'lish|add to cart=Savatga qo'shish|cart=Savat|checkout=Xaridni rasmiylashtirish|buy now=Hozir sotib olish|reviews=Sharhlar|comments=Izohlar|reply=Javob berish|like=Yoqdi|follow=Kuzatish|messages=Xabarlar
поиск=Qidirish|настройки=Sozlamalar|файл=Fayl|правка=Tahrirlash|вид=Ko'rinish|справка=Yordam|открыть=Ochish|закрыть=Yopish|сохранить=Saqlash|отмена=Bekor qilish|удалить=O'chirish|копировать=Nusxalash|вставить=Joylash|войти=Kirish|выйти=Chiqish|выход=Chiqish|регистрация=Ro'yxatdan o'tish|главная=Bosh sahifa|назад=Orqaga|вперед=Oldinga|далее=Keyingi|скачать=Yuklab olish|загрузки=Yuklanganlar|документы=Hujjatlar|изображения=Rasmlar|музыка=Musiqa|корзина=Savat|новости=Yangiliklar|контакты=Aloqa|подробнее=Batafsil|применить=Qo'llash|да=Ha|нет=Yo'q|система=Tizim|язык=Til|звук=Ovoz|сеть=Tarmoq
"""
UZ = dict(x.split("=", 1) for q in _MATN.strip().split("\n") for x in q.split("|"))


def top(matn, til="uz"):
    """Tayyor tarjima yoki None. Bosh harflar aslidagidek qoladi."""
    if til != "uz":
        return None
    m = " ".join(matn.split())
    k = m.lower().replace("…", "...")
    j = UZ.get(k) or (UZ.get(k[:-1]) and UZ[k[:-1]] + ":" if k.endswith(":") else None)
    if j is None:
        return None
    return j.upper() if m.isupper() and len(m) > 2 else j
