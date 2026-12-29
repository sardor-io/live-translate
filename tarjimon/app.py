"""Boshqaruv: hodisa -> yashirish -> ekran tinchishi -> surat -> OCR -> tarjima -> overlay."""
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback

import numpy as np
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import config, ocr
from .capture import Suratchi
from .overlay import Overlay
from .scroll import Tinglovchi
from .translate import Tarjimon

SORASH = 0.35        # ekran o'zgarishini tekshirish oralig'i, soniya
T0 = time.monotonic()
DEBUG = bool(os.environ.get("TARJIMON_DEBUG"))
KATAK = 12           # taqqoslash katagi, piksel


def kichik(img):
    """Taqqoslash uchun: har katakning o'rtacha rangi."""
    h, w = img.shape[0] // KATAK * KATAK, img.shape[1] // KATAK * KATAK
    g = img[:h:3, :w:3].astype(np.uint16)       # tezlik uchun siyraklashtirilgan
    # kanallar vazni har xil: faqat rangi o'zgargan joy ham sezilsin
    g = (g[:, :, 0] * 2 + g[:, :, 1] * 3 + g[:, :, 2]) / 6
    n = KATAK // 3
    return g.reshape(h // KATAK, n, w // KATAK, n).mean(axis=(1, 3), dtype=np.float32)


def ozgargan(a, b):
    if a is None or a.shape != b.shape:
        return np.ones(b.shape, bool)
    return np.abs(a - b) > 6


def kengaytir(m):
    """Niqobni har tomonga bir katak kengaytirish (video chetlari uchun)."""
    k = m.copy()
    k[1:] |= m[:-1]
    k[:-1] |= m[1:]
    n = k.copy()
    n[:, 1:] |= k[:, :-1]
    n[:, :-1] |= k[:, 1:]
    return n


def blok_ozgardi(farq, quti):
    x1, y1, x2, y2 = (v // KATAK for v in quti)
    return bool(farq[y1:y2 + 1, x1:x2 + 1].mean() > 0.15)


class Boshqaruv(QObject):
    natija = pyqtSignal(object)
    yashirish = pyqtSignal()
    xabar = pyqtSignal(str)
    buyruq = pyqtSignal(str)

    def __init__(self, cfg, tarjimon=None):
        super().__init__()
        self.cfg = cfg
        self.overlay = Overlay(cfg)
        self.suratchi = Suratchi()
        self.tarjimon = tarjimon or Tarjimon(cfg, self.xabar.emit)
        self.versiya, self.oxirgi = 0, 0.0
        self.qayta = False          # ekran o'zgarmasa ham qaytadan tarjima qilish
        self.asl = False            # foydalanuvchi asl matnni ko'ryapti
        self.tugadi = threading.Event()
        self.uygon = threading.Event()
        self.xabarlar = {}
        self.tray = None
        self.natija.connect(self._korsat)
        self.yashirish.connect(self.overlay.yashir)
        self.xabar.connect(self._xabar)
        self.buyruq.connect(self._buyruq)
        self._tray()
        self.tinglovchi = Tinglovchi(self._hodisa, self.xabar.emit,
                                     kengroq=not self.suratchi.kwin)
        self.ip = threading.Thread(target=self._ishla, daemon=True)
        self.ip.start()

    # --- boshqa oqimlardan ---
    def _hodisa(self):
        self.oxirgi = time.monotonic()
        self.versiya += 1
        self.yashirish.emit()

    def _ishla(self):
        while not self.tugadi.is_set():
            try:
                self._aylana()
            except Exception as e:
                traceback.print_exc()
                self.xabar.emit(f"Xato: {type(e).__name__}")
                self.tugadi.wait(2)

    def _tinch(self):
        """Ekran cfg.kutish soniya o'zgarmasa: (surat, ekran nomi, kichik, versiya, video joylari)."""
        eski, tinch, boshi, titroq = None, time.monotonic(), time.monotonic(), None
        while not self.tugadi.is_set():
            qoldi = self.oxirgi + self.cfg.kutish - time.monotonic()
            if qoldi > 0:
                self.tugadi.wait(qoldi)
                if not self.suratchi.kwin:
                    continue
            v = self.versiya
            img, ekran = self.suratchi.ol()
            if v != self.versiya:
                continue
            if not self.suratchi.kwin:
                return img, ekran, kichik(img), v, None
            m = kichik(img)
            hozir = time.monotonic()
            farq = ozgargan(eski, m)
            if eski is None or oxirgi_ozg.shape != farq.shape:
                oxirgi_ozg = np.full(farq.shape, -1e9)
            else:
                oxirgi_ozg[farq] = hozir
            # doim o'zgarib turadigan joy (video, animatsiya) 2 s dan keyin hisobga olinmaydi
            if eski is None or titroq.shape != farq.shape:
                titroq = np.zeros(farq.shape, np.float32)   # birinchi surat: taqqoslash yo'q
            else:
                titroq = titroq * 0.7 + farq * 0.3
            if hozir - max(boshi, self.oxirgi) > 2:
                farq = farq & (titroq < 0.3)
            if eski is None or farq.mean() > 0.003:
                tinch = hozir if eski is not None else max(self.oxirgi + self.cfg.kutish - 0.25,
                                                           hozir - self.cfg.kutish + 0.12)
            elif hozir - tinch >= self.cfg.kutish - 0.02 or hozir - boshi > 6:
                # tinchigan sahifada oxirgi paytda o'zgargan joy qolmaydi, videoda qoladi
                video = (titroq >= 0.3) | (oxirgi_ozg > hozir - self.cfg.kutish * 0.9)
                return img, ekran, m, v, kengaytir(video)
            eski = m
            self.tugadi.wait(0.12)
        return None

    def _aylana(self):
        t = self._tinch()
        if t is None:
            return
        img, ekran, asos, v, video = t
        if DEBUG:
            print(f"ekran tinchidi: {time.monotonic() - T0:.2f} s", flush=True)
        t0 = time.monotonic()
        bloklar = ocr.oqi(img, self.cfg.ocr_tillar, self.cfg.til, self.cfg.ocr_masshtab)
        t1 = time.monotonic()
        if v != self.versiya:
            return
        for b, j in zip(bloklar, self.tarjimon.tarjima([b.matn for b in bloklar])):
            b.tarjima = j
        if DEBUG:
            print(f"OCR {t1 - t0:.2f} s, tarjima {time.monotonic() - t1:.2f} s, "
                  f"{len(bloklar)} blok", flush=True)
        bloklar = [b for b in bloklar if b.tarjima]
        self.natija.emit((bloklar, img.shape[1], ekran, v))
        self._kuzat(bloklar, img.shape[1], ekran, asos, v, video)

    def _kuzat(self, bloklar, en, ekran, asos, v, video):
        """Tarjima ekranda: kontent o'zgarguncha kutadi."""
        qoldi, dog = bloklar, 0
        while not self.tugadi.is_set():
            if self.qayta:
                self.qayta = False
                return
            self.uygon.wait(SORASH if self.suratchi.kwin else 0.1)
            self.uygon.clear()
            if not self.suratchi.kwin:
                if v != self.versiya:
                    return
                continue
            if v != self.versiya:
                if time.monotonic() - self.oxirgi < self.cfg.kutish:
                    self.tugadi.wait(0.05)
                    continue
            v2 = self.versiya
            img, e2 = self.suratchi.ol()
            m = kichik(img)
            farq = ozgargan(asos, m)
            if video is not None and video.shape == farq.shape:
                farq &= ~video
            if e2 != ekran or farq.mean() > 0.04:
                self.yashirish.emit()
                return
            if v2 != v and v2 == self.versiya:
                v = v2          # aylantirildi, lekin ekran o'sha-o'sha: qayta ko'rsatamiz
                self.natija.emit((qoldi, en, ekran, v))
            yangi = [b for b in qoldi if not blok_ozgardi(farq, b.quti)]
            if len(yangi) != len(qoldi):    # shu joydagi matn o'zgardi
                qoldi = yangi
                self.natija.emit((qoldi, en, ekran, v))
            # kichik, lekin saqlanib qolgan o'zgarish (yangi xabar, menyu): qayta o'qiymiz
            if farq.mean() > 0.004:
                if dog and np.abs(dog_m - m).max() < 6:
                    return
                dog, dog_m = 1, m
            else:
                dog = 0

    # --- asosiy oqim ---
    def _korsat(self, n):
        bloklar, en, ekran, v = n
        if v == self.versiya and not self.asl:
            self.overlay.korsat(bloklar, en, ekran)
        elif v == self.versiya:
            self.overlay.q.bloklar, self.overlay.q.surat_en = bloklar, en

    def asl_almash(self):
        self.asl = not self.asl
        if self.asl:
            self.overlay.yashir()
        else:
            self.overlay.q.korinsin = True
            self.overlay.q.update()
        if self.tray:
            self.asl_amal.setChecked(self.asl)

    def _buyruq(self, b):
        if b == "asl":
            self.asl_almash()
        elif b == "yangila":
            self.yangila()
        elif b == "chiq":
            QApplication.quit()

    def yangila(self):
        """Sozlamalar oynasi saqlagach: qayta yoqmasdan yangi sozlamalarga o'tish."""
        try:
            self.cfg = config.yukla()
        except SystemExit as e:
            self.xabar.emit(str(e))
            return
        self.xabarlar.clear()
        self.tarjimon = Tarjimon(self.cfg, self.xabar.emit)
        self.overlay.q.rejim, self.overlay.q.oila = self.cfg.rejim, self.cfg.shrift
        self.qayta = True
        self._hodisa()

    def _xabar(self, matn):
        hozir = time.monotonic()
        if hozir - self.xabarlar.get(matn, -1e9) < 60:   # bir xil xabar daqiqada bir marta
            return
        self.xabarlar[matn] = hozir
        print(matn, flush=True)
        if self.tray:
            self.tray.showMessage("Ekran tarjimoni", matn, self.tray.icon(), 5000)

    def _tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon.fromTheme("preferences-desktop-locale"))
        self.tray.setToolTip("Ekran tarjimoni yoqilgan")
        self.menyu = QMenu()
        self.asl_amal = QAction("Asl matnni ko'rsatish", checkable=True)
        self.asl_amal.triggered.connect(self.asl_almash)
        soz = QAction("Sozlamalar...", self.menyu)
        soz.triggered.connect(lambda: subprocess.Popen([sys.executable, sys.argv[0], "--sozlama"]))
        chiq = QAction("O'chirish", self.menyu)
        chiq.triggered.connect(QApplication.quit)
        self.menyu.addActions([self.asl_amal, soz, chiq])
        self.tray.setContextMenu(self.menyu)
        self.tray.show()

    def toxtat(self):
        self.tugadi.set()
        self.uygon.set()
        self.tinglovchi.toxtat()
        self.ip.join(3)


def ishga_tushir(soket):
    app = QApplication(["ekran-tarjima"])
    app.setDesktopFileName("ekran-tarjima")
    app.setQuitOnLastWindowClosed(False)
    b = Boshqaruv(config.yukla())
    if DEBUG:
        print(f"tayyor: {time.monotonic() - T0:.2f} s", flush=True)

    def tingla():
        while True:
            try:
                c, _ = soket.accept()
                with c:
                    c.settimeout(1)
                    b.buyruq.emit(c.recv(16).decode("ascii", "ignore"))
            except socket.timeout:
                continue
            except OSError:
                return

    threading.Thread(target=tingla, daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    uygotgich = QTimer()          # Python signallari ishlashi uchun
    uygotgich.timeout.connect(lambda: None)
    uygotgich.start(200)
    kod = app.exec()
    b.toxtat()
    return kod
