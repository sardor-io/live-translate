"""Sozlamalar: ~/.config/ekran-tarjima/config.toml (ruxsat 600)."""
import os
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

STANDART = """\
# Ekran tarjimoni sozlamalari. O'zgartirgach dasturni o'chirib qayta yoqing.
# DIQQAT: azure, google va claude rejimida ekrandagi matn tashqi serverga yuboriladi.

til = "uz"                    # maqsad til
ocr_tillar = "eng+rus"        # tesseract tillari
ocr_masshtab = 1.5            # mayda matn uchun kattalashtirish; HiDPI ekranda 1.0 tezroq
backend = "auto"              # auto | azure | google | claude (auto: azure kaliti bo'lsa azure)
azure_kalit = ""              # portal.azure.com -> Translator -> Keys and Endpoint
azure_region = ""             # shu sahifadagi Location/Region, masalan "westeurope"
claude_model = "claude-haiku-5-5"   # sifatliroq: claude-sonnet-5-6
api_kalit = ""                # Claude kaliti, yoki ANTHROPIC_API_KEY muhit o'zgaruvchisi
timeout = 6.0                 # javobni kutish, soniya
kutish = 0.5                  # ekran shuncha soniya tinch tursa tarjima qilinadi
rejim = "aralash"             # aralash | almashtirish | quticha
shrift = ""                   # bo'sh: tizim shrifti
"""


@dataclass
class Config:
    til: str = "uz"
    ocr_tillar: str = "eng+rus"
    ocr_masshtab: float = 1.5
    backend: str = "auto"
    azure_kalit: str = ""
    azure_region: str = ""
    claude_model: str = "claude-haiku-5-5"
    api_kalit: str = ""
    timeout: float = 6.0
    kutish: float = 0.5
    rejim: str = "aralash"
    shrift: str = ""

    def __repr__(self):   # kalit logga tushmasin
        return f"Config(backend={self.backend!r}, til={self.til!r})"

    @property
    def azure_kaliti(self):
        return self.azure_kalit or os.environ.get("AZURE_TRANSLATOR_KEY", "")

    @property
    def kalit(self):
        return self.api_kalit or os.environ.get("ANTHROPIC_API_KEY", "")


def yol():
    baza = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(baza) / "ekran-tarjima" / "config.toml"


def yukla():
    p = yol()
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(STANDART)
    if p.stat().st_mode & 0o077:
        p.chmod(0o600)
    try:
        xom = tomllib.loads(p.read_text())
    except tomllib.TOMLDecodeError as e:
        raise SystemExit(f"{p} da xato: {e}")
    c = Config()
    for f in fields(Config):
        if f.name in xom:
            tur = type(getattr(c, f.name))
            try:
                setattr(c, f.name, tur(xom[f.name]))
            except (TypeError, ValueError):
                raise SystemExit(f"{p}: '{f.name}' qiymati noto'g'ri")
    return c
