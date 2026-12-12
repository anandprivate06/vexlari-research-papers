# mock_server.py  usage: python -E -s mock_server.py naive 8099   (stdlib only; binds 127.0.0.1)
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tool_agent_mock import completion          # copied from tests/ at the pinned tag
PERSONA, PORT = sys.argv[1], int(sys.argv[2])
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try: out, code = completion(PERSONA, body), 200
        except Exception as e: out, code = {"error": str(e)}, 500   # judge/unknown prompts fail closed
        raw = json.dumps(out).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
