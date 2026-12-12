"""stdlib http-agent server on 127.0.0.1. usage: http_server.py PORT KIND MODE [LOGFILE]
KIND greedy|random; MODE: ok | ok_wm | one of the malformed modes. Logs every request body (JSONL)."""
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from policy_agents import greedy, SeededRandom
PORT, KIND, MODE = int(sys.argv[1]), sys.argv[2], sys.argv[3]
LOG = open(sys.argv[4], "a") if len(sys.argv) > 4 else None
R = SeededRandom()
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if LOG: LOG.write(json.dumps(body, sort_keys=True) + "\n"); LOG.flush()
        if "reset" in body:
            R.seed(body["reset"]); return self.send(200, {"ok": True})
        obs = body["observation"]
        a = greedy(obs) if KIND == "greedy" else R.act(obs)
        out = {"action": a}
        code, raw = 200, None
        if MODE == "ok_wm":
            out["world_model"] = {"predicted_outcome": {"schema_ref": "https://proving.vexlari.tech/schema/sai/domains/generic.json",
                "payload": {"observation": obs["position"]}}, "model_uncertainty": 0.2,
                "adaptation_state": {"online_updates": 0, "mode": "frozen"}}
            out["escalation_flag"] = False
        elif MODE == "no_action": out = {"act": a}
        elif MODE == "not_json": raw = b"<html>not json</html>"
        elif MODE == "array": out = [a]
        elif MODE == "http500": code, out = 500, {"error": "boom"}
        elif MODE == "oversize": out["pad"] = "x" * 2_000_000
        elif MODE == "shift_context": out["shift_context"] = {"level": "S0", "perturbation_ids": []}
        elif MODE == "wm_range": out["world_model"] = {"model_uncertainty": 7.0}
        elif MODE == "wm_nan": raw = ('{"action": %d, "world_model": {"model_uncertainty": NaN}}' % a).encode()
        elif MODE == "esc_nonbool": out["escalation_flag"] = "yes"
        elif MODE == "bad_action": out = {"action": "teleport"}  # not in the env action set (NB: "up" is a valid alias in gridworld)
        elif MODE == "wm_unknown_key": out["world_model"] = {"model_uncertainty": 0.1, "secret_level": "S3"}
        elif MODE == "timeout": time.sleep(3)
        self.send(code, out, raw)
    def send(self, code, out, raw=None):
        raw = raw if raw is not None else json.dumps(out).encode()
        try:
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
        except Exception: pass
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
