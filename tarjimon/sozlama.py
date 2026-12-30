"""Sozlamalar oynasi: tarjima xizmatlari (kartochkalar) va umumiy sozlamalar."""
import fcntl
import os
import sys
import threading
import time

from PyQt6.QtCore import QRectF, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPalette
from PyQt6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QDoubleSpinBox, QFormLayout,
                             QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QScrollArea,
                             QTabWidget, QToolButton, QVBoxLayout, QWidget)

from . import config, tugma
from .translate.royxat import TURLAR
from .tugma_oyna import TugmaMaydon, bolaklar, ogoh

NAMUNA = "Save your changes before closing the window."
YASHIL, QIZIL, SARIQ = "#2e9e5b", "#d64545", "#b7791f"


class Kalit(QAbstractButton):
    """Yoqish/o'chirish surgichi."""

    def __init__(self, yoqilgan):
        super().__init__(checkable=True, checked=yoqilgan)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Yoqilgan")

    def sizeHint(self):
        return QSize(40, 22)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        rang = self.palette().color(QPalette.ColorRole.Highlight if self.isChecked()
                                    else QPalette.ColorRole.Mid)
        p.setPen(QColor(self.palette().color(QPalette.ColorRole.Text)) if self.hasFocus()
                 else Qt.PenStyle.NoPen)
        p.setBrush(rang)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(r.right() - d - 3 if self.isChecked() else r.left() + 3, r.top() + 3, d, d))


class Belgi(QWidget):
    """Xizmatning rangli doirachasi."""

    def __init__(self, tur):
        super().__init__()
        self.tur = tur
        self.setFixedSize(36, 36)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.tur.rang))
        p.drawEllipse(self.rect())
        f = QFont(self.font())
        f.setPixelSize(17)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.tur.nom[0])


def _tugma(ikon, izoh, ish):
    b = QToolButton(autoRaise=True)
    b.setIcon(QIcon.fromTheme(ikon))
    b.setToolTip(izoh)
    b.setAccessibleName(izoh)
    b.clicked.connect(ish)
    return b


class Kartochka(QFrame):
    sinaldi = pyqtSignal(bool, str)

    def __init__(self, oyna, soz):
        super().__init__(objectName="kartochka")
        self.oyna, self.tur = oyna, TURLAR[soz["tur"]]
        self.maydon = {}
        ust = QHBoxLayout()
        ust.setSpacing(12)
        ust.addWidget(Belgi(self.tur))
        yozuv = QVBoxLayout()
        yozuv.setSpacing(1)
        nom = QLabel(self.tur.nom, objectName="nom")
        izoh = QLabel(self.tur.izoh, objectName="xira")
        izoh.setWordWrap(True)
        yozuv.addWidget(nom)
        yozuv.addWidget(izoh)
        ust.addLayout(yozuv, 1)
        self.tepa = _tugma("go-up", "Yuqoriga", lambda: oyna.sur(self, -1))
        self.past = _tugma("go-down", "Pastga", lambda: oyna.sur(self, 1))
        ust.addWidget(self.tepa)
        ust.addWidget(self.past)
        ust.addWidget(_tugma("edit-delete", "Olib tashlash", lambda: oyna.olib_tashla(self)))
        self.yoqilgan = Kalit(soz.get("yoqilgan", True))
        self.yoqilgan.toggled.connect(oyna.ozgardi)
        ust.addWidget(self.yoqilgan)

        q = QVBoxLayout(self)
        q.setContentsMargins(14, 12, 14, 12)
        q.setSpacing(10)
        q.addLayout(ust)
        for k, matn, maxfiy, _ in self.tur.maydonlar:
            m = QLineEdit(str(soz.get(k, self.tur.standart.get(k, ""))))
            m.setPlaceholderText(matn)
            m.setAccessibleName(f"{self.tur.nom}: {matn}")
            if maxfiy:      # ochib ko'rsatish yo'q: ekrandagi kalitni tarjimon o'qib yuborishi mumkin
                m.setEchoMode(QLineEdit.EchoMode.Password)
            m.textEdited.connect(oyna.ozgardi)
            self.maydon[k] = m
            q.addWidget(m)
        ost = QHBoxLayout()
        self.sina = QPushButton("Tekshirish")
        self.sina.clicked.connect(self._sina)
        self.holat = QLabel("", objectName="xira")
        self.holat.setWordWrap(True)
        self.holat.setTextFormat(Qt.TextFormat.PlainText)
        ost.addWidget(self.sina)
        ost.addWidget(self.holat, 1)
        if self.tur.havola:
            h = QPushButton("Kalit olish", flat=True)
            h.setIcon(QIcon.fromTheme("internet-services"))
            h.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.tur.havola)))
            ost.addWidget(h)
        q.addLayout(ost)
        self.sinaldi.connect(self._natija)

    def soz(self):
        return {"tur": self.tur.id, "yoqilgan": self.yoqilgan.isChecked(),
                **{k: m.text().strip() for k, m in self.maydon.items()}}

    def _sina(self):
        soz = self.soz()
        if not self.tur.toliq(soz):
            self._natija(False, "Avval API kalitini kiriting")
            return
        self.sina.setEnabled(False)
        self.holat.setStyleSheet("")
        self.holat.setText("Tekshirilmoqda...")
        cfg = self.oyna.yig()

        def ish():
            b = None
            try:
                b = self.tur.yarat(cfg, soz)
                t = time.monotonic()
                j = b.translate([NAMUNA])[0]
                n = (True, f"{time.monotonic() - t:.1f} s: {j}") if j else (False, "Bo'sh javob keldi")
            except Exception as e:
                n = (False, b.izoh(e) if b else type(e).__name__)
            try:
                self.sinaldi.emit(*n)
            except RuntimeError:
                pass        # kartochka shu orada olib tashlangan

        threading.Thread(target=ish, daemon=True).start()

    def _natija(self, yaxshi, matn):
        self.sina.setEnabled(True)
        self.holat.setText(matn[:1].upper() + matn[1:])
        self.holat.setStyleSheet(f"color: {YASHIL if yaxshi else QIZIL}")


class Oyna(QWidget):
    def __init__(self, cfg, saqlandi=lambda: None):
        super().__init__()
        self.cfg, self.saqlandi = cfg, saqlandi
        self.kartalar = []
        self.setWindowTitle("Ekran tarjimoni sozlamalari")
        self.resize(560, 660)
        p = self.palette()
        qora = p.color(QPalette.ColorRole.Window).lightness() < 128
        chiziq = "rgba(255,255,255,28)" if qora else "rgba(0,0,0,28)"
        self.setStyleSheet(f"""
            #kartochka {{ background: palette(base); border: 1px solid {chiziq}; border-radius: 10px; }}
            #nom {{ font-weight: 600; }}
            #xira {{ color: {'#a3a8ad' if qora else '#646a70'}; }}
            QScrollArea, #ichki {{ background: transparent; }}
        """)
        tab = QTabWidget(documentMode=True)
        tab.addTab(self._xizmatlar(), "Tarjima xizmatlari")
        tab.addTab(self._tugmalar(), "Tezkor tugmalar")
        tab.addTab(self._umumiy(), "Umumiy")
        self.xabar = QLabel("", objectName="xira")
        self.saqla_t = QPushButton("Saqlash")
        self.saqla_t.setIcon(QIcon.fromTheme("document-save"))
        self.saqla_t.setDefault(True)
        self.saqla_t.clicked.connect(self.saqla)
        yop = QPushButton("Yopish")
        yop.clicked.connect(self.close)
        ost = QHBoxLayout()
        ost.setContentsMargins(14, 4, 14, 12)
        ost.addWidget(self.xabar, 1)
        ost.addWidget(yop)
        ost.addWidget(self.saqla_t)
        q = QVBoxLayout(self)
        q.setContentsMargins(0, 0, 0, 0)
        q.addWidget(tab)
        q.addLayout(ost)
        self.saqla_t.setEnabled(False)

    def _xizmatlar(self):
        w = QWidget()
        q = QVBoxLayout(w)
        q.setContentsMargins(14, 12, 14, 4)
        q.setSpacing(10)
        ust = QHBoxLayout()
        t = QLabel("Yuqoridagi xizmat birinchi ishlatiladi. U ishlamasa, navbat keyingisiga o'tadi.",
                   objectName="xira")
        t.setWordWrap(True)
        ust.addWidget(t, 1)
        self.qosh = QPushButton("API qo'shish")
        self.qosh.setIcon(QIcon.fromTheme("list-add"))
        self.menyu = QMenu(self)
        self.menyu.aboutToShow.connect(self._menyu)
        self.qosh.setMenu(self.menyu)
        ust.addWidget(self.qosh)
        q.addLayout(ust)
        ichki = QWidget(objectName="ichki")
        self.royxat = QVBoxLayout(ichki)
        self.royxat.setContentsMargins(0, 0, 0, 0)
        self.royxat.setSpacing(10)
        self.royxat.addStretch(1)
        self.surma = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
        self.surma.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.surma.setWidget(ichki)
        q.addWidget(self.surma, 1)
        m = QLabel("Ekrandagi matn yoqilgan xizmatga yuboriladi. Parol va bank oynalarida "
                   "tarjimonni o'chirib qo'ying.", objectName="xira")
        m.setWordWrap(True)
        q.addWidget(m)
        self.notanish = [x for x in self.cfg.xizmatlar if x.get("tur") not in TURLAR]
        for x in self.cfg.xizmatlar:
            if x.get("tur") in TURLAR:
                self._karta(x)
        self._strelkalar()
        return w

    def _umumiy(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(20, 20, 20, 12)
        f.setVerticalSpacing(12)

        def tanlov(qiymat, juftlar):
            c = QComboBox()
            for k, n in juftlar:
                c.addItem(n, k)
            if c.findData(qiymat) < 0:
                c.addItem(qiymat, qiymat)
            c.setCurrentIndex(c.findData(qiymat))
            c.currentIndexChanged.connect(self.ozgardi)
            return c

        self.til = tanlov(self.cfg.til, config.TILLAR.items())
        self.ocr = tanlov(self.cfg.ocr_tillar, [("eng+rus", "Inglizcha va ruscha"),
                                                ("eng", "Faqat inglizcha (tezroq)"), ("rus", "Faqat ruscha")])
        self.rejim = tanlov(self.cfg.rejim, [("aralash", "Avtomatik"), ("almashtirish", "Fon rangida"),
                                             ("quticha", "Qora quticha")])
        self.kutish = QDoubleSpinBox(minimum=0.2, maximum=5, singleStep=0.1, decimals=1, suffix=" s")
        self.kutish.setValue(self.cfg.kutish)
        self.kutish.valueChanged.connect(self.ozgardi)
        f.addRow("Tarjima tili:", self.til)
        f.addRow("Ekrandagi matn tili:", self.ocr)
        f.addRow("Tarjima ko'rinishi:", self.rejim)
        f.addRow("Aylantirgach kutish:", self.kutish)
        return w

    def _tugmalar(self):
        w = QWidget()
        q = QVBoxLayout(w)
        q.setContentsMargins(14, 12, 14, 12)
        q.setSpacing(10)
        t = QLabel("Maydonni bosing, keyin klaviaturada kerakli tugmalarni birga bosing. "
                   "Boshqa narsa ochilib ketsa, u tugma band: boshqasini tanlang.", objectName="xira")
        t.setWordWrap(True)
        q.addWidget(t)
        self.tugma, self.tugma_xabar, self.tugma_eski = {}, {}, {}
        for amal, (nom, izoh) in tugma.AMALLAR.items():
            try:
                k = tugma.oqi(amal)
            except tugma.XATO:
                k = None
            self.tugma_eski[amal] = k or 0
            karta = QFrame(objectName="kartochka")
            kq = QVBoxLayout(karta)
            kq.setContentsMargins(14, 12, 14, 12)
            kq.setSpacing(8)
            kq.addWidget(QLabel(nom, objectName="nom"))
            i = QLabel(izoh, objectName="xira")
            i.setWordWrap(True)
            kq.addWidget(i)
            qator = QHBoxLayout()
            m = self.tugma[amal] = TugmaMaydon(k or 0)
            m.tanlandi.connect(lambda k, a=amal: self._tugma_tanlandi(a, k))
            qator.addWidget(m, 1)
            qator.addWidget(_tugma("edit-clear", "Tugmani olib tashlash",
                                   lambda _, a=amal: self._tugma_tanlandi(a, 0)))
            kq.addLayout(qator)
            x = self.tugma_xabar[amal] = QLabel("", objectName="xira")
            x.setWordWrap(True)
            x.setTextFormat(Qt.TextFormat.PlainText)
            m.xato.connect(lambda s, a=amal: self._tugma_xabar(a, s, QIZIL))
            kq.addWidget(x)
            if k is None:
                karta.setEnabled(False)
                x.setText("KDE tezkor tugmalar xizmati topilmadi")
            q.addWidget(karta)
        q.addStretch(1)
        return w

    def _tugma_xabar(self, amal, matn, rang):
        self.tugma_xabar[amal].setText(matn)
        self.tugma_xabar[amal].setStyleSheet(f"color: {rang}" if matn else "")

    def _tugma_tanlandi(self, amal, k):
        nom = "+".join(bolaklar(k))
        if k:
            for a, m in self.tugma.items():
                if a != amal and m.k == k:
                    self._tugma_xabar(amal, f"{nom}: \"{tugma.AMALLAR[a][0]}\" uchun tanlangan", QIZIL)
                    return
            try:
                b = tugma.band(k)
            except tugma.XATO:
                b = None
            if b:
                self._tugma_xabar(amal, f"{nom} band: {b[3]}, \"{b[1]}\". Boshqasini tanlang", QIZIL)
                return
        self.tugma[amal].qoy(k)
        if k and ogoh(k):
            self._tugma_xabar(amal, f"Bo'ladi, Saqlash ni bosing. Lekin {nom} boshqa dasturlarda "
                                    "o'z vazifasini bajarmay qoladi", SARIQ)
        else:
            self._tugma_xabar(amal, f"{nom} bo'sh. Ishlashi uchun Saqlash ni bosing" if k else "", YASHIL)
        self.ozgardi()

    def _tugma_saqla(self):
        """O'zgargan tugmalarni KDE'ga yozadi. Xato bo'lsa matnini qaytaradi."""
        yangi = {a: m.k for a, m in self.tugma.items() if m.k != self.tugma_eski[a]}
        try:
            # avval bo'shatiladi: ikkita tugma o'rni almashtirilsa to'qnashmasin
            for a in yangi:
                if self.tugma_eski[a]:
                    tugma.yoz(a, 0)
                    self.tugma_eski[a] = 0
            for a, k in yangi.items():
                if k:
                    tugma.yoz(a, k)
                    self.tugma_eski[a] = k
                self._tugma_xabar(a, "Tayyor, bosib ko'ring" if k else "", YASHIL)
        except (tugma.XATO, ValueError) as e:
            self._tugma_xabar(a, "Tugma saqlanmadi", QIZIL)
            print(f"tezkor tugma: {e}", flush=True)
            return "Tezkor tugma saqlanmadi"
        return ""

    # --- xizmatlar ro'yxati ---
    def _karta(self, soz):
        k = Kartochka(self, soz)
        self.kartalar.append(k)
        self.royxat.insertWidget(self.royxat.count() - 1, k)
        return k

    def _menyu(self):
        self.menyu.clear()
        bor = {k.tur.id for k in self.kartalar}
        for t in TURLAR.values():
            if t.id not in bor:
                self.menyu.addAction(t.nom, lambda t=t: self.qosh_xizmat(t.id))
        if self.menyu.isEmpty():
            self.menyu.addAction("Hammasi qo'shilgan").setEnabled(False)

    def qosh_xizmat(self, tur):
        k = self._karta({"tur": tur, "yoqilgan": True})
        # odam ataylab qo'shgan API bepul xizmatlardan oldin ishlatilsin
        while k.tur.maydonlar and (i := self.kartalar.index(k)) > 0 \
                and not self.kartalar[i - 1].tur.maydonlar:
            self.sur(k, -1)
        self._strelkalar()
        self.ozgardi()
        QApplication.processEvents()
        self.surma.ensureWidgetVisible(k)
        for m in k.maydon.values():
            m.setFocus()
            break

    def sur(self, k, yon):
        i = self.kartalar.index(k)
        j = i + yon
        if 0 <= j < len(self.kartalar):
            self.kartalar.insert(j, self.kartalar.pop(i))
            self.royxat.removeWidget(k)
            self.royxat.insertWidget(j, k)
            self._strelkalar()
            self.ozgardi()

    def olib_tashla(self, k):
        self.kartalar.remove(k)
        self.royxat.removeWidget(k)
        k.hide()
        k.deleteLater()
        self._strelkalar()
        self.ozgardi()

    def _strelkalar(self):
        for i, k in enumerate(self.kartalar):
            k.tepa.setEnabled(i > 0)
            k.past.setEnabled(i < len(self.kartalar) - 1)

    # --- saqlash ---
    def ozgardi(self, *_):
        self.saqla_t.setEnabled(True)
        self.xabar.setText("Saqlanmagan o'zgarishlar bor")

    def yig(self):
        c = config.Config(**{**vars(self.cfg)})
        c.til, c.ocr_tillar = self.til.currentData(), self.ocr.currentData()
        c.rejim, c.kutish = self.rejim.currentData(), round(self.kutish.value(), 1)
        c.xizmatlar = [k.soz() for k in self.kartalar] + self.notanish
        return c

    def saqla(self):
        c = self.yig()
        if c.til == self.cfg.til:       # bu oyna ochiqligida til paneldan almashtirilgan bo'lishi mumkin
            c.til = config.yukla().til
        try:
            config.saqla(c)
        except OSError as e:
            self.xabar.setText(f"Saqlanmadi: {e.strerror}")
            return
        self.cfg = c
        self.til.setCurrentIndex(self.til.findData(c.til))
        if x := self._tugma_saqla():
            self.xabar.setText(x)
            return
        self.saqla_t.setEnabled(False)
        yoq = [k.tur.nom for k in self.kartalar if k.yoqilgan.isChecked() and not k.tur.toliq(k.soz())]
        self.xabar.setText(f"Saqlandi. Kaliti yo'q: {', '.join(yoq)}" if yoq else "Saqlandi")
        self.saqlandi()


def _qulfla():
    """Ochiq qulf fayli yoki None (sozlamalar oynasi boshqa jarayonda ochiq)."""
    papka = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    qulf = open(os.path.join(papka, "ekran-tarjima-sozlama.lock"), "w")
    try:
        fcntl.flock(qulf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return qulf
    except BlockingIOError:
        qulf.close()
        return None


def ochiqmi():
    q = _qulfla()
    if q:
        q.close()
    return q is None


def och(saqlandi):
    qulf = _qulfla()
    if qulf is None:
        print("Sozlamalar oynasi allaqachon ochiq")
        return 0
    app = QApplication(["ekran-tarjima-sozlama"])
    app.setDesktopFileName("ekran-tarjima")
    o = Oyna(config.yukla(), saqlandi)
    o.show()
    kod = app.exec()
    sys.stdout.flush()
    return kod
