"""Live query dashboard (standard library only): python -m drone_agent.web"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .agent import SecurityAgent
from .assistant import Assistant
from .simulate import DEFAULT, load_frames

ROOT = Path(__file__).resolve().parent.parent
PAGE = Path(__file__).with_name("index.html")
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def answer(agent, q):
    alerts = agent.store.alerts()
    frames = agent.frames_for(q) if q else agent.store.query()
    return {
        "answer": agent.ask(q) if q else agent.summarize(),
        "summary": agent.summarize(),
        "frames": [{"id": r["id"], "time": r["ts"][11:16], "zone": r["zone"],
                    "description": r["description"], "image": bool(r["image_path"]),
                    "alerts": [{"severity": a["severity"], "message": a["message"], "action": a["action"]}
                               for a in alerts if a["frame_id"] == r["id"]]} for r in frames],
    }


def make_handler(agent):
    assistant = Assistant(agent)

    class Handler(BaseHTTPRequestHandler):
        def send(self, body, ctype, code=200):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
            if url.path == "/api/ask":
                q = parse_qs(url.query).get("q", [""])[0][:300]
                return self.send(json.dumps(answer(agent, q)).encode(), "application/json")
            if url.path == "/api/chat":
                q = parse_qs(url.query).get("q", [""])[0][:300]
                try:
                    reply = assistant.ask(q)
                except OSError as e:
                    reply = f"AI model not reachable. Is Ollama running and the model pulled? ({e})"
                return self.send(json.dumps({"reply": reply}).encode(), "application/json")
            if url.path.startswith("/img/") and url.path[5:].isdigit():
                # only files referenced by an indexed frame can be served
                row = agent.store.db.execute("SELECT image_path FROM frames WHERE id=?",
                                             (int(url.path[5:]),)).fetchone()
                if row and row["image_path"]:
                    f = ROOT / row["image_path"]
                    if f.suffix.lower() in TYPES and f.is_file():
                        return self.send(f.read_bytes(), TYPES[f.suffix.lower()])
            self.send(b"not found", "text/plain", 404)
    return Handler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--data", default=DEFAULT)
    args = p.parse_args()
    agent = SecurityAgent()
    agent.run(load_frames(args.data))
    print(f"Open http://localhost:{args.port}  (Ctrl+C to stop)")
    HTTPServer((args.host, args.port), make_handler(agent)).serve_forever()


if __name__ == "__main__":
    main()
