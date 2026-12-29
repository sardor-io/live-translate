import os, sys, time, signal, atexit, subprocess, threading, traceback

PID = "/tmp/ekran_tarjima.pid"
if os.path.exists(PID):
    try:
        os.kill(int(open(PID).read()), signal.SIGTERM)
        os.remove(PID)
        sys.exit(0)
    except (ProcessLookupError, ValueError, FileNotFoundError):
        pass
open(PID, "w").write(str(os.getpid()))
atexit.register(lambda: os.path.exists(PID) and os.remove(PID))

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from statistics import median
import pytesseract
from PIL import Image, ImageChops, ImageStat
from deep_translator import GoogleTranslator
import filtr
from surat import Suratchi
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtGui import QPainter, QColor, QFont, QFontMetrics
from PyQt6.QtCore import Qt, QTimer, QObject, pyqtSignal, QRect

TIL = "uz"
OCR = "eng+rus"
KUTISH = 0.5
KESH = {}
TUGMALAR = ("KEY_PAGEDOWN", "KEY_PAGEUP", "KEY_DOWN", "KEY_UP",
            "KEY_SPACE", "KEY_HOME", "KEY_END", "KEY_ENTER")


def kichik(img):
    return img.convert("L").resize((160, 90))


def barqaror(suratga_ol):
    a = suratga_ol()
    for _ in range(6):
        time.sleep(0.25)
        b = suratga_ol()
        if ImageStat.Stat(ImageChops.difference(kichik(a), kichik(b))).mean[0] < 1.0:
            return b
        a = b
    return a


def fon_rangi(img, x1, y1, x2, y2):
    W, H = img.size
    mx = (x1 + x2) // 2
    pts = [(x1 - 3, y1 - 3), (x2 + 3, y1 - 3), (x1 - 3, y2 + 3),
           (x2 + 3, y2 + 3), (mx, y1 - 3), (mx, y2 + 3)]
    px = [img.getpixel((min(max(x, 0), W - 1), min(max(y, 0), H - 1))) for x, y in pts]
    return tuple(int(median(p[c] for p in px)) for c in range(3))


def ocr_tarjima(img):
    d = pytesseract.image_to_data(img, lang=OCR, output_type=pytesseract.Output.DICT)
    lines, abzats = {}, {}
    for i, w in enumerate(d["text"]):
        if w.strip() and float(d["conf"][i]) > 50:
            k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            x, y, bw, bh = d["left"][i], d["top"][i], d["width"][i], d["height"][i]
            L = lines.setdefault(k, {"t": [], "c": [], "x1": x, "y1": y, "x2": x + bw, "y2": y + bh})
            L["t"].append(w)
            L["c"].append(float(d["conf"][i]))
            L["x1"], L["y1"] = min(L["x1"], x), min(L["y1"], y)
            L["x2"], L["y2"] = max(L["x2"], x + bw), max(L["y2"], y + bh)
            abzats.setdefault(k[:2], []).append(w)
    # til butun abzats bo'yicha aniqlanadi: bitta qator qisqa bo'lishi mumkin
    ozbek = {k for k, sozlar in abzats.items() if filtr.ozbekcha(" ".join(sozlar))}
    items = [(l, " ".join(l["t"])) for k, l in lines.items()
             if TIL != "uz" or k[:2] not in ozbek]
    items = [(l, t) for l, t in items if not filtr.axlat(t, sum(l["c"]) / len(l["c"]))]
    yangi = list({t for _, t in items if t not in KESH})
    if yangi:
        try:
            res = GoogleTranslator(source="auto", target=TIL).translate_batch(yangi)
            for a, b in zip(yangi, res):
                KESH[a] = b or a
        except Exception as e:   # keshga yozilmaydi: keyingi safar qayta urinadi
            print(f"Tarjima xatosi: {e!r}")
    out = []
    for l, t in items:
        if t not in KESH or filtr.bir_xil(t, KESH[t]):
            continue
        bg = fon_rangi(img, l["x1"], l["y1"], l["x2"], l["y2"])
        out.append((l["x1"], l["y1"], l["x2"], l["y2"], KESH[t], bg))
    return out


class Aloqa(QObject):
    tayyor = pyqtSignal(list, int, int, int)


class Qatlam(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.WindowTransparentForInput
                            | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.items, self.iw, self.ih = [], 1, 1

    def qoy(self, items, iw, ih):
        self.items, self.iw, self.ih = items, iw, ih
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        sx, sy = self.width() / self.iw, self.height() / self.ih
        for x1, y1, x2, y2, t, bg in self.items:
            r = QRect(int(x1 * sx) - 2, int(y1 * sy) - 2,
                      int((x2 - x1) * sx) + 4, int((y2 - y1) * sy) + 4)
            p.fillRect(r, QColor(*bg))
            p.setPen(QColor(0, 0, 0) if sum(bg) > 380 else QColor(255, 255, 255))
            f = QFont()
            f.setPixelSize(max(int(r.height() * 0.8), 8))
            fm = QFontMetrics(f)
            while f.pixelSize() > 8 and fm.horizontalAdvance(t) > r.width() + 20:
                f.setPixelSize(f.pixelSize() - 1)
                fm = QFontMetrics(f)
            p.setFont(f)
            p.drawText(r, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t)


class Boshqaruv:
    def __init__(self):
        self.q = Qatlam()
        self.suratchi = Suratchi()
        self.aloqa = Aloqa()
        self.aloqa.tayyor.connect(self.korsat)
        self.versiya = 0
        self.korilgan = 0
        self.oxirgi = time.time()
        self.kerak = True
        self.band = False
        self.proc = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.tekshir)
        self.timer.start(100)
        threading.Thread(target=self.tinglash, daemon=True).start()

    def tinglash(self):
        try:
            self.proc = subprocess.Popen(
                ["libinput", "debug-events", "--show-keycodes"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except FileNotFoundError:
            print("libinput topilmadi: sudo apt install libinput-tools")
            return
        for s in self.proc.stdout:
            if ("POINTER_SCROLL" in s or "POINTER_AXIS" in s
                    or ("POINTER_BUTTON" in s and "released" in s)
                    or ("KEYBOARD_KEY" in s and "pressed" in s
                        and any(k in s for k in TUGMALAR))):
                self.oxirgi = time.time()
                self.versiya += 1
        print("libinput ishlamadi. 'input' guruhiga qo'shilib, qayta kirdingizmi?")

    def tekshir(self):
        if self.versiya != self.korilgan:
            self.korilgan = self.versiya
            self.q.hide()
            self.kerak = True
        if self.kerak and not self.band and time.time() - self.oxirgi > KUTISH:
            self.kerak, self.band = False, True
            threading.Thread(target=self.ish, args=(self.versiya,), daemon=True).start()

    def ish(self, v):
        try:
            time.sleep(self.suratchi.kutish)
            img = barqaror(self.suratchi.ol)
            items = ocr_tarjima(img)
            self.aloqa.tayyor.emit(items, img.width, img.height, v)
        except Exception:   # aks holda "band" holati abadiy qolib ketadi
            traceback.print_exc()
            self.aloqa.tayyor.emit([], 1, 1, v)

    def korsat(self, items, w, h, v):
        self.band = False
        if v != self.versiya:
            self.kerak = True
            return
        self.q.qoy(items, w, h)
        self.q.show()


app = QApplication(sys.argv)
b = Boshqaruv()
signal.signal(signal.SIGTERM, lambda *a: app.quit())
signal.signal(signal.SIGINT, lambda *a: app.quit())
app.aboutToQuit.connect(lambda: b.proc and b.proc.terminate())
sys.exit(app.exec())
