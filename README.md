# Ekran tarjimoni (Kubuntu, Plasma Wayland)

Ekrandagi chet tilidagi matnni o'z joyida o'zbekchaga almashtiradi.

## O'rnatish
`./install.sh`. U `.venv`, menyu yozuvi va KWin'dan ekran surati olish ruxsatini yaratadi.
Ruxsat faqat shu papkadagi `.venv` Python'iga tegishli, lekin u bilan ishga tushgan har qanday
skript ekranni suratga ola oladi. Bekor qilish: `~/.local/share/applications/ekran-tarjima-ruxsat.desktop`
faylini o'chirish (dastur sekinroq Spectacle'ga o'tadi).

## Ishlatish
Tizim sozlamalari → Tezkor tugmalar → Dastur qo'shish → **Ekran tarjimoni**:
- asosiy tugma: yoqish / o'chirish;
- "Asl matn / tarjima": tarjimani vaqtincha yashirish.

Terminaldan: `./ekran-tarjima` va `./ekran-tarjima --asl`.

## Sozlamalar
`~/.config/ekran-tarjima/config.toml` (birinchi ishga tushishda yaratiladi, ruxsati 600).
**Azure (tavsiya, oyiga 2 mln belgi bepul):** portal.azure.com da Translator resursi (Free F0) oching,
`azure_kalit` va `azure_region` ni yozing. Claude uchun `api_kalit` ga kalitni yozing yoki `ANTHROPIC_API_KEY` ni bering.
O'zgarishdan keyin dasturni qayta yoqing.

**Maxfiylik:** ekrandan o'qilgan matn tanlangan xizmatga (Microsoft, Google yoki Anthropic) yuboriladi.
Parol, bank kabi oynalar ochiqligida o'chirib qo'ying.

## Muammolar
- "429": bepul Google vaqtincha cheklagan. Kuting yoki Azure kalitini kiriting.
- "libinput ishlamadi": `sudo usermod -aG input $USER`, keyin qayta yuklash.
- Batafsil log: `TARJIMON_DEBUG=1 ./ekran-tarjima`

## Sinovlar
`tests/test_filtr.py`, `tests/test_claude.py`, `tests/test_azure.py` va `tests/e2e/run.sh` (virtual ekranda, tarmoqsiz).
