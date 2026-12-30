"""Xatolar jim yo'qolmaydi: haqiqiy jarayonda, soxta bildirishnoma xizmati bilan."""
import os, stat, subprocess, sys, tempfile, textwrap, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
XIZMAT = """
import dbus, dbus.service, sys
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True); b = dbus.SessionBus(); n = dbus.service.BusName("org.freedesktop.Notifications", b)
class S(dbus.service.Object):
    @dbus.service.method("org.freedesktop.Notifications", in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, app, idsi, belgi, sarlavha, matn, amallar, maslahat, vaqt): open(sys.argv[1], "a").write(str(matn) + "\\n"); return 1
s = S(b, "/org/freedesktop/Notifications"); print("tayyor", flush=True); GLib.MainLoop().run()
"""
class T(unittest.TestCase):
    def yur(self, *buyruq, config=""):
        """(chiqish kodi, bildirishnomalar, log matni, log yo'li). Alohida dbus: haqiqiy ish stoliga tegmaydi."""
        t = Path(tempfile.mkdtemp()); (t / "c/ekran-tarjima").mkdir(parents=True); (t / "run").mkdir(mode=0o700)
        if config: (t / "c/ekran-tarjima/config.toml").write_text(config)
        (t / "x.py").write_text(XIZMAT); (t / "n").touch()
        env = {**os.environ, "XDG_CONFIG_HOME": str(t / "c"), "XDG_STATE_HOME": str(t / "s"), "XDG_RUNTIME_DIR": str(t / "run"), "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(ROOT)}
        sh = 'P=$1; X=$2; N=$3; shift 3; coproc "$P" "$X" "$N"; read -r -t 5 _ <&"${COPROC[0]}"; "$@"; K=$?; kill $COPROC_PID; exit $K'
        r = subprocess.run(["dbus-run-session", f"--config-file={ROOT}/tests/e2e/dbus.conf", "bash", "-c", sh, "_", os.environ.get("TIZIM_PY", "/usr/bin/python3"), str(t / "x.py"), str(t / "n"), sys.executable, *buyruq], env=env, capture_output=True, text=True, timeout=30)
        l = t / "s/ekran-tarjima/xato.log"; self.chiq = r.stdout + r.stderr
        return r.returncode, (t / "n").read_text(), l.read_text() if l.exists() else "", l
    def test_config_buzilgan(self):
        for a in ("--matn", "--sozlama"):
            k, n, _, _ = self.yur(str(ROOT / "ekran_tarjima.py"), a, config="til = [buzuq"); self.assertEqual(k, 1, self.chiq); self.assertIn("config.toml da xato", n, self.chiq)
    def test_qt_va_oqim(self):
        """Qt hodisasi va fondagi oqimdagi xato: dastur yashaydi, xabar chiqadi, sir yozilmaydi."""
        kod = textwrap.dedent("""
            import threading
            from PyQt6.QtCore import QCoreApplication, QTimer
            from tarjimon import xatolar
            xatolar.orna(); a = QCoreApplication([])
            def qt(): raise ValueError("SIRLI_KALIT")
            def oqim(): raise KeyError("SIRLI_KALIT")
            for i in range(3): QTimer.singleShot(0, qt)
            threading.Thread(target=oqim).start(); QTimer.singleShot(700, a.quit); a.exec(); print("TIRIK")""")
        k, n, l, y = self.yur("-c", kod); self.assertEqual(k, 0, self.chiq); self.assertIn("TIRIK", self.chiq)
        self.assertEqual((n.count("ValueError"), n.count("KeyError")), (1, 1), self.chiq); self.assertEqual(l.count("ValueError"), 3); self.assertIn(" qt\n", l)
        self.assertNotIn("SIRLI", n + l + self.chiq); self.assertEqual(stat.S_IMODE(y.stat().st_mode), 0o600)
    def test_qulash_va_xizmatsiz(self):
        k, _, l, _ = self.yur("-c", "import os, signal; from tarjimon import xatolar; xatolar.orna(); os.kill(os.getpid(), signal.SIGSEGV)"); self.assertNotEqual(k, 0); self.assertIn("Segmentation fault", l)
        k, n, _, _ = self.yur("-c", "import os; os.environ['DBUS_SESSION_BUS_ADDRESS'] = 'unix:path=/yoq'; from tarjimon import xatolar; xatolar.bildir('salom'); print('TIRIK')"); self.assertEqual((k, n), (0, "")); self.assertIn("TIRIK", self.chiq)
    def test_log_osmaydi(self):
        kod = "from tarjimon import xatolar as x\nfor i in range(30):\n x.CHEGARA = 300\n try: 1/0\n except Exception as e: x.yoz(e)"
        self.assertLess(len(self.yur("-c", kod)[2]), 600)
unittest.main()
