"""Ekran surati: KWin ScreenShot2 (tez, o'z overlay'imizsiz), bo'lmasa Spectacle."""
import os
import subprocess
import tempfile
import threading
import time

import numpy as np
from PIL import Image

YASHIRISH_KUTISH = 0.3   # Spectacle rejimida overlay ekrandan ketishi uchun


class SuratXato(RuntimeError):
    pass


def kwin_surat(ozimizsiz=True):
    """(RGB numpy massiv, ekran nomi)"""
    import dbus
    r, w = os.pipe()
    qism = []

    def oqi():
        with os.fdopen(r, "rb") as f:
            qism.append(f.read())

    oquvchi = threading.Thread(target=oqi, daemon=True)
    oquvchi.start()
    try:
        obyekt = dbus.SessionBus().get_object("org.kde.KWin", "/org/kde/KWin/ScreenShot2")
        opts = dbus.Dictionary({"hide-caller-windows": dbus.Boolean(ozimizsiz),
                                "native-resolution": dbus.Boolean(True)}, signature="sv")
        res = obyekt.CaptureActiveScreen(
            opts, dbus.types.UnixFd(w), timeout=5,
            dbus_interface="org.kde.KWin.ScreenShot2")
    finally:
        os.close(w)
    oquvchi.join(5)
    en, boy, qadam = int(res["width"]), int(res["height"]), int(res["stride"])
    if not qism or len(qism[0]) < qadam * boy:
        raise SuratXato("KWin surati to'liq kelmadi")
    # QImage RGB32/ARGB32/ARGB32_Premultiplied: xotirada BGRA
    if int(res["format"]) not in (4, 5, 6):
        raise SuratXato(f"KWin formati notanish: {res['format']}")
    a = np.frombuffer(qism[0], np.uint8)[:qadam * boy].reshape(boy, qadam)
    return a[:, :en * 4].reshape(boy, en, 4)[:, :, 2::-1], str(res.get("screen", ""))


def _spectacle():
    fd, yol = tempfile.mkstemp(suffix=".png", prefix="ekran_tarjima_")
    os.close(fd)
    try:
        # -m: sichqoncha turgan monitor
        subprocess.run(["spectacle", "-b", "-n", "-m", "-o", yol], timeout=15,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.getsize(yol):
            raise SuratXato("Spectacle surat ololmadi")
        with Image.open(yol) as im:
            return np.asarray(im.convert("RGB")), ""
    finally:
        os.unlink(yol)


class Suratchi:
    def __init__(self):
        try:
            self.ekran = kwin_surat()[1]
            self.kwin = True
        except Exception as e:
            self.kwin, self.ekran = False, ""
            print(f"KWin surati ishlamadi, sekinroq Spectacle ishlatiladi: {e}", flush=True)

    def ol(self):
        if self.kwin:
            return kwin_surat()
        time.sleep(YASHIRISH_KUTISH)
        return _spectacle()
