"""Virtual KWin'ga haqiqiy tugma bosish: org_kde_kwin_fake_input, Wayland protokoli qo'lda."""
import os, socket, struct, time
class Klaviatura:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX); self.s.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"])); self.s.settimeout(3)
        self._yoz(1, 1, struct.pack("I", 2)); self._yoz(1, 0, struct.pack("I", 3)); b = b""; n = None     # get_registry, sync
        while True:
            b += self.s.recv(65536); tugadi = False
            while len(b) >= 8 and len(b) >= (u := struct.unpack("I", b[4:8])[0] >> 16):
                kim, op = struct.unpack("I", b[:4])[0], struct.unpack("I", b[4:8])[0] & 0xffff; d, b = b[8:u], b[u:]
                if kim == 2 and op == 0:
                    nom, l = struct.unpack("II", d[:8]); s = d[8:8 + l - 1].decode()
                    if s == "org_kde_kwin_fake_input": n = nom
                if kim == 3: tugadi = True
            if tugadi: break
        assert n is not None, "fake_input yo'q"
        self._yoz(2, 0, struct.pack("I", n) + self._str("org_kde_kwin_fake_input") + struct.pack("II", 4, 4)); self._yoz(4, 0, self._str("sinov") + self._str("sinov"))
    def _str(self, s): b = s.encode() + b"\0"; return struct.pack("I", len(b)) + b + b"\0" * (-len(b) % 4)
    def _yoz(self, kim, op, d=b""): self.s.sendall(struct.pack("II", kim, (8 + len(d)) << 16 | op) + d)
    def bos(self, *kodlar):
        for k in kodlar: self._yoz(4, 10, struct.pack("II", k, 1)); time.sleep(.03)
        for k in reversed(kodlar): self._yoz(4, 10, struct.pack("II", k, 0)); time.sleep(.03)
