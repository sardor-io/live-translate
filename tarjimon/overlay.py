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
    property bool xira: false
    visible: true
    flags: Qt.FramelessWindowHint | Qt.WindowTransparentForInput
    color: "transparent"
    width: Screen.width; height: Screen.height
    LS.Window.scope: "ekran-tarjima"
    LS.Window.layer: LS.Window.LayerOverlay
    LS.Window.anchors: LS.Window.AnchorTop | LS.Window.AnchorBottom | LS.Window.AnchorLeft | LS.Window.AnchorRight
    LS.Window.keyboardInteractivity: LS.Window.KeyboardInteractivityNone
    LS.Window.exclusionZone: -1
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#30101828" }
            GradientStop { position: 1; color: "#80101828" }
        }
        opacity: xira ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
    }
    Qatlam { objectName: "qatlam"; anchors.fill: parent }
}
"""
# Belgilar: Material Icons (Apache 2.0)
PANEL = """
import QtQuick
import QtQuick.Window
import org.kde.layershell as LS
Window {
    id: w
    objectName: "panel"
    property string holat: ""        // ko'rsatiladigan yozuv
    property string tur: "kutish"    // kutish | ish | tayyor | xato
    property bool faol: false
    signal almash()
    signal sozlama()
    signal chiq()
    flags: Qt.FramelessWindowHint
    color: "transparent"
    visible: true
    title: "Ekran tarjimoni"
    width: pill.width; height: pill.height + 24
    LS.Window.scope: "ekran-tarjima-panel"
    LS.Window.layer: LS.Window.LayerOverlay
    LS.Window.anchors: LS.Window.AnchorBottom
    LS.Window.keyboardInteractivity: LS.Window.KeyboardInteractivityNone

    component Belgi: Image {
        property string yol
        property string rang: "#3c4257"
        width: 22; height: 22; sourceSize: Qt.size(44, 44)
        source: "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path fill='"
                + rang.replace("#", "%23") + "' d='" + yol + "'/></svg>"
    }
    component Doira: Rectangle {
        id: d
        property alias yol: b.yol
        property string nom
        signal bosildi()
        width: 44; height: 44; radius: 22
        color: m.pressed ? "#d3dbf5" : m.containsMouse ? "#eef2ff" : "white"
        Accessible.role: Accessible.Button
        Accessible.name: nom
        Belgi { id: b; anchors.centerIn: parent }
        MouseArea { id: m; anchors.fill: parent; hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor; onClicked: d.bosildi() }
    }

    Rectangle {
        id: pill
        width: qator.width + 16; height: 60; radius: 30
        color: "#e4eafc"
        border.color: "#c3cdec"
        Row {
            id: qator
            x: 8; anchors.verticalCenter: parent.verticalCenter; spacing: 8
            Rectangle {
                id: asosiy
                objectName: "asosiy"
                width: ichi.width + 36; height: 44; radius: 22
                color: w.faol ? (ma.containsMouse ? "#f4f6ff" : "white")
                              : (ma.pressed ? "#1f49b6" : ma.containsMouse ? "#2f62e0" : "#2857d0")
                Accessible.role: Accessible.Button
                Accessible.name: yozuv.text
                Row {
                    id: ichi
                    anchors.centerIn: parent; spacing: 9
                    Belgi {
                        anchors.verticalCenter: parent.verticalCenter
                        rang: w.faol ? "#2857d0" : "#ffffff"
                        yol: "M12.87 15.07l-2.54-2.51.03-.03c1.74-1.94 2.98-4.17 3.71-6.53H17V4h-7V2H8v2H1v1.99h11.17C11.5 7.92 10.44 9.75 9 11.35 8.07 10.32 7.3 9.19 6.69 8h-2c.73 1.63 1.73 3.17 2.98 4.56l-5.09 5.02L4 19l5-5 3.11 3.11.76-2.04zM18.5 10h-2L12 22h2l1.12-3h4.75L21 22h2l-4.5-12zm-2.62 7l1.62-4.33L19.12 17h-3.24z"
                    }
                    Text {
                        id: yozuv
                        anchors.verticalCenter: parent.verticalCenter
                        text: w.faol ? "Asl matn" : "Tarjima qilish"
                        color: w.faol ? "#2857d0" : "white"
                        font.pixelSize: 15; font.weight: Font.DemiBold
                    }
                }
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor; onClicked: w.almash() }
            }
            Row {
                visible: w.holat !== ""
                anchors.verticalCenter: parent.verticalCenter; spacing: 8
                leftPadding: 4; rightPadding: 4
                Item {
                    visible: w.tur === "ish"
                    width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: 8
                        Rectangle {
                            width: 4; height: 4; radius: 2; color: "#2857d0"; opacity: 0.2 + index * 0.1
                            x: 6 + 6 * Math.cos(index * Math.PI / 4); y: 6 + 6 * Math.sin(index * Math.PI / 4)
                        }
                    }
                    RotationAnimator on rotation { running: w.tur === "ish"; loops: Animation.Infinite
                                                   from: 0; to: 360; duration: 900 }
                }
                Text {
                    objectName: "holat"
                    anchors.verticalCenter: parent.verticalCenter
                    text: w.holat; textFormat: Text.PlainText
                    color: w.tur === "xato" ? "#b3261e" : "#3c4257"
                    font.pixelSize: 14
                    width: Math.min(implicitWidth, 380); elide: Text.ElideRight
                }
            }
            Doira { nom: "Sozlamalar"; onBosildi: w.sozlama()
                    yol: "M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7zm14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z" }
            Doira { objectName: "yopish"; nom: "Yopish"; onBosildi: w.chiq()
                    yol: "M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z" }
        }
    }
}
""".encode()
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
        self.engine.loadData(PANEL, QUrl("panel.qml"))
        if len(self.engine.rootObjects()) < 2:
            raise SystemExit("Panel yuklanmadi")
        self.panel = self.engine.rootObjects()[1]
        self.q = self.oyna.findChild(Qatlam, "qatlam")
        self.boshi = True
        self.q.rejim, self.q.oila = cfg.rejim, cfg.shrift

    @property
    def korinadi(self):
        return self.q.korinsin

    def korsat(self, bloklar, surat_en, ekran=""):
        self.q.bloklar, self.q.surat_en, self.q.korinsin = bloklar, surat_en, True
        self.ekranga(ekran)
        # oyna ochiq turadi, faqat ichi bo'shatiladi: yashirish animatsiyasiz va tez
        self.q.update()

    def ekranga(self, ekran):
        """Ikkala oynani tarjima qilinayotgan monitorga o'tkazish."""
        for s in QGuiApplication.screens():
            if s.name() == ekran:
                for o in (self.oyna, self.panel):
                    if o.screen().name() != ekran:
                        o.hide()
                        o.setScreen(s)
                        o.show()

    def holat(self, matn, tur):
        self.panel.setProperty("holat", matn)
        self.panel.setProperty("tur", tur)

    def faol(self, f):
        self.panel.setProperty("faol", f)
        # xiralik faqat boshida: "Asl matn"da ekran tiniq qolsin
        self.oyna.setProperty("xira", self.boshi and not f)
        self.boshi = self.boshi and not f

    def yashir(self):
        if self.q.korinsin:
            self.q.korinsin = False
            self.q.update()
