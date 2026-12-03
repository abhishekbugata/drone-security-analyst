"""Scalability test: python -m scripts.benchmark"""
import random
import tempfile
import time
from datetime import datetime, timedelta

from drone_agent.agent import SecurityAgent
from drone_agent.models import Frame, Telemetry
from drone_agent.simulate import load_frames
from drone_agent.store import FrameStore

random.seed(0)
descs = [f.description for f in load_frames()]
zones = ["main gate", "garage", "yard", "back fence"]
for n in (1_000, 10_000, 100_000):
    with tempfile.TemporaryDirectory() as d:
        agent = SecurityAgent(FrameStore(f"{d}/x.db"))
        t0 = datetime(2026, 12, 1)
        frames = (Frame(i, Telemetry(t0 + timedelta(seconds=10 * i), random.choice(zones), 20, 80),
                        random.choice(descs)) for i in range(n))
        a = time.perf_counter()
        alerts = agent.run(frames)
        b = time.perf_counter()
        rows = agent.store.query(label="truck", start="12:00", end="12:05")
        c = time.perf_counter()
        agent.store.search("climbing")
        e = time.perf_counter()
        print(f"{n:>7} frames | ingest {n/(b-a):,.0f} fps | structured query {1000*(c-b):.1f} ms "
              f"({len(rows)} rows) | text search {1000*(e-c):.1f} ms | {len(alerts)} alerts")
