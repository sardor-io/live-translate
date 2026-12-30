"""Virtual KWin ichida haqiqiy dasturni yurgizib tekshiradi. run.sh orqali ishga tushiriladi."""
import os, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tarjimon.capture import kwin_surat
T = Path(os.environ["E2E_TMP"]); PY = sys.executable; bad = 0
APP = [PY, str(ROOT / "ekran_tarjima.py")]
def ok(nom, shart, izoh=""):
    global bad; bad += not shart; print(("OK   " if shart else "XATO ") + nom, izoh, flush=True)
fifo = T / "input"; os.mkfifo(fifo); os.environ["FAKE_INPUT"] = str(fifo); os.environ["FAKE_LOG"] = str(T / "log")
(T / "log").touch(); inp = os.open(fifo, os.O_RDWR)
def scroll_event(): os.write(inp, b" event7 POINTER_SCROLL_WHEEL +1.0s vert 15.0\n")
page = subprocess.Popen([PY, str(Path(__file__).with_name("page.py"))], stdin=subprocess.PIPE, text=True)
def cmd(s): page.stdin.write(s + "\n"); page.stdin.flush()
def shot(): return kwin_surat(False)[0].astype(int)
def bor(asos): return np.abs(shot()[:900] - asos[:900]).max(axis=2).mean() > 0.4   # overlay ko'rinyaptimi
def kut(shart, t=8):
    t0 = time.time()
    while time.time() - t0 < t:
        if shart(): return time.time() - t0
        time.sleep(0.03)
    return None
PANEL = slice(900, 1080)      # panel turadigan joy
def tinch():      # ketma-ket 5 surat bir xil bo'lguncha: oyna ochilish animatsiyasi tugasin
    eski, n, t0 = shot(), 0, time.time()
    while n < 5 and time.time() - t0 < 10:
        time.sleep(.1); y = shot(); n = n + 1 if (y == eski).all() else 0; eski = y
    return eski
def reqs(): return (T / "log").read_text().count("REQUEST")
def save(n): Image.fromarray(shot().astype(np.uint8)).save(T / f"{n}.png")
kut(lambda: (shot()[60:100, 420:1200] < 80).any())   # sahifa chizilguncha
A = tinch(); save("0_asl")
cmd("scroll 1000"); time.sleep(.3); B = tinch(); cmd("scroll 0"); time.sleep(.3); ok("asos suratlar to'g'ri", (tinch() == A).all() and not (A == B).all())
app = subprocess.Popen(APP, stdout=open(T / "app.log", "w"), stderr=subprocess.STDOUT)
d = kut(lambda: np.abs(shot()[PANEL] - A[PANEL]).mean() > 3); ok("panel darhol chiqdi", d is not None and d < 1.5, f"{d and round(d, 2)} s")
time.sleep(1.5); save("1a_panel"); ok("bosilmaguncha hech narsa yuborilmadi", reqs() == 0 and "OCR" not in (T / "app.log").read_text())
from klaviatura import Klaviatura; KL = Klaviatura(); CHET = (slice(0, 1030), slice(0, 300))      # sozlama oynasi yopmaydigan joy
xira = lambda: np.abs(shot()[CHET] - A[CHET]).mean() > 3; panel = lambda: np.abs(shot()[950:1030, 700:1200] - A[950:1030, 700:1200]).mean() > 3
sozl = lambda: subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", f"^{PY} {ROOT}/ekran_tarjima.py --sozlama"], capture_output=True, text=True).stdout.split()
oynasi = lambda: np.abs(shot()[250:800, 760:1160] - A[250:800, 760:1160]).mean() > 3
P0 = shot(); subprocess.run(APP + ["--sozlama"]); d = kut(lambda: not xira() and oynasi(), 5); time.sleep(.6); save("1b_sozlama")
ok("sozlama ochilganda xiralik va panel yo'q", d is not None and not xira() and not panel() and len(sozl()) == 1, f"{d and round(d, 2)} s")
KL.bos(56, 62); d = kut(lambda: xira() and panel(), 4); time.sleep(.6); ok("sozlama yopilgach ikkalasi qaytdi", d is not None and not sozl() and np.abs(shot() - P0).mean() < .05, f"{d and round(d, 2)} s")
subprocess.run(APP + ["--matn"]); d = kut(lambda: not xira() and oynasi(), 5); time.sleep(.6); save("1d_matn"); subprocess.run(APP + ["--sozlama"]); time.sleep(1.2)
ok("matn oynasi: xiralik va panel yo'q", d is not None and not xira() and not panel()); KL.bos(56, 62); kut(lambda: not sozl(), 3); time.sleep(.5); ok("ikki oynadan biri yopilganda panel hali yo'q", not panel() and not xira())
KL.bos(56, 62); d = kut(lambda: xira() and panel(), 4); ok("matn oynasi yopilgach qaytdi", d is not None and reqs() == 0); time.sleep(.6)
subprocess.run(APP + ["--asl"]); d = kut(lambda: not bor(A), 2); ok("bosilgach xiralik ketdi", d is not None)
d = kut(lambda: bor(A)); ok("tarjima chiqdi", d is not None and d < 3, f"{d and round(d, 2)} s"); time.sleep(.3); save("1_oddiy")
time.sleep(2.5); ok("overlay o'zini qayta o'qimadi", reqs() == 1, f"so'rovlar={reqs()}")
ok("matn bo'laklanmadi", " 9 blok" in (T / "app.log").read_text(), (T / "app.log").read_text().split("OCR")[1].split("\n")[0])
log = (T / "log").read_text(); ok("o'zbekcha va panel yuborilmadi", "Markaziy" not in log and "87" not in log and "20:45" not in log)
subprocess.run(APP + ["--asl"]); d = kut(lambda: not bor(A), 2); ok("--asl yashirdi", d is not None)
subprocess.run(APP + ["--asl"]); d = kut(lambda: bor(A), 2); ok("--asl qaytardi", d is not None)
subprocess.run(APP + ["--sozlama"]); kut(oynasi, 5); time.sleep(1.2); ok("tarjima payti sozlama: tarjima va panel yo'q", not xira() and not panel() and len(sozl()) == 1); save("1c_sozlama")
KL.bos(56, 62); d = kut(lambda: not sozl() and panel() and bor(A), 5); ok("yopilgach tarjima o'zi davom etdi", d is not None and reqs() == 1, f"{d and round(d, 2)} s"); time.sleep(.3)
subprocess.run(APP + ["--sozlama"]); kut(oynasi, 5); time.sleep(.8); subprocess.run(APP); time.sleep(.5); ok("sozlama ochiqligida tezkor tugma panelni qaytardi", app.poll() is None and panel())
KL.bos(56, 62); kut(lambda: not sozl(), 3); time.sleep(.4); subprocess.run(APP + ["--asl"]); d = kut(lambda: bor(A), 3); ok("undan keyin tarjima ishlaydi", d is not None); time.sleep(.3)
scroll_event(); d = kut(lambda: not bor(A), 1); ok("hodisada yashirindi", d is not None, f"{d and round(d, 2)} s")
d = kut(lambda: bor(A), 3); ok("ekran o'zgarmagan: tez qaytdi", d is not None and d < 1.5, f"{d and round(d, 2)} s")
scroll_event(); cmd("scroll 1000"); time.sleep(.15); ok("aylantirishda yo'qoldi", not bor(B))
d = kut(lambda: bor(B)); ok("aylantirgach yangi tarjima", d is not None and d < 4, f"{d and round(d + .15, 2)} s"); time.sleep(.3); save("2_aylantirilgan")
cmd("scroll 0"); time.sleep(.9); d = kut(lambda: bor(A)); n = reqs()
ok("hodisasiz o'zgarish sezildi, keshdan", d is not None and n == 2, f"{d and round(d + .9, 2)} s, so'rovlar={n}"); time.sleep(.3)
# sichqoncha ostida rang o'zgarishi va izoh oynachasi: qolgan tarjima joyidan qimirlamasin
SAR = (slice(60, 110), slice(420, 1300)); sarlavha = lambda: np.abs(shot()[SAR] - A[SAR]).mean() > 3
ocrlar = lambda: (T / "app.log").read_text().count("OCR "); o0, r0 = ocrlar(), reqs(); yaxshi = jami = 0
for i in (0, 1, 2, 3, 1, -1):
    cmd(f"ust {i}"); t1 = time.time()
    if i == 3: time.sleep(1); save("2b_ustida")
    while time.time() - t1 < 1.1: yaxshi += sarlavha(); jami += 1
ok("sichqoncha ostida tarjima turibdi", yaxshi == jami, f"{yaxshi}/{jami}"); ok("sichqoncha qayta o'qitmadi", ocrlar() == o0 and reqs() == r0, f"OCR +{ocrlar() - o0}, so'rov +{reqs() - r0}")
cmd("izoh 1"); time.sleep(.3); IZ = shot()[170:240, 300:630]; yaxshi = jami = 0; t1 = time.time()
while time.time() - t1 < 2.2: yaxshi += sarlavha(); jami += 1
save("2c_izoh"); z = shot()[170:240, 300:630]; ok("izoh ustida tarjima turibdi", np.abs(z - IZ).mean() > 1); ok("izoh chiqqanda qolgani turibdi, izoh tarjima bo'ldi", yaxshi == jami and ocrlar() == o0 and reqs() == r0 + 1, f"{yaxshi}/{jami}, so'rov +{reqs() - r0}")
cmd("izoh 0"); time.sleep(1.2); save("2d_izohsiz"); ok("izoh yopilgach avvalgi holat", sarlavha() and bor(A) and ocrlar() == o0)
cmd("full"); time.sleep(3); ok("to'liq ekranli oyna ustida ko'rinadi", bor(A)); save("3_toliq")
cpu = lambda: sum(map(int, open(f"/proc/{app.pid}/stat").read().rsplit(")", 1)[1].split()[11:13])) / os.sysconf("SC_CLK_TCK")
c = cpu(); time.sleep(3); print("     bo'sh turganda CPU: %.0f%%" % ((cpu() - c) / 3 * 100))
C = A[:1000, :1380]; chap = lambda: np.abs(shot()[:1000, :1380] - C).max(axis=2).mean() > .4
cmd("video 1"); time.sleep(1); d = kut(chap, 10); ok("video boshlangach tarjima qaytdi", d is not None, f"{d and round(d + 1, 1)} s"); time.sleep(.5)
v = sum(chap() for _ in range(20) if not time.sleep(.1))
ok("video yonida tarjima barqaror", v == 20, f"{v}/20")
cmd("video 0"); sys.path.insert(0, str(ROOT)); from tarjimon import config; import socket
c = config.yukla(); c.xizmatlar = [{"tur": "mymemory", "yoqilgan": True}]; config.saqla(c); save("4_oldin"); eski = shot()
with socket.socket(socket.AF_UNIX) as k: k.connect(os.environ["XDG_RUNTIME_DIR"] + "/ekran-tarjima.sock"); k.sendall(b"yangila")
d = kut(lambda: not bor(A), 3); d2 = kut(lambda: bor(A), 8); time.sleep(.3); save("5_yangi")
ok("saqlangan sozlamaga yoqiq holda o'tdi", None not in (d, d2) and np.abs(shot()[:1000, :1380] - eski[:1000, :1380]).mean() > .3, f"{d2 and round(d + d2, 1)} s")
def buyruq(b):
    with socket.socket(socket.AF_UNIX) as k: k.connect(os.environ["XDG_RUNTIME_DIR"] + "/ekran-tarjima.sock"); k.sendall(b)
mm = lambda: (T / "log").read_text().count("MM tr"); uz = shot(); farqi = lambda a: np.abs(shot()[:1000, :1380] - a[:1000, :1380]).mean()
t = time.time(); buyruq(b"til tr"); y = kut(lambda: not bor(A), 3); d = kut(lambda: bor(A), 8); d = d and time.time() - t; time.sleep(.3); save("5b_turkcha")
ok("til almashdi", None not in (d, y) and mm() > 0 and farqi(uz) > .3 and config.yukla().til == "tr", f"{d and round(d, 2)} s")
s0 = (T / "log").read_text(); t = time.time(); buyruq(b"til uz"); y = kut(lambda: not bor(A), 3); d = kut(lambda: bor(A), 8); d = d and time.time() - t; time.sleep(.3); save("5c_ozbekcha")
ok("avvalgi til keshdan qaytdi", None not in (d, y) and farqi(uz) < .05 and (T / "log").read_text() == s0, f"{d and round(d, 2)} s, farq {farqi(uz):.3f}")
c.xizmatlar = config.Config().xizmatlar; config.saqla(c)
t = time.time(); subprocess.run(APP)
try: app.wait(4)
except subprocess.TimeoutExpired: app.kill()
ok("ikkinchi bosish o'chirdi", app.returncode == 0, f"{time.time() - t:.2f} s")
R = Path(os.environ["XDG_RUNTIME_DIR"]); ok("soket qolmadi", not (R / "ekran-tarjima.sock").exists())
ok("libinput qolmadi", subprocess.run(["pgrep", "-f", f"^cat {fifo}"]).returncode != 0)
cfgp = Path(os.environ["XDG_CONFIG_HOME"]) / "ekran-tarjima/config.toml"; ok("config ruxsati 600", oct(cfgp.stat().st_mode)[-3:] == "600")
os.environ["FAKE_GOOGLE_FAIL"] = "1"; app = subprocess.Popen(APP, stdout=open(T / "app2.log", "w"), stderr=subprocess.STDOUT)
time.sleep(1.2); subprocess.run(APP + ["--asl"]); kut(lambda: "kunlik bepul limit" in (T / "app2.log").read_text(), 8); ok("429 da ogohlantiradi va tirik", "429" in (T / "app2.log").read_text() and app.poll() is None)
time.sleep(.5); save("6_xato")
for _ in range(5): subprocess.Popen(APP, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.1)
time.sleep(4); app.poll(); n = subprocess.run(["pgrep", "-cf", f"^{PY} {ROOT}/ekran_tarjima.py"], capture_output=True, text=True).stdout.strip()
ok("tez-tez bosishda ko'pi bilan 1 nusxa", int(n) <= 1, f"nusxa={n}")
if int(n): subprocess.run(APP); time.sleep(1)
cmd("quit"); print("NATIJA:", "hammasi o'tdi" if not bad else f"{bad} ta xato"); sys.exit(bool(bad))
