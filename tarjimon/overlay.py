"""LayerShell overlay: hamma oynadan (to'liq ekranlidan ham) tepada, bosishni o'tkazadi."""
from PyQt6.QtCore import QRectF, Qt, QUrl
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QPainter
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterType
from PyQt6.QtQuick import QQuickPaintedItem

QML = b"""
import QtQuick
import QtQuick.Window
import org.kde.layershell as LS
import Tarjimon 1.0
Window {
    objectName: "overlay"
    flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput
    color: "transparent"
    width: Screen.width; height: Screen.height
    LS.Window.scope: "ekran-tarjima"
    LS.Window.layer: LS.Window.LayerOverlay
    LS.Window.anchors: LS.Window.AnchorTop | LS.Window.AnchorBottom | LS.Window.AnchorLeft | LS.Window.AnchorRight
    LS.Window.keyboardInteractivity: LS.Window.KeyboardInteractivityNone
    LS.Window.exclusionZone: -1
    Qatlam { objectName: "qatlam"; anchors.fill: parent }
}
"""
BAYROQ = int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignLeft)
MIN_PX = 8


def _shriftlar(px, oila):
    """Kattadan kichikka qarab sinab ko'riladigan shriftlar."""
    f = QFont(oila) if oila else QFont()
    px = max(round(px), MIN_PX)
    while True:
        f.setPixelSize(px)
        fm = QFontMetricsF(f)
        yield f, fm
        if px <= MIN_PX:
            return
        px -= 1


def chiz(p, bloklar, k, rejim="aralash", oila=""):
    """bloklar surat pikselida, k: surat pikseli -> ekran birligi."""
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for b in bloklar:
        x1, y1, x2, y2 = (v * k for v in b.quti)
        en, boy, keng = x2 - x1, y2 - y1, max(b.ong * k, x2) - x1
        bir = len(b.qatorlar) == 1
        for f, fm in _shriftlar(b.px * k, oila):
            if bir:
                w = fm.horizontalAdvance(b.tarjima)
                r = QRectF(x1, (y1 + y2 - fm.height()) / 2, w + 1, fm.height())
                if w <= keng:
                    break
            else:
                o = fm.boundingRect(QRectF(0, 0, en + 2, 1e5), BAYROQ, b.tarjima)
                r = QRectF(x1, y1 - (fm.height() - fm.capHeight()) / 4, en + 2, o.height())
                if o.height() <= boy + fm.height() * 0.4 and o.width() <= en + 2:
                    break
        else:   # eng kichik shriftda ham sig'madi: qirqmasdan pastga o'raymiz
            o = fm.boundingRect(QRectF(0, 0, keng, 1e5), BAYROQ, b.tarjima)
            r = QRectF(x1, y1, keng, o.height())
        p.setFont(f)
        qoplama = QRectF(x1, y1, en, boy).united(r).adjusted(-3, -2, 3, 2)
        if rejim == "quticha" or (rejim == "aralash" and b.murakkab):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 215))
            p.drawRoundedRect(qoplama, 4, 4)
            p.setPen(QColor(255, 255, 255))
        else:
            p.fillRect(qoplama, QColor(*b.fon))
            p.setPen(QColor(*b.rang))
        p.drawText(r, BAYROQ if not bir or r.height() > fm.height() * 1.5
                   else int(Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextDontClip), b.tarjima)


class Qatlam(QQuickPaintedItem):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.bloklar, self.surat_en, self.korinsin = [], 1, False
        self.rejim, self.oila = "aralash", ""

    def paint(self, p):
        if self.korinsin and self.bloklar:
            chiz(p, self.bloklar, self.width() / self.surat_en, self.rejim, self.oila)


class Overlay:
    def __init__(self, cfg):
        qmlRegisterType(Qatlam, "Tarjimon", 1, 0, "Qatlam")
        self.engine = QQmlApplicationEngine()
        self.engine.loadData(QML, QUrl("overlay.qml"))
        if not self.engine.rootObjects():
            raise SystemExit("LayerShell yuklanmadi: sudo apt install qml6-module-org-kde-layershell")
        self.oyna = self.engine.rootObjects()[0]
        self.q = self.oyna.findChild(Qatlam, "qatlam")
        self.q.rejim, self.q.oila = cfg.rejim, cfg.shrift

    @property
    def korinadi(self):
        return self.q.korinsin

    def korsat(self, bloklar, surat_en, ekran=""):
        self.q.bloklar, self.q.surat_en, self.q.korinsin = bloklar, surat_en, True
        for s in QGuiApplication.screens():
            if s.name() == ekran and self.oyna.screen() is not s:
                self.oyna.hide()
                self.oyna.setScreen(s)
        # oyna ochiq turadi, faqat ichi bo'shatiladi: yashirish animatsiyasiz va tez
        self.oyna.show()
        self.q.update()

    def yashir(self):
        if self.q.korinsin:
            self.q.korinsin = False
            self.q.update()
