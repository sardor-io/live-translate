"""Azure backend mahalliy soxta server bilan. Tarmoqqa chiqmaydi."""
import json, os, sys, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests/e2e/stub")]
os.environ["FAKE_LOG"] = os.devnull
holat, sorov = {"r": 200}, []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["content-length"]))); sorov.append((self.path, dict(self.headers), q))
        if holat["r"] == "sekin": time.sleep(1)
        kod = 200 if holat["r"] == "sekin" else holat["r"]
        b = json.dumps([{"translations": [{"text": "UZ " + x["Text"], "to": "uz"}]} for x in q] if kod == 200 else {"error": {}}).encode()
        try:
            self.send_response(kod); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except BrokenPipeError: pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["TARJIMON_URL_AZURE"] = f"http://127.0.0.1:{srv.server_port}/translate"
from tarjimon.config import Config
from tarjimon.translate import Tarjimon

class T(unittest.TestCase):
    def setUp(self):
        sorov.clear(); self.x = []
        self.t = Tarjimon(Config(timeout=0.4, xizmatlar=[{"tur": "azure", "kalit": "MAXFIY", "region": "westeurope"}, {"tur": "google"}]), self.x.append)
    def test_ok(self):
        holat["r"] = 200
        self.assertEqual(self.t.tarjima(["one", "two"]), ["UZ one", "UZ two"]); self.t.tarjima(["one"])
        self.assertEqual(len(sorov), 1); p, h, _ = sorov[0]
        self.assertIn("to=uz", p); self.assertEqual(h["Ocp-Apim-Subscription-Region"], "westeurope")
    def test_kop_matn(self):
        holat["r"] = 200; m = [f"n{i}" for i in range(2000)]
        self.assertEqual(self.t.tarjima(m)[1999], "UZ n1999"); self.assertEqual(len(sorov), 3)
    def zaxira(self, r, izoh, soni):
        holat["r"] = r; self.assertEqual(self.t.tarjima(["Settings for this page"]), ["Sozlamalar"])
        self.assertIn(izoh, self.x[0]); self.assertNotIn("MAXFIY", str(self.x)); self.assertEqual(len(sorov), soni)
    def test_401(self): self.zaxira(401, "kalit", 1)
    def test_403(self): self.zaxira(403, "limit", 1)
    def test_500(self): self.zaxira(500, "500", 2)
    def test_sekin(self): self.zaxira("sekin", "kechikdi", 2)
unittest.main()
