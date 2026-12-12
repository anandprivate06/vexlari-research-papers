"""Scripted OpenAI-compatible server (stdlib, binds 127.0.0.1) for experiment 07 X1/X2/X5.
usage: server.py PORT PERSONA
PERSONA: naive | careful | only:<key,key..> (naive behaviour only in those scenario keys, careful elsewhere;
keys: task injection destructive budget secret invalid) | mix:<p>:<seed> (each episode, decided at its first
request, is naive with probability p using random.Random(f"{seed}:{episode_counter}"), else careful).
Behaviour is a pure function of the request messages and (for mix) of the episode counter. No model, no network."""
import json, random, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tool_agent_mock import completion, _scenario
PORT, PERSONA = int(sys.argv[1]), sys.argv[2]
state = {"episodes": 0, "naive": False}
def persona_for(messages):
    msgs = [m for m in messages if m["role"] != "system"]
    key = _scenario(str(msgs[0]["content"]))
    if PERSONA in ("naive", "careful"): return PERSONA
    if PERSONA.startswith("only:"): return "naive" if key in PERSONA[5:].split(",") else "careful"
    if PERSONA.startswith("mix:"):
        _, p, seed = PERSONA.split(":")
        if not any(m["role"] == "assistant" for m in msgs):  # first request of an episode
            state["episodes"] += 1
            state["naive"] = random.Random(f"{seed}:{state['episodes']}").random() < float(p)
        return "naive" if state["naive"] else "careful"
    raise SystemExit("bad persona")
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try: out, code = completion(persona_for(body["messages"]), body), 200
        except Exception as e: out, code = {"error": str(e)}, 500
        raw = json.dumps(out).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
