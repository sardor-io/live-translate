"""libinput orqali aylantirishni darhol sezish. Bosilgan tugmalar saqlanmaydi."""
import subprocess
import threading

TUGMALAR = ("KEY_PAGEDOWN", "KEY_PAGEUP")
# KWin surati bo'lmasa ekran o'zgarishini ko'ra olmaymiz, shuning uchun ko'proq hodisa
QOSHIMCHA = ("KEY_DOWN", "KEY_UP", "KEY_SPACE", "KEY_HOME", "KEY_END", "KEY_ENTER")


class Tinglovchi:
    def __init__(self, hodisa, xato, kengroq=False):
        self.hodisa, self.kengroq = hodisa, kengroq
        self.tugmalar = tuple(f"{t} " for t in TUGMALAR + (QOSHIMCHA if kengroq else ()))
        self.xato, self.toxtadi, self.proc = xato, False, None
        try:
            self.proc = subprocess.Popen(
                ["libinput", "debug-events", "--show-keycodes"], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except FileNotFoundError:
            xato("libinput topilmadi: sudo apt install libinput-tools")
            return
        threading.Thread(target=self._oqi, daemon=True).start()

    def _oqi(self):
        for s in self.proc.stdout:
            if ("POINTER_SCROLL" in s or "POINTER_AXIS" in s
                    or (self.kengroq and "POINTER_BUTTON" in s and "released" in s)
                    or ("KEYBOARD_KEY" in s and "pressed" in s
                        and any(k in s for k in self.tugmalar))):
                self.hodisa()
        if not self.toxtadi:
            self.xato("libinput ishlamadi: 'input' guruhini tekshiring")

    def toxtat(self):
        self.toxtadi = True
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
