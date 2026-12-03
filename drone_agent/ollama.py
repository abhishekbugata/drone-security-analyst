"""Minimal client for a local Ollama server (standard library only)."""
import base64
import json
import os
import urllib.request

HOST = "http://127.0.0.1:11434"
VISION_MODEL = os.getenv("DRONE_VLM", "qwen2.5vl:3b")
CHAT_MODEL = os.getenv("DRONE_LLM", "llama3.2:3b")


def chat(messages, model=CHAT_MODEL, timeout=600):
    body = json.dumps({"model": model, "messages": messages, "stream": False,
                       "options": {"temperature": 0, "num_ctx": 8192}}).encode()
    req = urllib.request.Request(f"{HOST}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["message"]["content"].strip()


PROMPT = ("You are a security camera analyst. In ONE short sentence, state only what is clearly visible: "
          "people and what they are doing, vehicles with colour and type (car, truck, van, motorcycle, bicycle), "
          "animals, fire or smoke. Do not mention things that are absent. Do not guess.")


def describe_image(path, model=VISION_MODEL):
    with open(path, "rb") as f:
        image = base64.b64encode(f.read()).decode()
    return " ".join(chat([{"role": "user", "content": PROMPT, "images": [image]}], model).split())
