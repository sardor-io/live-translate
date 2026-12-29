"""Claude backend mahalliy soxta server bilan: so'rov shakli, zaxira, kesh. Tarmoqqa chiqmaydi."""
import json, os, sys, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests/e2e/stub")]
os.environ["FAKE_LOG"] = os.devnull
holat, sorov = {"rejim": "ok"}, []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["content-length"]))); sorov.append(q)
        r = holat["rejim"]; kod = 200
        if r == "sekin": time.sleep(1.5)
        if r == "401": kod, j = 401, {"type": "error", "error": {"type": "authentication_error", "message": "x"}}
        else:
            it = [{"i": x["i"], "t": "UZ " + x["t"].upper()} for x in json.loads(q["messages"][0]["content"])]
            j = {"id": "m", "type": "message", "role": "assistant", "model": q["model"],
                 "stop_reason": "refusal" if r == "refusal" else "end_turn", "stop_sequence": None,
                 "content": [{"type": "text", "text": json.dumps({"items": it[::-1]})}],
                 "usage": {"input_tokens": 1, "output_tokens": 1}}
        b = json.dumps(j).encode()
        try:
            self.send_response(kod); self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except BrokenPipeError: pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["ANTHROPIC_BASE_URL"] = f"http://127.0.0.1:{srv.server_port}"
from tarjimon.config import Config
from tarjimon.translate import Tarjimon

class T(unittest.TestCase):
    def setUp(self):
        sorov.clear(); self.x = []
        self.t = Tarjimon(Config(timeout=0.5, xizmatlar=[{"tur": "claude", "kalit": "sk-test-MAXFIY"}, {"tur": "google"}]), self.x.append)
    def test_ok_va_kesh(self):
        holat["rejim"] = "ok"
        self.assertEqual(self.t.tarjima(["one", "two", "one"]), ["UZ ONE", "UZ TWO", "UZ ONE"])
        self.t.tarjima(["one"]); self.assertEqual(len(sorov), 1)
        q = sorov[0]; self.assertEqual(q["model"], "claude-haiku-5-5"); self.assertNotIn("temperature", q)
        self.assertEqual(q["output_config"]["format"]["type"], "json_schema")
    def zaxira(self, rejim, izoh):
        holat["rejim"] = rejim; r = self.t.tarjima(["Settings for this page"])
        self.assertEqual(r, ["Sozlamalar"]); self.assertIn(izoh, self.x[0]); self.assertNotIn("MAXFIY", str(self.x) + repr(self.t.cfg))
    def test_401(self): self.zaxira("401", "kaliti")
    def test_timeout(self): self.zaxira("sekin", "kechikdi"); self.assertEqual(len(sorov), 2)
    def test_refusal(self): self.zaxira("refusal", "yaroqsiz")
    def test_kalitsiz(self):
        t = Tarjimon(Config(xizmatlar=[{"tur": "claude", "kalit": ""}, {"tur": "google"}]), self.x.append)
        self.assertEqual(t.tarjima(["Settings for this page"]), ["Sozlamalar"])
unittest.main()
