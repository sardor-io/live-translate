"""Har bir yordamchi oyna (sozlama, matn) faqat bitta nusxada ochiladi."""
import fcntl
import os


def qulfla(nom):
    """Ochiq qulf fayli yoki None (oyna boshqa jarayonda ochiq)."""
    papka = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    qulf = open(os.path.join(papka, f"ekran-tarjima-{nom}.lock"), "w")
    try:
        fcntl.flock(qulf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return qulf
    except BlockingIOError:
        qulf.close()
        return None


def ochiqmi(nom):
    q = qulfla(nom)
    if q:
        q.close()
    return q is None
