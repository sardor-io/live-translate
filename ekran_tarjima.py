#!/usr/bin/env python3
"""Ekran tarjimoni. Birinchi chaqiruv yoqadi, ikkinchisi o'chiradi.

  ekran_tarjima.py         yoqish / o'chirish
  ekran_tarjima.py --sozlama  sozlamalar oynasi
  ekran_tarjima.py --matn  matn tarjimasi oynasi
  ekran_tarjima.py --asl   "Tarjima qilish" / "Asl matn" tugmasi (yopiq bo'lsa ochib, darhol tarjima qiladi)
"""
import fcntl
import os
import socket
import sys
import time

from tarjimon import xatolar

PAPKA = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
QULF = os.path.join(PAPKA, "ekran-tarjima.lock")
SOKET = os.path.join(PAPKA, "ekran-tarjima.sock")


def yubor(buyruq, kutish=3.0):
    """Ishlab turgan nusxaga buyruq. U endi ochilayotgan bo'lsa biroz kutamiz."""
    oxiri = time.monotonic() + kutish
    while time.monotonic() < oxiri:
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.connect(SOKET)
                s.sendall(buyruq.encode())
                return True
        except OSError:
            time.sleep(0.05)
    return False


def main():
    for nom in ("sozlama", "matn"):
        if f"--{nom}" in sys.argv[1:]:
            # dastur ishlab tursa, oynani o'zi ochadi: panel va xiralikni yashirib turishi uchun
            if "--ichki" not in sys.argv[1:] and yubor(nom, 0.2):
                return 0
            if nom == "matn":
                from tarjimon.matn import och
                return och()
            from tarjimon.sozlama import och
            return och(lambda: yubor("yangila", 0.2))
    buyruq = "asl" if "--asl" in sys.argv[1:] else "chiq"
    # Qulfni yadro ushlaydi: jarayon qanday tugasa ham o'zi bo'shaydi
    qulf = open(QULF, "w")
    try:
        fcntl.flock(qulf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        if yubor(buyruq):
            return 0
        xatolar.bildir("Dastur ochiq, lekin javob bermayapti")
        return 1
    if os.path.exists(SOKET):
        os.unlink(SOKET)
    soket = socket.socket(socket.AF_UNIX)
    soket.bind(SOKET)
    os.chmod(SOKET, 0o600)
    soket.listen(4)
    try:
        from tarjimon.app import ishga_tushir
        return ishga_tushir(soket, buyruq == "asl")
    finally:
        soket.close()
        os.unlink(SOKET)


if __name__ == "__main__":
    xatolar.orna()
    try:
        kod = main()
    except SystemExit as e:         # masalan, config.toml buzilgan
        kod = e.code
        if isinstance(kod, str):
            xatolar.bildir(kod)
            kod = 1
    except Exception as e:
        xatolar.ushla(e)
        kod = 1
    sys.stdout.flush()
    os._exit(kod or 0)   # fondagi OCR/tarmoq so'rovini kutib o'tirmaymiz
