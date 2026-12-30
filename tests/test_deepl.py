"""DeepL backend mahalliy soxta server bilan. Tarmoqqa chiqmaydi."""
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
        b = json.dumps({"translations": [{"text": "UZ " + x} for x in q["text"]]} if kod == 200 else {"error": {}}).encode()
        try:
            self.send_response(kod); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except BrokenPipeError: pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["TARJIMON_URL_DEEPL"] = f"http://127.0.0.1:{srv.server_port}/v2/translate"
from tarjimon.config import Config
from tarjimon.translate import Tarjimon
from tarjimon.translate.deepl import DeepL

class T(unittest.TestCase):
    def yasa(self, **k):
        sorov.clear(); self.x = []
        return Tarjimon(Config(timeout=0.4, xizmatlar=[{"tur": "deepl", "kalit": "MAXFIY:fx"}, {"tur": "google"}], **k), self.x.append)
    def test_ok(self):
        holat["r"] = 200; self.assertEqual(self.yasa().tarjima(["one", "two"]), ["UZ one", "UZ two"]); p, h, q = sorov[0]
        self.assertEqual((q, h["Authorization"]), ({"text": ["one", "two"], "target_lang": "UZ"}, "DeepL-Auth-Key MAXFIY:fx"))
        self.yasa(til="en").tarjima(["one"]); self.assertEqual(sorov[0][2]["target_lang"], "EN-US")
    def test_kop_matn(self):
        holat["r"] = 200; m = [f"n{i}" for i in range(120)]; self.assertEqual(self.yasa().tarjima(m)[119], "UZ n119"); self.assertEqual(len(sorov), 3)
    def test_manzil(self):
        u = os.environ.pop("TARJIMON_URL_DEEPL"); isit = DeepL._isit; DeepL._isit = lambda self: None
        try: self.assertEqual([DeepL(Config(), {"kalit": k}).url for k in ("a:fx", "a")], ["https://api-free.deepl.com/v2/translate", "https://api.deepl.com/v2/translate"])
        finally: os.environ["TARJIMON_URL_DEEPL"] = u; DeepL._isit = isit
    def test_xatolar(self):
        for r, izoh in ((403, "kalit"), (456, "limit"), (400, "tilga"), (429, "cheklangan"), (500, "500")):
            holat["r"] = r; self.assertEqual(self.yasa().tarjima(["Settings for this page"]), ["Sozlamalar"]); self.assertIn(izoh, self.x[0]); self.assertNotIn("MAXFIY", str(self.x))
unittest.main()
