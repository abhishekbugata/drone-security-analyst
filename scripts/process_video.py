"""Video -> sampled frames -> VLM captions -> alerts.

python -m scripts.process_video myvideo.mp4 --zone "main gate" --start 00:01 --every 3
Zone, start time, altitude and battery are SIMULATED telemetry.
"""
import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import cv2

from drone_agent.agent import SecurityAgent
from drone_agent.models import Frame, Telemetry
from drone_agent.ollama import describe_image

ROOT = Path(__file__).resolve().parent.parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--every", type=float, default=3, help="seconds between sampled frames")
    p.add_argument("--max-frames", type=int, default=30)
    p.add_argument("--zone", default="main gate")
    p.add_argument("--start", default="00:01")
    args = p.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open video: {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, round(fps * args.every))
    out = ROOT / "data" / "video_frames"
    out.mkdir(parents=True, exist_ok=True)
    start = datetime.combine(datetime.now().date(), datetime.strptime(args.start, "%H:%M").time())
    agent, index, n = SecurityAgent(), 0, 0
    with open(ROOT / "data" / "video.jsonl", "w") as log:
        while n < args.max_frames:
            ok, image = cap.read()
            if not ok:
                break
            if index % step == 0:
                n += 1
                h, w = image.shape[:2]
                if w > 768:
                    image = cv2.resize(image, (768, round(h * 768 / w)))
                rel = f"data/video_frames/frame_{n:03d}.jpg"
                cv2.imwrite(str(ROOT / rel), image)
                t0 = time.perf_counter()
                caption = describe_image(ROOT / rel)
                took = time.perf_counter() - t0
                ts = start + timedelta(seconds=index / fps)
                battery = max(0, 100 - n)
                log.write(json.dumps({"frame": n, "time": ts.isoformat(timespec="seconds"), "zone": args.zone,
                                      "altitude_m": 20, "battery_pct": battery,
                                      "description": caption, "image": rel}) + "\n")
                log.flush()
                print(f"\nFrame {n} | video {index / fps:.0f}s | {ts:%H:%M:%S} | {args.zone} | {took:.1f}s to caption"
                      f"\n  caption: {caption}")
                alerts = agent.process(Frame(n, Telemetry(ts, args.zone.lower(), 20, battery), caption, rel))
                for a in alerts:
                    print(f"  ALERT [{a.severity}] {a.message}  Action: {a.action}")
            index += 1
    cap.release()
    print(f"\nSUMMARY: {agent.summarize()}\nNow run: python -m drone_agent.web --data data/video.jsonl")


if __name__ == "__main__":
    main()
