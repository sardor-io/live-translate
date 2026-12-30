"""Sozlamalar: ~/.config/ekran-tarjima/config.toml (ruxsat 600)."""
import json
import os
import tempfile
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

# hamma tarjima xizmatida bor va so'zlari bo'sh joy bilan ajraladigan tillar
TILLAR = {"uz": "O'zbekcha", "en": "Inglizcha", "ru": "Ruscha", "tr": "Turkcha", "kk": "Qozoqcha",
          "ky": "Qirg'izcha", "de": "Nemischa", "fr": "Fransuzcha", "es": "Ispancha",
          "it": "Italyancha", "ko": "Koreyscha"}
IZOH = {
    "til": "maqsad til", "matn_til": "matn oynasidagi til; bo'sh: yuqoridagi", "ocr_tillar": "tesseract tillari",
    "ocr_masshtab": "mayda matn uchun kattalashtirish; HiDPI ekranda 1.0 tezroq",
    "timeout": "javobni kutish, soniya", "kutish": "ekran shuncha soniya tinch tursa tarjima qilinadi",
    "rejim": "aralash | almashtirish | quticha", "shrift": "bo'sh: tizim shrifti",
}
BOSH = """\
# Ekran tarjimoni. Bu faylni sozlamalar oynasi yozadi: ekran-tarjima --sozlama
# DIQQAT: ekrandagi matn yoqilgan tarjima xizmatiga yuboriladi. Bu yerda API kalitlar bor.
"""


def _standart_xizmatlar():
    return [{"tur": "google", "yoqilgan": True}, {"tur": "mymemory", "yoqilgan": True}]


@dataclass
class Config:
    til: str = "uz"
    matn_til: str = ""
    ocr_tillar: str = "eng+rus"
    ocr_masshtab: float = 1.5
    timeout: float = 6.0
    kutish: float = 0.5
    rejim: str = "aralash"
    shrift: str = ""
    # tartib muhim: birinchisi ishlamasa keyingisi
    xizmatlar: list = field(default_factory=_standart_xizmatlar)

    def __repr__(self):   # kalitlar logga tushmasin
        return f"Config(til={self.til!r}, xizmatlar={[x.get('tur') for x in self.xizmatlar]})"


def yol():
    baza = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(baza) / "ekran-tarjima" / "config.toml"


def _qiymat(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    # JSON satri TOML satri sifatida ham yaroqli (DEL belgisidan tashqari)
    return json.dumps(v.replace("\x7f", ""), ensure_ascii=False) if isinstance(v, str) else repr(v)


def saqla(c):
    q = [BOSH]
    for f in fields(Config):
        if f.name != "xizmatlar":
            q.append(f"{f.name} = {_qiymat(getattr(c, f.name))}  # {IZOH[f.name]}")
    q.append("\n# Tarjima xizmatlari: yuqoridagisi birinchi ishlatiladi")
    if not c.xizmatlar:
        q.append("xizmat = []")
    for x in c.xizmatlar:
        q.append("\n[[xizmat]]")
        q += [f"{k} = {_qiymat(v)}" for k, v in x.items()]
    p = yol()
    p.parent.mkdir(parents=True, exist_ok=True)
    # mkstemp 600 ruxsat beradi; rename bir zumda almashtiradi, fayl chala qolmaydi
    fd, vaqtincha = tempfile.mkstemp(dir=p.parent, prefix=".config")
    with os.fdopen(fd, "w") as f:
        f.write("\n".join(q) + "\n")
    os.replace(vaqtincha, p)


def yukla():
    p = yol()
    if not p.exists():
        saqla(Config())
    if p.stat().st_mode & 0o077:
        p.chmod(0o600)
    try:
        xom = tomllib.loads(p.read_text())
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f"{p} da xato: {e}")
    c = Config()
    for f in fields(Config):
        if f.name in xom and f.name != "xizmatlar":
            try:
                setattr(c, f.name, type(getattr(c, f.name))(xom[f.name]))
            except (TypeError, ValueError):
                raise SystemExit(f"{p}: '{f.name}' qiymati noto'g'ri")
    x = xom.get("xizmat")
    if isinstance(x, list) and all(isinstance(i, dict) for i in x):
        c.xizmatlar = x
    return c
