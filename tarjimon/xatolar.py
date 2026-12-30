"""Kutilmagan xatolar jim yo'qolmasin: bildirishnoma chiqadi, joyi xato.log ga yoziladi.

Xato matni (e) yozilmaydi: ichida API kalitli manzil yoki ekrandagi matn bo'lishi mumkin."""
import faulthandler
import os
import sys
import threading
import time
import traceback
from pathlib import Path

CHEGARA = 200_000       # log hajmi, bayt
_oxirgi = {}
_fayl = None


def log_yoli():
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "ekran-tarjima/xato.log"


def nomi(e):
    return f"{e.name} moduli topilmadi" if isinstance(e, ModuleNotFoundError) else type(e).__name__


def yoz(e):
    """Xato turi va kod qatorlari: stderr va logga."""
    izi = "".join(f"  {q.filename}:{q.lineno} {q.name}\n" for q in traceback.extract_tb(e.__traceback__))
    matn = f"{time.strftime('%F %T')} {nomi(e)}\n{izi}"
    try:
        print(matn, end="", file=sys.stderr, flush=True)
    except (OSError, AttributeError, ValueError):
        pass
    try:
        y = log_yoli()
        y.parent.mkdir(parents=True, exist_ok=True)
        katta = y.exists() and y.stat().st_size > CHEGARA
        with open(os.open(y, os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if katta else os.O_APPEND), 0o600), "w") as f:
            f.write(matn)
    except OSError:
        pass


def bildir(matn):
    """Ish stoli bildirishnomasi. Bir xili daqiqada bir marta."""
    hozir = time.monotonic()
    if hozir - _oxirgi.get(matn, -1e9) < 60:
        return
    _oxirgi[matn] = hozir
    print(matn, flush=True)
    try:
        import dbus
        bus = dbus.SessionBus(private=True)
        try:
            o = bus.get_object("org.freedesktop.Notifications", "/org/freedesktop/Notifications", introspect=False)
            o.Notify("Ekran tarjimoni", dbus.UInt32(0), "dialog-error", "Ekran tarjimoni", matn,
                     dbus.Array([], signature="s"), dbus.Dictionary({}, signature="sv"), 8000,
                     dbus_interface="org.freedesktop.Notifications", signature="susssasa{sv}i", timeout=2)
        finally:
            bus.close()
    except Exception as e:
        print(f"bildirishnoma chiqmadi: {type(e).__name__}", flush=True)


def ushla(e):
    yoz(e)
    bildir(f"Kutilmagan xato: {nomi(e)}. Batafsil: {log_yoli()}")


def orna():
    """Ushlanmagan xatolar uchun. Qt ichidagi xatoda dastur endi jim yopilib qolmaydi."""
    global _fayl
    sys.excepthook = lambda tur, e, tb: ushla(e) if isinstance(e, Exception) else sys.__excepthook__(tur, e, tb)
    threading.excepthook = lambda a: isinstance(a.exc_value, Exception) and ushla(a.exc_value)
    try:                    # Python'dan tashqaridagi qulash (segfault)
        y = log_yoli()
        y.parent.mkdir(parents=True, exist_ok=True)
        _fayl = open(os.open(y, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "w")
        faulthandler.enable(_fayl, all_threads=False)
    except OSError:
        pass
