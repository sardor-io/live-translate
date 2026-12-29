# Ekran tarjimoni (Kubuntu, Plasma Wayland)

Ekrandagi chet tilidagi matnni o'z joyida o'zbekchaga almashtiradi.

## O'rnatish
`./install.sh`. U `.venv`, menyu yozuvi va KWin'dan ekran surati olish ruxsatini yaratadi.
Ruxsat faqat shu papkadagi `.venv` Python'iga tegishli, lekin u bilan ishga tushgan har qanday
skript ekranni suratga ola oladi. Bekor qilish: `~/.local/share/applications/ekran-tarjima.desktop`
faylini o'chirish (dastur sekinroq Spectacle'ga o'tadi).

## Ishlatish
Tizim sozlamalari → Tezkor tugmalar → Dastur qo'shish → **Ekran tarjimoni**:
- asosiy tugma: yoqish / o'chirish;
- "Asl matn / tarjima": tarjimani vaqtincha yashirish.

Terminaldan: `.venv/bin/python3 ekran_tarjima.py` va `... --asl`.

## Sozlamalar
`~/.config/ekran-tarjima/config.toml` (birinchi ishga tushishda yaratiladi, ruxsati 600).
Claude uchun `api_kalit` ga kalitni yozing yoki `ANTHROPIC_API_KEY` ni bering.
O'zgarishdan keyin dasturni qayta yoqing.

**Maxfiylik:** ekrandan o'qilgan matn tanlangan xizmatga (Google yoki Anthropic) yuboriladi.
Parol, bank kabi oynalar ochiqligida o'chirib qo'ying.

## Muammolar
- "429": bepul Google vaqtincha cheklagan. Kuting yoki Claude kalitini kiriting.
- "libinput ishlamadi": `sudo usermod -aG input $USER`, keyin qayta yuklash.
- Batafsil log: `TARJIMON_DEBUG=1 .venv/bin/python3 ekran_tarjima.py`

## Sinovlar
`tests/test_filtr.py`, `tests/test_claude.py` va `tests/e2e/run.sh` (virtual ekranda, tarmoqsiz).
