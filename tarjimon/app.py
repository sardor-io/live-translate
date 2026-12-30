"""Boshqaruv: hodisa -> yashirish -> ekran tinchishi -> surat -> OCR -> tarjima -> overlay."""
import copy
import os
import signal
import socket
import subprocess
import sys
import threading
import time

import numpy as np
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import config, ocr, xatolar
from .capture import Suratchi
from .overlay import Overlay
from .qulf import ochiqmi
from .scroll import Tinglovchi
from .translate import Tarjimon, dam_fayli

SORASH = 0.35        # ekran o'zgarishini tekshirish oralig'i, soniya
T0 = time.monotonic()
DEBUG = bool(os.environ.get("TARJIMON_DEBUG"))
QULASH = (signal.SIGSEGV, signal.SIGABRT, signal.SIGBUS, signal.SIGILL, signal.SIGFPE)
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


def tegdi(farq, quti):
    x1, y1, x2, y2 = (v // KATAK for v in quti)
    return bool(farq[y1:y2 + 1, x1:x2 + 1].any())


def parcha(img, quti):
    x1, y1, x2, y2 = quti
    p = img[y1:y2, x1:x2].astype(np.float32)
    return p[:, :, 0] * 2 + p[:, :, 1] * 3 + p[:, :, 2]


def matn_osha(img, b):
    """Blokdagi yozuv o'zgarmaganmi. Rang, fon yoki yorqinlik o'zgarishi (sichqoncha ostida) hisobmas.

    Bo'lak-bo'lak solishtiriladi: oynacha abzatsning bir burchagini yopsa ham sezilsin.
    """
    a, y = b.iz, parcha(img, b.quti)
    if a.shape != y.shape:
        return False
    kuchlar, mos = [], []
    for t in range(0, a.shape[0], 24):
        for l in range(0, a.shape[1], 40):
            p, q = a[t:t + 24, l:l + 40], y[t:t + 24, l:l + 40]
            p, q = p - p.mean(), q - q.mean()
            pp, qq = float((p * p).sum()), float((q * q).sum())
            kuchlar.append(pp)
            mos.append(pp > 0 and qq > 0 and abs(float((p * q).sum())) > 0.6 * (pp * qq) ** 0.5)
    yozuvli = np.array(kuchlar) > 0.15 * max(kuchlar)      # bo'sh bo'laklar hisobga olinmaydi
    return max(kuchlar) > 0 and bool(np.array(mos)[yozuvli].mean() > 0.9)


def ranglash(img, b):
    """Blok ranglarini hozirgi ekranga moslash. O'zgargan bo'lsa True."""
    y = copy.copy(b)
    ocr._ranglar(img, y)
    if (y.fon, y.rang, y.murakkab) == (b.fon, b.rang, b.murakkab):
        return False
    b.fon, b.rang, b.murakkab = y.fon, y.rang, y.murakkab
    return True


def kesishadi(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Boshqaruv(QObject):
    natija = pyqtSignal(object)
    yashirish = pyqtSignal()
    xabar = pyqtSignal(str)
    buyruq = pyqtSignal(str)
    holat = pyqtSignal(str, str)

    def __init__(self, cfg, tarjimon=None):
        super().__init__()
        self.cfg = cfg
        self.overlay = Overlay(cfg)
        self.suratchi = Suratchi()
        self.tarjimon = tarjimon or Tarjimon(cfg, self.xabar.emit, dam_fayli())
        self.versiya, self.oxirgi = 0, 0.0
        self.qayta = False          # ekran o'zgarmasa ham qaytadan tarjima qilish
        self.faol = False           # "Tarjima qilish" bosilganmi
        self.bekor = threading.Event()
        self.eski = None            # oxirgi o'qilgan ekran: (bloklar, kichik surat, monitor, til)
        self.tugadi = threading.Event()
        self.uygon = threading.Event()
        self.xabarlar = {}
        self.tray = None
        self.oynalar = {}           # ochiq yordamchi oynalar: nomi -> jarayon
        self.davom = False          # ular yopilgach tarjima davom etsinmi
        self.oyna_soat = QTimer(self, interval=150)
        self.oyna_soat.timeout.connect(self._oyna_kut)
        self.natija.connect(self._korsat)
        self.yashirish.connect(self.overlay.yashir)
        self.xabar.connect(self._xabar)
        self.buyruq.connect(self._buyruq)
        self.holat.connect(self._holat)
        panel = self.overlay.panel
        panel.almash.connect(self.almash)
        panel.tilTanla.connect(self.til)
        panel.matn.connect(lambda: self._oyna("matn"))
        panel.sozlama.connect(lambda: self._oyna("sozlama"))
        panel.chiq.connect(QApplication.quit)
        self.overlay.ekranga(self.suratchi.ekran)
        self.overlay.faol(False)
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
            if not self.faol:
                self.uygon.wait(0.5)
                self.uygon.clear()
                continue
            try:
                self._aylana()
            except Exception as e:
                xatolar.yoz(e)
                self.holat.emit(f"Xato: {type(e).__name__}", "xato")
                self.tugadi.wait(2)

    def _tinch(self):
        """Ekran cfg.kutish soniya o'zgarmasa: (surat, ekran nomi, kichik, versiya, video joylari)."""
        eski, tinch, boshi, titroq = None, time.monotonic(), time.monotonic(), None
        oqildi = None
        while self.faol and not self.tugadi.is_set():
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
            if eski is None or farq.mean() > 0.006:
                tinch = hozir if eski is not None else max(self.oxirgi + self.cfg.kutish - 0.25,
                                                           hozir - self.cfg.kutish + 0.12)
            elif hozir - tinch >= self.cfg.kutish - 0.02 or hozir - boshi > 6:
                # tinchigan sahifada oxirgi paytda o'zgargan joy qolmaydi, videoda qoladi
                video = (titroq >= 0.3) | (oxirgi_ozg > hozir - self.cfg.kutish * 0.9)
                return img, ekran, m, v, kengaytir(video)
            elif oqildi != v and hozir - self.oxirgi > 0.2:
                # kutish vaqti bekor ketmasin: qatorlar oldindan o'qilib, xotirada turadi
                oqildi = v
                self._oqi(img)
            eski = m
            self.tugadi.wait(0.12)
        return None

    def _oqi(self, img, qism=False):
        return ocr.oqi(img, self.cfg.ocr_tillar, self.cfg.til, self.cfg.ocr_masshtab, qism)

    def _aylana(self):
        t = self._tinch()
        if t is None:
            return
        img, ekran, asos, v, video = t
        t0, til = time.monotonic(), self.cfg.til
        if self.eski and self.eski[2:] == (ekran, til) and not (
                ozgargan(self.eski[1], asos) & (True if video is None else ~video)).any():
            bloklar = self.eski[0]          # ekran o'sha: qayta o'qish shart emas
            for b in bloklar:
                ranglash(img, b)
        else:
            self.holat.emit("Matn o'qilmoqda...", "ish")
            bloklar = self._oqi(img)
            for b in bloklar:
                b.iz = parcha(img, b.quti)
            self.eski = (bloklar, asos, ekran, til)
        if DEBUG:
            print(f"OCR {time.monotonic() - t0:.2f} s, {len(bloklar)} blok", flush=True)
        if v != self.versiya:
            return
        if not bloklar:
            self.holat.emit("Tarjima qilinadigan matn topilmadi", "tayyor")
        # tarjima alohida oqimda: ekran o'zgarsa bekor qilinadi
        self.bekor = bekor = threading.Event()
        self.keldi = threading.Event()
        if bloklar:
            threading.Thread(target=self._tarjima, args=(bloklar, bekor, self.keldi),
                             daemon=True).start()
        try:
            self._kuzat(bloklar, img.shape[1], ekran, asos, v, video, self.keldi)
        finally:
            bekor.set()

    def _tarjima(self, bloklar, bekor, keldi, jim=False):
        """jim: ekranning kichik qismi yangilandi, paneldagi holat o'zgarmaydi."""
        joy = {}
        for b in bloklar:
            joy.setdefault(b.matn, []).append(b)
        t0, soni = time.monotonic(), [0]
        if not jim:
            self.holat.emit("Tarjima qilinmoqda...", "ish")

        def har(matn, j):
            for b in joy[matn]:
                b.tarjima = j
            soni[0] += 1
            if not jim and not bekor.is_set():
                self.holat.emit(f"Tarjima qilinmoqda... {soni[0]}/{len(joy)}", "ish")

        tarjimon = self.tarjimon
        try:
            tarjimon.tarjima(list(joy), har, bekor)
        except Exception as e:
            xatolar.yoz(e)
            tarjimon.xato = f"Dastur xatosi: {type(e).__name__}"
        if DEBUG:
            print(f"tarjima {time.monotonic() - t0:.2f} s, {soni[0]}/{len(joy)}", flush=True)
        if bekor.is_set():
            return
        # hammasi birdaniga ko'rsatiladi: birin-ketin almashishi o'qishga xalaqit beradi
        keldi.set()
        self.uygon.set()
        if jim:
            return
        if soni[0] and tarjimon.xato and tarjimon.qoldi:
            self.holat.emit(f"{soni[0]} ta tarjima qilindi, {len(tarjimon.qoldi)} ta qoldi. {tarjimon.xato}", "xato")
        elif soni[0]:
            self.holat.emit(f"Tarjima qilindi ({soni[0]} ta)", "tayyor")
        elif tarjimon.xato:
            self.holat.emit(f"Tarjima bo'lmadi. {tarjimon.xato}", "xato")
        else:
            self.holat.emit("Tarjima qilinadigan matn topilmadi", "tayyor")

    def _kuzat(self, bloklar, en, ekran, asos, v, video, keldi):
        """Tarjima ekranda: sahifa almashguncha kutadi, kichik o'zgarishlarni joyida yangilaydi."""
        qoshimcha = []              # keyin paydo bo'lgan yozuvlar (izoh oynachasi, menyu, xabar)
        yopiq, tekkan = set(), set()    # ustini boshqa narsa yopgan / hozir o'zgargan bloklar (id)
        oldingi = korilgan = asos

        def chiz():
            if self.qayta:          # til yoki sozlama almashdi: eski tarjima qayta chiqmasin
                return
            self.natija.emit(([b for b in bloklar if id(b) not in yopiq] + qoshimcha, en, ekran, v))

        while self.faol and not self.tugadi.is_set():
            if self.qayta:
                self.qayta = False
                return
            if keldi.is_set():
                keldi.clear()
                chiz()
            self.uygon.wait(SORASH if self.suratchi.kwin else 0.1)
            self.uygon.clear()
            if self.qayta:
                continue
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
            if e2 != ekran:
                self.yashirish.emit()
                return
            m = kichik(img)
            farq = ozgargan(asos, m)
            if video is not None and video.shape == farq.shape:
                farq &= ~video

            # tegilgan bloklar: yozuv o'shami (faqat rangi o'zgargan) yoki boshqa narsami
            yangi_yopiq, yangi_tekkan, ozgardi = set(), set(), False
            for b in bloklar:
                t = tegdi(farq, b.quti)
                if t:
                    yangi_tekkan.add(id(b))
                    if not matn_osha(img, b):
                        yangi_yopiq.add(id(b))
                        continue
                if t or id(b) in tekkan:
                    ozgardi |= ranglash(img, b)
            if farq.mean() > 0.04 and len(yangi_yopiq) >= 0.4 * len(bloklar):
                self.yashirish.emit()       # sahifa almashdi yoki aylantirildi
                return
            qoldi = [b for b in qoshimcha if matn_osha(img, b)]
            for b in qoldi:
                ozgardi |= ranglash(img, b)
            ozgardi |= yangi_yopiq != yopiq or len(qoldi) != len(qoshimcha)
            yopiq, tekkan, qoshimcha = yangi_yopiq, yangi_tekkan, qoldi
            if v2 == self.versiya and (ozgardi or v2 != v):
                v = v2          # v2 != v: aylantirildi, lekin ekran o'sha-o'sha
                chiz()

            # tinchigan va hali o'qilmagan yangi joy: faqat o'shani o'qiymiz
            joy = farq & ~ozgargan(oldingi, m) & ozgargan(korilgan, m)
            oldingi = m
            if joy.mean() > 0.003:
                korilgan = m
                yangi = self._qism(img, joy, [b for b in bloklar if id(b) not in yopiq] + qoshimcha)
                if yangi and v == self.versiya:
                    qoshimcha = qoshimcha + yangi
                    threading.Thread(target=self._tarjima, daemon=True,
                                     args=(yangi, self.bekor, keldi, True)).start()

    def _qism(self, img, joy, ochiq):
        """Ekranning faqat o'zgargan qismini o'qish; joyida turgan bloklar qaytarilmaydi."""
        ys, xs = np.nonzero(joy.any(axis=1))[0], np.nonzero(joy.any(axis=0))[0]
        x1, y1, x2, y2 = (int(v) * KATAK for v in (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1))
        qism = img[y1:y2, x1:x2]
        t0 = time.monotonic()
        out = []
        for b in self._oqi(qism, True):
            b.iz = parcha(qism, b.quti)
            b.sur(x1, y1)
            if not any(kesishadi(b.quti, o.quti) for o in ochiq):
                out.append(b)
        if DEBUG:
            print(f"qism {x2 - x1}x{y2 - y1}: {time.monotonic() - t0:.2f} s, {len(out)} yangi", flush=True)
        return out

    # --- asosiy oqim ---
    def _korsat(self, n):
        bloklar, en, ekran, v = n
        if v == self.versiya and self.faol:
            self.overlay.korsat([b for b in bloklar if b.tarjima], en, ekran)

    def almash(self):
        """Tarjima qilish <-> asl matn."""
        self.faol = not self.faol
        self.qayta = False
        self.versiya += 1
        self.overlay.yashir()
        self.overlay.faol(self.faol)
        self._holat("Boshlanmoqda..." if self.faol else "", "ish" if self.faol else "kutish")
        if not self.faol:
            self.bekor.set()
        self.uygon.set()
        if self.tray:
            self.tarjima_amal.setText("Asl matn" if self.faol else "Tarjima qilish")

    def _holat(self, matn, tur):
        if self.faol or not matn:       # to'xtatilgandan keyin kelgan eski xabarlar kerak emas
            self.overlay.holat(matn, tur)

    def _oyna(self, nom):
        """Yordamchi oyna ("sozlama" yoki "matn"). U ochiq turganda panel va tarjima yashirin."""
        if nom in self.oynalar:
            return
        if not self.oynalar:
            self.davom = self.faol
            if self.faol:
                self.almash()       # o'z oynamizni tarjima qilib qo'ymaylik
            self.overlay.chetga(True)
        self.oynalar[nom] = subprocess.Popen([sys.executable, sys.argv[0], f"--{nom}", "--ichki"])
        self.oyna_soat.start()

    def _oyna_kut(self):
        for nom, p in list(self.oynalar.items()):
            if p.poll() is not None and not ochiqmi(nom):
                del self.oynalar[nom]
                if -p.returncode in QULASH:
                    self.xabar.emit("Oyna kutilmaganda yopildi. Qayta ochib ko'ring")
        if not self.oynalar:
            self._qayt(self.davom)

    def _qayt(self, davom):
        """Panelni qaytarish; oyna ochilishidan oldin tarjima yoqiq bo'lsa, u ham davom etadi."""
        self.oyna_soat.stop()
        self.oynalar.clear()
        self.overlay.chetga(False)
        if davom:
            self.almash()

    def _buyruq(self, b):
        if self.oynalar and b in ("asl", "chiq"):
            # panel yashirin: tezkor tugma avval uni qaytaradi, bilintirmay o'chirib qo'ymaydi
            self._qayt(b == "asl")
            return
        if b in ("sozlama", "matn"):
            self._oyna(b)
        if b == "asl":
            self.almash()
        elif b == "yangila":
            self.yangila()
        elif b.startswith("til "):
            self.til(b[4:].strip())
        elif b == "chiq":
            QApplication.quit()

    def til(self, kod):
        """Tarjima tilini almashtirish: saqlanadi, yoqiq bo'lsa ekran darhol qayta tarjima qilinadi."""
        if kod not in config.TILLAR or kod == self.cfg.til:
            return
        try:
            c = config.yukla()
            c.til = kod
            config.saqla(c)
        except (SystemExit, OSError) as e:
            self.xabar.emit(f"Til saqlanmadi: {e}")
            return
        kesh = self.tarjimon.kesh
        self.yangila(kutma=True)
        self.tarjimon.kesh = kesh       # kalitida til bor: avvalgi tilga qaytish tez bo'ladi
        if self.faol:
            self._holat("Til almashtirilmoqda...", "ish")

    def yangila(self, kutma=False):
        """Sozlamalar oynasi saqlagach: qayta yoqmasdan yangi sozlamalarga o'tish."""
        try:
            self.cfg = config.yukla()
        except SystemExit as e:
            self.xabar.emit(str(e))
            return
        self.xabarlar.clear()
        self.eski = None
        if not kutma:       # sozlama saqlandi: kalit tuzatilgan bo'lishi mumkin, hammasi qayta sinalsin
            try:
                os.unlink(dam_fayli())
            except OSError:
                pass
        self.tarjimon = Tarjimon(self.cfg, self.xabar.emit, dam_fayli())
        self.overlay.q.rejim, self.overlay.q.oila = self.cfg.rejim, self.cfg.shrift
        self.overlay.til(self.cfg.til)
        self.qayta = self.faol
        self.bekor.set()
        if kutma:           # ekran o'zgarmagan: tinchishini kutish shart emas
            self.versiya += 1
            self.overlay.yashir()
            self.uygon.set()
        else:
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
        self.tarjima_amal = QAction("Tarjima qilish", self.menyu)
        self.tarjima_amal.triggered.connect(self.almash)
        soz = QAction("Sozlamalar...", self.menyu)
        soz.triggered.connect(lambda: self._oyna("sozlama"))
        matn = QAction("Matn tarjimasi", self.menyu)
        matn.triggered.connect(lambda: self._oyna("matn"))
        chiq = QAction("O'chirish", self.menyu)
        chiq.triggered.connect(QApplication.quit)
        self.menyu.addActions([self.tarjima_amal, matn, soz, chiq])
        self.tray.setContextMenu(self.menyu)
        self.tray.show()

    def toxtat(self):
        self.tugadi.set()
        self.uygon.set()
        self.tinglovchi.toxtat()
        self.ip.join(3)


def ishga_tushir(soket, darhol=False):
    app = QApplication(["ekran-tarjima"])
    app.setDesktopFileName("ekran-tarjima")
    app.setQuitOnLastWindowClosed(False)
    b = Boshqaruv(config.yukla())
    if darhol:
        QTimer.singleShot(0, b.almash)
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
