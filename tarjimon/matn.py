"""Matn tarjimasi oynasi: yozilgan yoki joylangan matn. Faqat tugma bosilganda yuboriladi."""
import sys
import threading
import time
from difflib import SequenceMatcher

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QKeySequence, QPainter, QPalette, QShortcut
from PyQt6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit,
                             QProgressBar, QToolButton, QVBoxLayout, QWidget)

from . import config, filtr, xatolar
from .ikonka import ikon, surat
from .qulf import qulfla
from .translate import Tarjimon, dam_fayli
from .translate.mymemory import _bolak

KOK = "#2857d0"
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


class Til(QComboBox):
    """Til tanlash: yumaloq, yozuvi o'rtada. Ro'yxati tizimniki."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fon = self.palette().color(QPalette.ColorRole.WindowText)
        fon.setAlpha(34 if self.underMouse() else 18)
        p.setPen(QColor(KOK) if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(fon)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 17, 17)
        p.setPen(self.palette().color(QPalette.ColorRole.WindowText))
        en = min(p.fontMetrics().horizontalAdvance(self.currentText()), self.width() - 44)
        x = (self.width() - en - 20) / 2
        p.drawText(QRectF(x, 0, en + 1, self.height()), Qt.AlignmentFlag.AlignVCenter, self.currentText())
        p.drawPixmap(QPointF(x + en + 4, (self.height() - 16) / 2), surat("pastga", px=16))


class Holat(QLabel):
    def hasHeightForWidth(self):
        return False        # aks holda uzun xabar kartochkalar balandligini siljitadi


class Oyna(QWidget):
    tayyor = pyqtSignal(int, tuple)         # so'rov raqami, avto() natijasi

    def __init__(self, cfg):
        super().__init__()
        self.cfg, self.raqam, self.bekor, self.tarjimonlar = cfg, 0, threading.Event(), {}
        self.ish = None         # hozir tarjima qilinayotgan (matn, til)
        self.setWindowTitle("Matn tarjimasi")
        self.resize(420, 360)
        self.setMinimumSize(340, 280)
        qora = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
        chiziq = "rgba(255,255,255,30)" if qora else "rgba(0,0,0,26)"
        self.setStyleSheet(f"""
            #karta, #natija {{ border: 1px solid {chiziq}; border-radius: 14px; background: palette(base); }}
            #natija {{ background: {'#263150' if qora else '#e9eefc'}; border-color: transparent; }}
            QPlainTextEdit {{ background: transparent; border: none; }}
            #holat {{ color: {'#a9b0c0' if qora else '#5b6275'}; font-size: 12px; }}
            #holat[xato="true"] {{ color: {'#ff8a80' if qora else '#b3261e'}; }}
            #kichik {{ border: 1px solid transparent; border-radius: 15px; padding: 5px; background: transparent; }}
            #kichik:hover {{ background: {chiziq}; }}
            #kichik:focus {{ border-color: {KOK}; }}
        """)
        self.kirish = QPlainTextEdit(placeholderText="Matn yozing yoki joylang")
        self.chiqish = QPlainTextEdit(readOnly=True)
        for m, nom in ((self.kirish, "Tarjima qilinadigan matn"), (self.chiqish, "Tarjima")):
            f = m.font()
            f.setPixelSize(15)
            m.setFont(f)
            m.setAccessibleName(nom)
        self.kirish.setTabChangesFocus(True)
        self.manba, self.til = Til(), Til()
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
        self.bosish.setObjectName("asosiy")
        self.bosish.setIconSize(QSize(16, 16))
        self.bosish.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.bosish.setStyleSheet(
            "QToolButton{background:#2857d0;color:white;font-weight:600;border:none;border-radius:15px;padding:6px 14px}"
            "QToolButton:hover{background:#3b6df0}QToolButton:pressed{background:#173a94}"
            "QToolButton:disabled{background:#9aa7cc;color:#eef1fa}")
        self.yugurish = QProgressBar(minimum=0, maximum=0, textVisible=False)
        self.yugurish.setFixedHeight(3)
        self.yugurish.setStyleSheet("QProgressBar{border:none;background:transparent}"
                                    "QProgressBar::chunk{background:#2857d0;border-radius:1px}")
        joy = self.yugurish.sizePolicy()
        joy.setRetainSizeWhenHidden(True)
        self.yugurish.setSizePolicy(joy)
        self.joyla = self._tugma("joylash", "Nusxalangan matnni qo'yib, tarjima qilish", self._joyla)
        self.tozala = self._tugma("yopish", "Tozalash", self._tozala)
        self.nusxa = self._tugma("nusxa", "Tarjimani nusxalash", self._nusxa)
        self.holat = Holat("", objectName="holat", textFormat=Qt.TextFormat.PlainText, wordWrap=True)
        self.holat.setIndent(4)
        self.holat.setFixedHeight(34)       # doim ikki qatorlik joy
        ust = QHBoxLayout()
        ust.setSpacing(4)
        ust.addWidget(self.manba, 1)
        ust.addWidget(self.almash)
        ust.addWidget(self.til, 1)
        q = QVBoxLayout(self)
        q.setContentsMargins(12, 12, 12, 12)
        q.setSpacing(5)
        q.addLayout(ust)
        q.addSpacing(3)
        q.addWidget(self._karta("karta", self.kirish, self.joyla, self.tozala, None, self.bosish), 1)
        q.addWidget(self.yugurish)
        q.addWidget(self._karta("natija", self.chiqish, self.holat, self.nusxa), 1)
        for t in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(t), self, self.tarjima)
        self.kirish.textChanged.connect(self._yangila)
        self.chiqish.textChanged.connect(self._yangila)
        self.tayyor.connect(self._tayyor)
        self._yangila()
        self.kirish.setFocus()

    def _karta(self, nom, matn, *ost):
        """Matn va uning tagidagi tugmalar bitta kartochkada. None: bo'sh joy."""
        k, qator = QFrame(objectName=nom), QHBoxLayout()
        qator.setSpacing(2)
        for w in ost:
            if w is None:
                qator.addStretch(1)
            else:
                qator.addWidget(w, int(w is self.holat))
        q = QVBoxLayout(k)
        q.setContentsMargins(8, 8, 8, 6)
        q.setSpacing(2)
        q.addWidget(matn, 1)
        q.addLayout(qator)
        return k

    def _tugma(self, nom, izoh, ish, rang=None):
        b = QToolButton(autoRaise=True, objectName="kichik")
        b.setIcon(ikon(nom, rang))
        b.setIconSize(QSize(18, 18))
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
        self.holat.setToolTip(matn)
        self.holat.setProperty("xato", xato)
        self.holat.style().polish(self.holat)

    def _til(self):
        """Tanlangan til eslab qolinadi (ekran tarjimasi tiliga tegmaydi)."""
        self._til_qoy(self.til.currentData())
        try:
            c = config.yukla()
            c.matn_til = self.til.currentData()
            config.saqla(c)
        except (SystemExit, OSError) as e:
            xatolar.bildir(f"Til saqlanmadi: {e}")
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
                xatolar.yoz(e)
                n = ("", f"Dastur xatosi: {type(e).__name__}", "", til, "")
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
