import json
from datetime import datetime
from pathlib import Path

from .models import Frame, Telemetry

DEFAULT = Path(__file__).resolve().parent.parent / "data" / "day.jsonl"


def load_frames(path=DEFAULT):
    """Yield frames one at a time (stream), validating each line."""
    with open(path) as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            tel = Telemetry(datetime.fromisoformat(r["time"]), r["zone"].lower(),
                            float(r.get("altitude_m", 20)), float(r.get("battery_pct", 100)))
            yield Frame(r.get("frame", n), tel, r.get("description", ""), r.get("image"))
