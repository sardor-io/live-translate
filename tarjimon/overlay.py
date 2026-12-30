"""LayerShell overlay: hamma oynadan (to'liq ekranlidan ham) tepada, bosishni o'tkazadi."""
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterType
from PyQt6.QtQuick import QQuickPaintedItem

from .config import TILLAR
from .joylash import chiz, tayyorla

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
    property string til: ""          // tanlangan tarjima tili (kodi)
    property var tillar: []          // [{kod, nom}]
    property bool royxat: false      // tillar ro'yxati ochiqmi
    signal almash()
    signal tilTanla(string kod)
    signal matn()
    signal sozlama()
    signal chiq()
    flags: Qt.FramelessWindowHint
    color: "transparent"
    visible: true
    title: "Ekran tarjimoni"
    width: pill.width; height: pill.y + pill.height + 24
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

    MouseArea { anchors.fill: parent; enabled: w.royxat; onClicked: w.royxat = false }
    Rectangle {
        id: karta
        objectName: "karta"
        visible: w.royxat
        width: jadval.width + 16; height: jadval.height + 16; radius: 20
        x: Math.min(qator.x + tilTugma.x, w.width - width)
        color: "#e4eafc"
        border.color: "#c3cdec"
        MouseArea { anchors.fill: parent }
        Grid {
            id: jadval
            x: 8; y: 8; columns: 2; spacing: 4
            Repeater {
                model: w.tillar
                Rectangle {
                    required property var modelData
                    readonly property bool tanlangan: modelData.kod === w.til
                    objectName: "til_" + modelData.kod
                    width: 124; height: 36; radius: 18
                    color: tanlangan ? "#2857d0" : mt.containsMouse ? "white" : "transparent"
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.nom
                    Text {
                        anchors.verticalCenter: parent.verticalCenter; x: 14
                        text: parent.modelData.nom; textFormat: Text.PlainText
                        color: parent.tanlangan ? "white" : "#3c4257"
                        font.pixelSize: 14
                    }
                    MouseArea { id: mt; anchors.fill: parent; hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: { w.royxat = false; if (!parent.tanlangan) w.tilTanla(parent.modelData.kod) } }
                }
            }
        }
    }
    Rectangle {
        id: pill
        y: w.royxat ? karta.height + 8 : 0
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
                            cursorShape: Qt.PointingHandCursor; onClicked: { w.royxat = false; w.almash() } }
            }
            Rectangle {
                id: tilTugma
                objectName: "tilTugma"
                width: tilIchi.width + 26; height: 44; radius: 22
                color: mb.pressed ? "#d3dbf5" : mb.containsMouse || w.royxat ? "#eef2ff" : "white"
                Accessible.role: Accessible.Button
                Accessible.name: "Tarjima tili: " + tilNomi.text
                Row {
                    id: tilIchi
                    anchors.centerIn: parent; spacing: 4
                    Text {
                        id: tilNomi
                        objectName: "tilNomi"
                        anchors.verticalCenter: parent.verticalCenter
                        text: { for (const t of w.tillar) if (t.kod === w.til) return t.nom; return w.til }
                        textFormat: Text.PlainText
                        color: "#3c4257"; font.pixelSize: 15
                    }
                    Belgi { width: 20; height: 20; anchors.verticalCenter: parent.verticalCenter
                            rotation: w.royxat ? 0 : 180
                            yol: "M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z" }
                }
                MouseArea { id: mb; anchors.fill: parent; hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor; onClicked: w.royxat = !w.royxat }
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
            Doira { objectName: "matn"; nom: "Matn tarjimasi"; onBosildi: { w.royxat = false; w.matn() }
                    yol: "M5 4v3h5.5v12h3V7H19V4z" }
            Doira { nom: "Sozlamalar"; onBosildi: w.sozlama()
                    yol: "M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7zm14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z" }
            Doira { objectName: "yopish"; nom: "Yopish"; onBosildi: w.chiq()
                    yol: "M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z" }
        }
    }
}
""".encode()

class Qatlam(QQuickPaintedItem):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.bloklar, self.surat_en, self.korinsin = [], 1, False
        self.rejim, self.oila = "aralash", ""

    def paint(self, p):
        if self.korinsin and self.bloklar:
            chiz(p, self.bloklar, self.width() / self.surat_en, self.rejim)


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
        self.panel.setProperty("tillar", [{"kod": k, "nom": n} for k, n in TILLAR.items()])
        self.til(cfg.til)
        self.q = self.oyna.findChild(Qatlam, "qatlam")
        self.boshi = True
        self.q.rejim, self.q.oila = cfg.rejim, cfg.shrift

    @property
    def korinadi(self):
        return self.q.korinsin

    def korsat(self, bloklar, surat_en, ekran=""):
        tayyorla(bloklar, self.q.oila)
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

    def til(self, kod):
        self.panel.setProperty("til", kod)

    def faol(self, f):
        self.panel.setProperty("faol", f)
        # xiralik faqat boshida: "Asl matn"da ekran tiniq qolsin
        self.oyna.setProperty("xira", self.boshi and not f)
        self.boshi = self.boshi and not f

    def chetga(self, f):
        """Sozlamalar ochiq turganda panel va xiralik ko'rinmaydi."""
        self.panel.setVisible(not f)
        self.oyna.setProperty("xira", self.boshi and not f)

    def yashir(self):
        if self.q.korinsin:
            self.q.korinsin = False
            self.q.update()
