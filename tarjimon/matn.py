"""Matn tarjimasi oynasi: yozilgan yoki joylangan matn. Faqat tugma bosilganda yuboriladi."""
import sys
import threading
import time
from difflib import SequenceMatcher

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QPlainTextEdit,
                             QProgressBar, QToolButton, QVBoxLayout, QWidget)

from . import config, filtr
from .ikonka import ikon
from .qulf import qulfla
from .translate import Tarjimon, dam_fayli
from .translate.mymemory import _bolak

BOLAK = 1500        # uzun abzats shuncha belgidan gap chegarasida bo'linadi


def tarjima_qil(tarjimon, matn, bekor=None):
    """(tarjima, tarjima bo'lmagan bo'laklar soni). Qatorlar, bo'sh joylar va abzatslar saqlanadi."""
    qatorlar = [(q[:len(q) - len(q.lstrip())], _bolak(q.strip(), BOLAK)) for q in matn.split("\n")]
    hammasi = [b for _, bolaklar in qatorlar for b in bolaklar]
    j = dict(zip(hammasi, tarjimon.tarjima(hammasi, bekor=bekor))) if hammasi else {}
    return ("\n".join(bosh + " ".join(j[b] or b for b in bolaklar) for bosh, bolaklar in qatorlar),
            len(tarjimon.qoldi))


def avto(tarjimon, matn, til, boshqa, bekor=None):
    """Matn tili noma'lum: yo'nalishni aniqlab tarjima qiladi. tarjimon(manba, til) -> Tarjimon.

    Qaytaradi: (tarjima, xato, aniqlangan manba, tarjima tili, tuzatilgan imlo)."""
    def tarj(manba, tilga, m=matn):
        t = tarjimon(manba, tilga)
        j, qoldi = tarjima_qil(t, m, bekor)
        return j, (t.xato or "tarjima bo'lmadi") if qoldi else ""

    bir = filtr.bir_xil
    chet = boshqa if til == "uz" else til
    if til == "uz" and filtr.ozbekcha(matn):
        return *tarj("uz", chet), "uz", chet, ""
    j, xato = tarj("", til)
    if xato or not bir(matn, j):
        return j, xato, "", til, ""
    # o'zgarmadi: matn shu tilda yozilgan, o'zbekcha yoki imlosi xato
    if til != "uz":
        k, xato = tarj(til, "uz")
        if not xato and not bir(matn, k):
            return k, "", til, "uz", ""
    k, xato = tarj("uz", chet)
    if xato or bir(matn, k):
        return j, xato, "", til, ""
    if "\n" not in matn and SequenceMatcher(None, matn.lower(), k.lower()).ratio() >= 0.7:
        # "helo" -> "hello": chet so'zi xato yozilgan. "kompyuter" -> "computer" esa o'zbekcha:
        # uni qaytarib o'girsak, yana o'zi chiqadi
        u, xato = tarj(chet, "uz", k)
        if not xato and not bir(k, u) and not bir(matn, u):
            return u, "", chet, "uz", k
    return k, "", "uz", chet, ""


class Oyna(QWidget):
    tayyor = pyqtSignal(int, tuple)         # so'rov raqami, avto() natijasi

    def __init__(self, cfg):
        super().__init__()
        self.cfg, self.raqam, self.bekor, self.tarjimonlar = cfg, 0, threading.Event(), {}
        self.ish = None         # hozir tarjima qilinayotgan (matn, til)
        self.setWindowTitle("Matn tarjimasi")
        self.resize(620, 520)
        self.kirish = QPlainTextEdit(placeholderText="Matn")
        self.chiqish = QPlainTextEdit(readOnly=True)
        for m, nom in ((self.kirish, "Tarjima qilinadigan matn"), (self.chiqish, "Tarjima")):
            f = m.font()
            f.setPixelSize(16)
            m.setFont(f)
            m.setAccessibleName(nom)
        self.kirish.setTabChangesFocus(True)
        self.manba, self.til = QComboBox(), QComboBox()
        self.manba.addItem("Avto", "")
        for c, izoh in ((self.manba, "Matn tili"), (self.til, "Tarjima tili")):
            for k, n in config.TILLAR.items():
                c.addItem(n, k)
            c.setToolTip(izoh)
            c.setAccessibleName(izoh)
        self.til.setCurrentIndex(max(0, self.til.findData(cfg.matn_til or cfg.til)))
        self.til.activated.connect(self._til)
        self.manba.activated.connect(self._qayta)
        # o'zbekcha matn yozilganda tarjima shu tilga o'tadi
        self.boshqa = self.til.currentData() if self.til.currentData() != "uz" else "en"
        self.almash = self._tugma("almashtirish", "Tillarni almashtirish", self._almash)
        self.bosish = self._tugma("tarjima", "Tarjima qilish (Ctrl+Enter)", self.tarjima, "#ffffff")
        self.bosish.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.bosish.setStyleSheet(
            "QToolButton{background:#2857d0;color:white;font-weight:600;border:none;border-radius:19px;padding:8px 18px}"
            "QToolButton:hover{background:#3b6df0}QToolButton:pressed{background:#173a94}"
            "QToolButton:disabled{background:#9aa7cc;color:#eef1fa}")
        self.yugurish = QProgressBar(minimum=0, maximum=0, textVisible=False)
        self.yugurish.setFixedHeight(5)
        self.yugurish.setStyleSheet("QProgressBar{border:none;background:transparent}"
                                    "QProgressBar::chunk{background:#2857d0;border-radius:2px}")
        joy = self.yugurish.sizePolicy()
        joy.setRetainSizeWhenHidden(True)
        self.yugurish.setSizePolicy(joy)
        self.joyla = self._tugma("joylash", "Nusxalangan matnni qo'yib, tarjima qilish", self._joyla)
        self.tozala = self._tugma("yopish", "Tozalash", self._tozala)
        self.nusxa = self._tugma("nusxa", "Tarjimani nusxalash", self._nusxa)
        self.holat = QLabel("", textFormat=Qt.TextFormat.PlainText, wordWrap=True)
        ust, orta, ost = QHBoxLayout(), QHBoxLayout(), QHBoxLayout()
        orta.addWidget(self.joyla)
        orta.addWidget(self.tozala)
        orta.addStretch(1)
        orta.addWidget(self.manba)
        orta.addWidget(self.almash)
        orta.addWidget(self.til)
        orta.addWidget(self.bosish)
        ost.addWidget(self.holat, 1)
        ost.addWidget(self.nusxa)
        q = QVBoxLayout(self)
        q.setContentsMargins(14, 14, 14, 10)
        q.setSpacing(10)
        q.addWidget(self.kirish, 1)
        q.addLayout(orta)
        q.addWidget(self.yugurish)
        q.addWidget(self.chiqish, 1)
        q.addLayout(ost)
        for t in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(t), self, self.tarjima)
        self.kirish.textChanged.connect(self._yangila)
        self.chiqish.textChanged.connect(self._yangila)
        self.tayyor.connect(self._tayyor)
        self._yangila()
        self.kirish.setFocus()

    def _tugma(self, nom, izoh, ish, rang=None):
        b = QToolButton(autoRaise=True)
        b.setIcon(ikon(nom, rang))
        b.setIconSize(QSize(22, 22))
        b.setToolTip(izoh)
        b.setAccessibleName(izoh)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda: ish())
        return b

    def _sorov(self):
        return self.kirish.toPlainText().rstrip(), self.manba.currentData(), self.til.currentData()

    def _til_qoy(self, kod):
        self.til.setCurrentIndex(self.til.findData(kod))
        if kod != "uz":
            self.boshqa = kod

    def _yangila(self):
        bor = bool(self.kirish.toPlainText().strip())
        band = self.ish is not None and self.ish == self._sorov()
        self.bosish.setEnabled(bor and not band)
        self.bosish.setText("Kuting..." if band else "Tarjima")
        self.yugurish.setVisible(self.ish is not None)
        self.chiqish.setPlaceholderText("Tarjima qilinmoqda..." if self.ish else "")
        self.tozala.setEnabled(bor or bool(self.chiqish.toPlainText()))
        self.nusxa.setEnabled(bool(self.chiqish.toPlainText()))

    def _xabar(self, matn, xato=False):
        self.holat.setText(matn)
        self.holat.setStyleSheet("color: #d64545" if xato else "")

    def _til(self):
        """Tanlangan til eslab qolinadi (ekran tarjimasi tiliga tegmaydi)."""
        self._til_qoy(self.til.currentData())
        try:
            c = config.yukla()
            c.matn_til = self.til.currentData()
            config.saqla(c)
        except (SystemExit, OSError) as e:
            print(f"til saqlanmadi: {e}", flush=True)
        self._qayta()

    def _almash(self):
        """Tillar o'rnini almashtirish, tarjima asl matn o'rniga o'tadi."""
        manba, til = self.manba.currentData(), self.til.currentData()
        yangi = manba or (self.boshqa if til == "uz" else "uz")
        self.manba.setCurrentIndex(self.manba.findData(til if manba else ""))
        self._til_qoy(yangi)
        if m := self.chiqish.toPlainText():
            self.kirish.setPlainText(m)
        self._qayta()

    def _qayta(self):
        if self.chiqish.toPlainText() or self.ish:
            self.tarjima()
        self._yangila()

    def _joyla(self):
        if m := QApplication.clipboard().text():
            self.kirish.setPlainText(m)
            self.tarjima()

    def _tozala(self):
        self.bekor.set()
        self.raqam += 1
        self.ish = None
        self.kirish.clear()
        self.chiqish.clear()
        self._xabar("")
        self.kirish.setFocus()

    def _nusxa(self):
        QApplication.clipboard().setText(self.chiqish.toPlainText())
        self._xabar("✓ Nusxalandi")

    def _tarjimon(self, manba, til):
        """Har yo'nalish uchun bitta: keshi saqlanadi."""
        if (manba, til) not in self.tarjimonlar:
            c = config.Config(**{**vars(self.cfg), "til": til})
            c.manba = manba
            self.tarjimonlar[manba, til] = Tarjimon(c, lambda m: print(m, flush=True), dam_fayli())
        return self.tarjimonlar[manba, til]

    def tarjima(self):
        matn, manba, til = self._sorov()
        if not matn.strip() or self.ish == (matn, manba, til):  # qayta bosish ketayotgan tarjimani uzmasin
            return
        self.bekor.set()
        self.bekor = bekor = threading.Event()
        self.raqam += 1
        raqam, boshqa = self.raqam, self.boshqa
        self.chiqish.clear()
        if manba == til:
            self.ish = None
            self._yangila()
            self._xabar("⚠ Ikkala til bir xil", True)
            return
        self.ish, self.boshi = (matn, manba, til), time.monotonic()
        self._xabar("")
        self._yangila()

        def ish():
            try:
                if manba:
                    t = self._tarjimon(manba, til)
                    j, qoldi = tarjima_qil(t, matn, bekor)
                    n = (j, (t.xato or "tarjima bo'lmadi") if qoldi else "", "", til, "")
                else:
                    n = avto(self._tarjimon, matn, til, boshqa, bekor)
            except Exception as e:
                n = ("", type(e).__name__, "", til, "")
            if not bekor.is_set():
                try:
                    self.tayyor.emit(raqam, n)
                except RuntimeError:
                    pass        # oyna yopilgan

        threading.Thread(target=ish, daemon=True).start()

    def _tayyor(self, raqam, natija):
        if raqam != self.raqam:
            return
        javob, xato, aniq, til, imlo = natija
        matn, self.ish = self.ish[0], None
        ozgarmadi = filtr.bir_xil(matn, javob)
        self._til_qoy(til)
        self.chiqish.setPlainText("" if xato and ozgarmadi else javob)
        self._yangila()
        if xato:
            self._xabar(("⚠ Bir qismi tarjima bo'lmadi. " if self.chiqish.toPlainText() else "⚠ ") + xato, True)
        elif ozgarmadi:
            self._xabar("⚠ Matn o'zgarmadi. Imlosini tekshiring yoki tilini tanlang", True)
        else:
            yon = f"“{imlo}” deb tushunildi   " if imlo else \
                f"{config.TILLAR[aniq]} → {config.TILLAR[til]}   " if aniq else ""
            self._xabar(f"✓ {yon}{time.monotonic() - self.boshi:.1f} s")


def och():
    qulf = qulfla("matn")
    if qulf is None:
        print("Matn oynasi allaqachon ochiq")
        return 0
    app = QApplication(["ekran-tarjima-matn"])
    app.setDesktopFileName("ekran-tarjima")
    o = Oyna(config.yukla())
    o.show()
    kod = app.exec()
    sys.stdout.flush()
    return kod
