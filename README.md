# Ekran tarjimoni (Kubuntu, Plasma Wayland)

Ekrandagi chet tilidagi matnni o'z joyida o'zbekchaga (yoki tanlangan boshqa tilga) almashtiradi.

## O'rnatish
`./install.sh`. U `.venv`, menyu yozuvi va KWin'dan ekran surati olish ruxsatini yaratadi.
Ruxsat faqat shu papkadagi `.venv` Python'iga tegishli, lekin u bilan ishga tushgan har qanday
skript ekranni suratga ola oladi. Bekor qilish: `~/.local/share/applications/ekran-tarjima-ruxsat.desktop`
faylini o'chirish (dastur sekinroq Spectacle'ga o'tadi).

## Ishlatish
Sozlamalar → **Tezkor tugmalar**: maydonni bosib, istalgan tugmalarni birga bosasiz (o'zi saqlanadi).
- "Ochish va yopish": panelni ochadi, yana bosilsa dasturni yopadi;
- "Darhol tarjima qilish": dasturni ochib, ekranni birdan tarjima qiladi; yana bosilsa asl matn.

Tugmalar KDE'da saqlanadi va Tizim sozlamalari → Tezkor tugmalar'da ham ko'rinadi.

Yoqilganda ekran xiralashib, pastda panel chiqadi. **Tarjima qilish** bosilmaguncha hech narsa
o'qilmaydi va yuborilmaydi. X dasturni o'chiradi.

Asosiy tugma yonidagi **til tugmasi** tarjima tilini almashtiradi (11 ta til). Tanlov saqlanadi,
tarjima yoqiq bo'lsa ekran darhol yangi tilda chiqadi. Ekrandan inglizcha va ruscha matn o'qiladi.

**Matn tarjimasi:** paneldagi "T" belgisi yoki `./ekran-tarjima --matn`. Matnni yozib yoki joylab, Ctrl+Enter.
O'zbekcha yozilsa, yo'nalish o'zi almashadi. Inglizcha, ruscha va o'zbekchadan boshqa matnda tilini qo'lda tanlang.
Matn faqat shunda yuboriladi.

Terminaldan: `./ekran-tarjima` va `./ekran-tarjima --asl`.

## Sozlamalar
`./ekran-tarjima --sozlama` yoki tray belgisi → Sozlamalar. "Saqlash" bosilganda ishlab turgan
dastur yangi sozlamaga o'zi o'tadi.

Tarjima xizmatlari ro'yxatda yuqoridan pastga ishlatiladi: birinchisi ishlamasa keyingisi.
Boshida bepul Google va MyMemory (`deep-translator`) yoqilgan. "API qo'shish" orqali Azure,
DeepL, Google Cloud, Yandex yoki Claude kalitini kiritish mumkin.
MyMemory'da ixtiyoriy email kiritilsa, kunlik limit 5 000 emas, 50 000 belgi bo'ladi (email xizmatga yuboriladi).

Fayl: `~/.config/ekran-tarjima/config.toml` (ruxsati 600, kalitlar shu yerda).
Yangi xizmat turi qo'shish: `tarjimon/translate/royxat.py` ga bitta yozuv va bitta sinf.

**Maxfiylik:** ekrandan o'qilgan matn tanlangan xizmatga (boshida Google va MyMemory) yuboriladi.
Parol, bank kabi oynalar ochiqligida o'chirib qo'ying.

## Muammolar
- "429": bepul Google vaqtincha cheklagan. Dastur o'zi MyMemory'ga o'tadi. Doimiy yechim: API qo'shish.
- "libinput ishlamadi": `sudo usermod -aG input $USER`, keyin qayta yuklash.
- Kutilmagan xatoda bildirishnoma chiqadi, joyi `~/.local/state/ekran-tarjima/xato.log` ga yoziladi (kalit va matnlarsiz).
- Batafsil log: `TARJIMON_DEBUG=1 ./ekran-tarjima`

## Sinovlar
`tests/test_filtr.py`, `tests/test_claude.py`, `tests/test_azure.py`, `tests/test_sozlama.py`, `tests/test_panel.py`, `tests/test_joylash.py`, `tests/test_belgi.py`, `tests/test_lugat.py`, `tests/test_ocr.py`, `tests/test_matn.py`, `tests/test_deepl.py`, `tests/test_xatolar.py` va `tests/e2e/run.sh`, `tests/e2e/run.sh tugma.py` (virtual ekranda, tarmoqsiz).
