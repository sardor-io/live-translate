# Live Translate: ekran tarjimoni

Ekrandagi chet tilidagi matnni **o'z joyida** o'zbekchaga (yoki tanlangan boshqa tilga) almashtiradi:
telefondagi "ekranni tarjima qilish" kabi, lekin Kubuntu (KDE Plasma, Wayland) uchun.

*Translates on-screen text in place on KDE Plasma Wayland. The interface is in Uzbek.*

![Yuqorida asl matn, pastda tarjimasi](docs/oldin-keyin.png)

*Sinov sahifasi: yuqorida asli, pastda tarjimasi (matnlar sinov uchun tayyorlangan).*

## Imkoniyatlar
- **Joyida tarjima:** matn o'rni, o'lchami va rangi iloji boricha saqlanadi, sichqoncha bosishlari ostidagi oynaga o'tadi.
- **O'zi yangilanadi:** sahifa aylantirilsa yoki ekran o'zgarsa, qayta tarjima qiladi.
- **11 til:** o'zbek, ingliz, rus, turk, qozoq, qirg'iz, nemis, fransuz, ispan, italyan, koreys. Ekrandan inglizcha va ruscha matn o'qiladi.
- **Matn oynasi:** yozilgan yoki joylangan matnni tarjima qiladi, o'zbekcha yozilsa yo'nalish o'zi almashadi.
- **Tezkor tugmalar:** istalgan tugmalarni sozlamalardan o'zingiz tanlaysiz.
- **Kalitsiz ishlaydi:** boshida bepul Google va MyMemory. Xohlasangiz Azure, DeepL, Google Cloud, Yandex yoki Claude API qo'shiladi.

| Panel | Matn oynasi |
|---|---|
| ![Panel va til ro'yxati](docs/panel.png) | ![Matn oynasi](docs/matn.png) |

## Talablar
- Kubuntu yoki `apt` ishlatadigan boshqa tizim, KDE Plasma 6, Wayland (Plasma 6.6 da sinalgan)
- Python 3.11 yoki yangiroq
- Internet: tarjima tashqi xizmatlarda bajariladi

## O'rnatish
```bash
git clone https://github.com/sardor-io/live-translate.git
cd live-translate
./install.sh
```
Skript yetishmagan paketlarni ko'rsatadi va `sudo` dan oldin so'raydi. U `.venv`, menyu yozuvi va
KWin'dan ekran surati olish ruxsatini yaratadi.

Aylantirishni darhol sezish uchun `input` guruhi kerak: `sudo usermod -aG input $USER`, keyin qayta yuklash.
Bu guruhdagi dasturlar klaviatura hodisalarini ham o'qiy oladi. Dastur bosilgan tugmalarni saqlamaydi.

## Ishlatish
1. Menyudan **Ekran tarjimoni** ni oching (yoki `./ekran-tarjima`). Ekran xiralashib, pastda panel chiqadi.
2. **Tarjima qilish** ni bosing. Shungacha hech narsa o'qilmaydi va yuborilmaydi.
3. **Asl matn** tarjimani yashiradi, ✕ dasturni yopadi.

Paneldagi qolgan tugmalar: tarjima tili, **T** (matn oynasi) va sozlamalar.

| Buyruq | Vazifasi |
|---|---|
| `./ekran-tarjima` | ochish, yana chaqirilsa yopish |
| `./ekran-tarjima --asl` | ochib, darhol tarjima qilish; yana chaqirilsa asl matn |
| `./ekran-tarjima --matn` | matn oynasi (tarjima: Ctrl+Enter) |
| `./ekran-tarjima --sozlama` | sozlamalar |

**Tezkor tugmalar:** Sozlamalar → Tezkor tugmalar. Maydonni bosib, tugmalarni birga bosing, o'zi saqlanadi.
Ular KDE Tizim sozlamalarida ham ko'rinadi.

## Tarjima xizmatlari
Ro'yxatda yuqoridan pastga ishlatiladi: birinchisi ishlamasa, keyingisi. **API qo'shish** tugmasi orqali kalit kiritiladi.
MyMemory'ga ixtiyoriy email kiritilsa, kunlik limit 5 000 emas, 50 000 belgi bo'ladi (email xizmatga yuboriladi).

Sozlamalar fayli: `~/.config/ekran-tarjima/config.toml` (ruxsati 600, kalitlar shu yerda).

## Maxfiylik
- Ekrandan o'qilgan matn yoqilgan tarjima xizmatiga (boshida Google va MyMemory) **yuboriladi**.
  Parol, bank kabi oynalar ochiqligida dasturni yopib qo'ying.
- Matnni rasmdan o'qish (Tesseract) kompyuterning o'zida bajariladi, ekran surati hech qayerga yuborilmaydi.
- Surat olish ruxsati shu papkadagi `.venv` Python'iga beriladi: u bilan ishga tushgan har qanday skript ekranni
  suratga ola oladi. Bekor qilish: `~/.local/share/applications/ekran-tarjima-ruxsat.desktop` faylini o'chirish
  (dastur sekinroq Spectacle'ga o'tadi).

## Muammolar
- **"429":** bepul Google vaqtincha cheklagan. Dastur o'zi MyMemory'ga o'tadi. Doimiy yechim: API qo'shish.
- **Bitta so'z noto'g'ri tarjima bo'ldi:** MyMemory yakka so'zlarda kuchsiz, API qo'shilsa sifat oshadi.
- **"libinput ishlamadi":** `input` guruhiga qo'shiling (yuqorida).
- **Kutilmagan xato:** bildirishnoma chiqadi, joyi `~/.local/state/ekran-tarjima/xato.log` ga yoziladi (kalit va matnlarsiz).
- **Batafsil log:** `TARJIMON_DEBUG=1 ./ekran-tarjima`

## Ishlab chiquvchilar uchun
```bash
for t in tests/test_*.py; do .venv/bin/python "$t"; done   # birlik sinovlari
tests/e2e/run.sh                                           # virtual ekranda, tarmoqsiz
tests/e2e/run.sh tugma.py                                  # tezkor tugmalar
```
Yangi tarjima xizmati: `tarjimon/translate/royxat.py` ga bitta yozuv va bitta sinf.

## Litsenziya
[GPL-3.0](LICENSE). Koddan foydalanish, o'zgartirish va tarqatish mumkin. O'zgartirilgan nusxa tarqatilsa, u ham
shu litsenziyada va kodi ochiq bo'lishi kerak. Ikonkalar: Google Material Icons (Apache 2.0).
