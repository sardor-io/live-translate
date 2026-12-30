"""Tezkor tugmalar: virtual KWin'da haqiqiy klaviatura hodisasi bilan. run.sh tugma.py"""
import os, signal, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from klaviatura import Klaviatura
from tarjimon import tugma
T = Path(os.environ["E2E_TMP"]); R = Path(os.environ["XDG_RUNTIME_DIR"]); sok = R / "ekran-tarjima.sock"; bad = 0
fifo = T / "input"; os.mkfifo(fifo); inp = os.open(fifo, os.O_RDWR)
M, SH, CT, AL = 0x10000000, 0x02000000, 0x04000000, 0x08000000
def ok(nom, shart, izoh=""):
    global bad; bad += not shart; print(("OK   " if shart else "XATO ") + nom, izoh, flush=True)
def kut(shart, t=5):
    t0 = time.time()
    while time.time() - t0 < t:
        if shart(): return round(time.time() - t0, 2)
        time.sleep(.03)
def tayyor():       # soket javob beradigan bo'lguncha
    d = kut(sok.exists); time.sleep(1); return d
ok("boshida tanlanmagan", tugma.oqi("_launch") == tugma.oqi("asl") == 0)
b = tugma.band(M | ord("D")); ok("band tugma egasi bilan topiladi", b and b[1] == "Peek at Desktop" and b[3] == "KWin", b and b[:4])
ok("bo'sh tugma", tugma.band(M | SH | ord("U")) is None)
k = Klaviatura()
# yangilanishdan keyingi holat: KDE yorliqning eski ("matn" amali yo'q) nusxasini ko'rgan
F = T / "data/applications/ekran-tarjima.desktop"; toliq = F.read_text(); F.write_text(toliq.split("[Desktop Action matn]")[0].replace("asl;matn;sozlama;", "asl;")); time.sleep(1); tugma.yoz("asl", M | SH | ord("Y")); time.sleep(.5)
F.write_text(toliq); time.sleep(1); tugma.yoz("matn", M | SH | ord("K")); time.sleep(.3); k.bos(125, 42, 37)
bormi = lambda: subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", f"{ROOT}/ekran_tarjima.py --matn"], capture_output=True, text=True).stdout.split()
ok("yangi amal KDE qayta yoqilmasdan ishlaydi", kut(bormi, 4) is not None); [os.kill(int(i), signal.SIGTERM) for i in bormi()]; tugma.yoz("asl", 0); tugma.yoz("matn", 0)
for nom, q, ks in (("Win+Shift+U", M | SH | ord("U"), (125, 42, 22)), ("Win+Y", M | ord("Y"), (125, 21)), ("Alt+T", AL | ord("T"), (56, 20)), ("Ctrl+J", CT | ord("J"), (29, 36)), ("Ctrl+Alt+U", CT | AL | ord("U"), (29, 56, 22)), ("Win+/", M | ord("/"), (125, 53)), ("Pause", 0x01000008, (119,))):
    if tugma.band(q): print("     band, o'tkazildi:", nom, tugma.band(q)[:4]); continue
    tugma.yoz("_launch", q); time.sleep(.2); k.bos(*ks); d = tayyor(); k.bos(*ks); y = kut(lambda: not sok.exists()); ok(f"{nom}: ochdi va yopdi", None not in (d, y), f"{d} s / {y} s")
tugma.yoz("asl", M | SH | ord("Y")); time.sleep(.2); k.bos(125, 42, 21); ok("darhol tarjima dasturni ochdi", tayyor() is not None)
ok("darhol tarjima boshlandi", kut(lambda: "OCR " in (T / "kwin.log").read_text()) is not None)
k.bos(119); kut(lambda: not sok.exists())
os.kill(int(os.environ["KWIN_PID"]), signal.SIGTERM); time.sleep(1)       # kompyuter qayta yoqilgandek, endi ruscha yozuv yoqiq
(Path(os.environ["XDG_CONFIG_HOME"]) / "kxkbrc").write_text("[Layout]\nLayoutList=ru,us\nUse=true\n")
kw = subprocess.Popen(["kwin_wayland", "--virtual", "--width", "1920", "--height", "1080", "--no-lockscreen", "--socket", "wl-test2"], stdout=open(T / "kwin2.log", "w"), stderr=subprocess.STDOUT)
kut((R / "wl-test2").exists); time.sleep(1.2); os.environ["WAYLAND_DISPLAY"] = "wl-test2"; k = Klaviatura()
ok("qayta yoqilgach tugma saqlangan", tugma.oqi("_launch") == 0x01000008, hex(tugma.oqi("_launch")))
k.bos(119); ok("qayta yoqilgach ishlaydi", tayyor() is not None); k.bos(119); kut(lambda: not sok.exists())
tugma.yoz("_launch", M | SH | ord("U")); time.sleep(.2); k.bos(125, 42, 22); d = tayyor(); k.bos(125, 42, 22); ok("ruscha yozuvda harfli tugma ishlaydi", None not in (d, kut(lambda: not sok.exists())))
from PyQt6.QtWidgets import QApplication; from PyQt6.QtTest import QTest; from tarjimon.tugma_oyna import TugmaMaydon
a = QApplication([]); w = TugmaMaydon(); w.resize(400, 60); n = []; w.tanlandi.connect(n.append); w.show(); QTest.qWait(1000); w.mousePressEvent(None)
k.bos(125, 42, 35); QTest.qWait(400); ok("maydon ruscha yozuvda ham lotin harfini oldi", n == [M | SH | ord("H")], str([hex(i) for i in n])); w.close()
tugma.yoz("_launch", 0); time.sleep(.2); k.bos(119); time.sleep(1.5); ok("olib tashlangan tugma ishlamaydi", tugma.oqi("_launch") == 0 and not sok.exists())
kw.terminate(); kw.wait(5); print("NATIJA:", "hammasi o'tdi" if not bad else f"{bad} ta xato"); sys.exit(bool(bad))
