"""Tezkor tugmani klaviaturadan yozib oladigan maydon."""
from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontMetricsF, QKeySequence, QPainter, QPalette
from PyQt6.QtWidgets import QWidget

M = Qt.KeyboardModifier
MODLAR = ((M.MetaModifier, "Win"), (M.ControlModifier, "Ctrl"), (M.AltModifier, "Alt"), (M.ShiftModifier, "Shift"))
MODKALIT = {Qt.Key.Key_Meta, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R, Qt.Key.Key_Control, Qt.Key.Key_Alt,
            Qt.Key.Key_Shift, Qt.Key.Key_AltGr}
NIQOB = 0x1E000000          # Shift, Ctrl, Alt, Meta
# Klavishning joyi -> belgisi: ruscha yoki o'zbekcha yozuvda ham, Shift bilan ham bir xil chiqadi
JOY = {b + 8 + i: ord(c) for b, q in ((2, "1234567890-="), (16, "QWERTYUIOP[]"), (30, "ASDFGHJKL;'`"),
                                      (43, "\\ZXCVBNM,./")) for i, c in enumerate(q)}
YOLGIZ = {Qt.Key.Key_Pause, Qt.Key.Key_Print, Qt.Key.Key_ScrollLock, Qt.Key.Key_Menu}


def kod(e):
    """Hodisadan KDE tushunadigan tugma kodi (modifikatorlar | klavish)."""
    k = JOY.get(e.nativeScanCode(), e.key())
    if k == Qt.Key.Key_Backtab:
        k = Qt.Key.Key_Tab
    return (e.modifiers().value & NIQOB) | int(k)


def yaroqli(k):
    """Bo'sh satr yoki nega bo'lmasligi. Ikki tugma yetarli, faqat oddiy yozish buzilmasin."""
    mod, t = k & NIQOB, k & ~NIQOB
    if mod & M.ShiftModifier.value and 0x20 < t < 0x7F and not chr(t).isalpha():
        return "Shift bilan raqam yoki belgi ishlamaydi. Harf yoki F1-F12 tanlang"   # KWin "1"ni "!" ko'radi
    maxsus = t in YOLGIZ or Qt.Key.Key_F1 <= t <= Qt.Key.Key_F35 or 0x01000061 <= t < 0x01001100
    if maxsus or mod & ~M.ShiftModifier.value:
        return ""
    return "Bu tugma yozishga xalaqit beradi. Win, Ctrl yoki Alt bilan birga bosing"


def ogoh(k):
    """Ruxsat beriladi, lekin boshqa dasturlardagi vazifasini to'sadi (Ctrl+C kabi)."""
    mod, t = k & NIQOB, k & ~NIQOB
    return mod in (M.ControlModifier.value, M.AltModifier.value) and t < 0x01000000


def bolaklar(k):
    return [n for m, n in MODLAR if k & m.value] + (
        [QKeySequence(k & ~NIQOB).toString() or "?"] if k & ~NIQOB else [])


class TugmaMaydon(QWidget):
    tanlandi = pyqtSignal(int)
    xato = pyqtSignal(str)

    def __init__(self, k=0):
        super().__init__()
        self.k, self.yozish, self.jonli = k, False, 0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(48)
        self._nom()

    def sizeHint(self):
        return QSize(260, 48)

    def _nom(self):
        self.setAccessibleName("Tezkor tugma: " + ("+".join(bolaklar(self.k)) or "tanlanmagan"))
        self.update()

    def qoy(self, k):
        self.k = k
        self._nom()

    def _tugat(self):
        self.yozish, self.jonli = False, 0
        self.update()

    def mousePressEvent(self, _):
        self.setFocus()
        self.yozish, self.jonli = True, 0
        self.xato.emit("")
        self.update()

    def focusOutEvent(self, e):
        self._tugat()
        super().focusOutEvent(e)

    def event(self, e):         # Tab ham yozib olinsin, fokus ko'chmasin
        if e.type() == e.Type.KeyPress and self.yozish:
            self.keyPressEvent(e)
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if not self.yozish:
            if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.mousePressEvent(None)
            else:
                super().keyPressEvent(e)
            return
        if e.key() in MODKALIT:
            self.jonli = e.modifiers().value & NIQOB
            self.update()
            return
        if e.key() == Qt.Key.Key_Escape and not e.modifiers().value & NIQOB:
            self._tugat()
            return
        k = kod(e)
        self._tugat()
        if (n := yaroqli(k)) or k & ~NIQOB in (0, Qt.Key.Key_unknown):
            self.xato.emit(n or "Bu klavishni ishlatib bo'lmaydi")
        else:
            self.tanlandi.emit(k)

    def keyReleaseEvent(self, e):
        if self.yozish:
            self.jonli = e.modifiers().value & NIQOB
            self.update()

    def paintEvent(self, _):
        p, pal = QPainter(self), self.palette()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        urgu, matn = pal.color(QPalette.ColorRole.Highlight), pal.color(QPalette.ColorRole.Text)
        def xira(c, a):
            c = QColor(c)
            c.setAlpha(a)
            return c
        faol = self.yozish or self.hasFocus()
        p.setPen(urgu if faol else xira(matn, 60))
        p.setBrush(xira(urgu, 28) if self.yozish else xira(matn, 10))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
        q = bolaklar(self.jonli if self.yozish else self.k)
        if not q:
            p.setPen(xira(matn, 170))
            p.drawText(self.rect().adjusted(14, 0, -14, 0), Qt.AlignmentFlag.AlignVCenter,
                       "Tugmalarni bosing...  (Esc: bekor)" if self.yozish else "Tanlanmagan. Tanlash uchun bosing")
            return
        fm, x, o = QFontMetricsF(self.font()), 12.0, self.height() / 2
        for i, s in enumerate(q):
            if i:
                p.setPen(xira(matn, 150))
                p.drawText(QRectF(x, 0, 18, self.height()), Qt.AlignmentFlag.AlignCenter, "+")
                x += 18
            r = QRectF(x, o - 14, max(30, fm.horizontalAdvance(s) + 18), 28)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(xira(matn, 70))
            p.drawRoundedRect(r.translated(0, 2), 6, 6)     # klavish soyasi
            p.setPen(xira(matn, 90))
            p.setBrush(pal.color(QPalette.ColorRole.Button))
            p.drawRoundedRect(r, 6, 6)
            p.setPen(pal.color(QPalette.ColorRole.ButtonText))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, s)
            x = r.right()
